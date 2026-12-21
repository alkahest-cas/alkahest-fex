"""v3: does the search strategy matter on a wider target and hypothesis space?

python bench_wide.py OUT.jsonl --seeds 0:30 --arms rules greedy best3 mcts --budget 36 --procs 6

Fixed tables (broad_corr inputs, d = 100, 2500 rows, noise 1e-3). Same targets, data and decision budget for every arm."""
import argparse, itertools, json, os, time, traceback
from multiprocessing import Pool
import numpy as np
from ansl.core import DatasetSource, broad_corr
from ansl.engine import Engine
from ansl.planner import RulePlanner, LLMPlanner
from ansl.randgen_wide import WideTarget
from ansl import search as S

GOOD = .02


def rel(a, b):
    A = np.column_stack([np.ones(len(b)), b]); c = np.linalg.lstsq(A, a, rcond=None)[0]; return float(np.std(a - A@c)/np.std(a))


def score(T, e, Xt):
    f = e.final.fit; yt = T(Xt); Zf = [c(Xt) for c in f.coords]
    out = dict(found=[c.name for c in f.coords], graph=e.final.describe(e.noise)["graph"][:300])
    p = f.predict(Z=np.clip(np.column_stack(Zf), f.lo, f.hi)); out["test_error"] = float(np.sqrt(np.mean((p - yt)**2))/yt.std())
    out["explained"] = bool(np.sqrt(f.rss/f.dof)/e.src.y.std() < .05); nm = "; ".join(c.name for c in f.coords)
    out["suffice"] = e.ledger.status(f"coordinates_suffice[{nm}]"); out["claimed"] = out["explained"] and out["suffice"] == "supported"
    if T.structure is None:
        out.update(structure_ok=None, wrong_claim=out["claimed"]); return out
    Zt = T.coords(Xt); match = [[rel(z, q) < GOOD for q in Zf] for z in Zt]; F = np.column_stack(Zf)
    out["coords_matched"] = [any(m) for m in match]; out["in_span"] = [rel(z, F) < GOOD for z in Zt]
    # a joint function of (u, v) is the same structure in any basis of span(u, v): compare spans; additive parts must match one by one
    span = (all(out["in_span"]) if T.structure == "joint" else all(out["coords_matched"])) and len(Zf) == len(Zt)
    additive = len(f.comps) == len(f.coords)
    out["structure_ok"] = bool(span and (additive if T.structure != "joint" else not additive))
    out["wrong_claim"] = bool(out["claimed"] and not out["structure_ok"]); return out


def job(a):
    seed, arm, kw, outf = a; t0 = time.time(); key = dict(seed=seed, arm=arm, budget=kw["budget"], model=kw["model"], n=kw["n"], sigma=kw["sigma"])
    try:
        np.seterr(all="ignore"); T = WideTarget(seed); r = np.random.default_rng([5000, seed]); X = broad_corr(kw["n"], T.d, r); y = T(X) + kw["sigma"]*r.standard_normal(len(X))
        pl = RulePlanner() if arm == "rules" else LLMPlanner(kw["model"], kw["url"])
        make = lambda: Engine(DatasetSource(X, y, seed), pl, max_steps=10**4, context=dict(wide=True))
        e = S.greedy(make, kw["budget"]) if arm in ("rules", "greedy") else S.best_of(make, kw["budget"], 3) if arm == "best3" else S.pw_mcts(make, kw["budget"])
        res = dict(**key, truth=T.describe(), **score(T, e, broad_corr(3000, T.d, np.random.default_rng([77, seed]))), decisions=sum(1 for _ in e.history), llm_calls=getattr(pl, "calls", 0),
                   cost=round(getattr(pl, "cost", 0.), 3), tests=e.ledger.tests, search=getattr(e, "search_log", None), chosen=getattr(e, "chosen", None),
                   history=[dict(action=h["action"], args=h["args"], ok=h["ok"], why=h["why"]) for h in e.history], seconds=round(time.time() - t0, 1))
    except Exception:
        res = dict(**key, failed=traceback.format_exc()[-1500:])
    with open(outf, "a") as g: g.write(json.dumps(res, default=lambda o: o.item() if hasattr(o, "item") else str(o)) + "\n")
    return seed, arm, res.get("structure_ok", "FAILED"), res.get("cost")


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("out"); a.add_argument("--seeds", default="10000:10010"); a.add_argument("--arms", nargs="+", default=["rules", "greedy", "best3", "mcts"])
    a.add_argument("--budget", type=int, default=36); a.add_argument("--n", type=int, default=2500); a.add_argument("--sigma", type=float, default=1e-3); a.add_argument("--model", default="sonnet"); a.add_argument("--url", default=None); a.add_argument("--procs", type=int, default=6)
    q = a.parse_args(); lo, hi = map(int, q.seeds.split(":")); kw = dict(budget=q.budget, n=q.n, sigma=q.sigma, model=q.model, url=q.url)
    done = {(r["seed"], r["arm"]) for r in map(json.loads, open(q.out))} if os.path.exists(q.out) else set()
    jobs = [(s, m, kw, q.out) for s, m in itertools.product(range(lo, hi), q.arms) if (s, m) not in done and not (s, m) in done]
    with Pool(q.procs, maxtasksperchild=1) as p:
        for r in p.imap_unordered(job, jobs, chunksize=1): print(*r, flush=True)
