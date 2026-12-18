"""Run one study: python run_demo.py TARGET --approach query|data --planner rules|llm [--sampling iid|broad] [--noise 1e-3] [--seed 0]"""
import argparse, json, os, re, sys, time
import numpy as np
from ansl.core import QuerySource, DatasetSource, iid, broad
from ansl.engine import Engine
from ansl.planner import RulePlanner, LLMPlanner
from ansl.targets import TARGETS, Known
from bench import score
from bench_table import family
from ansl import final as F

D = 100


def suggest(e):
    try:
        return e.suggest()
    except (ValueError, IndexError):
        return None


def truth_check(name, e, arm, sigma):
    """Score against the hidden truth by behaviour: spans of inner functions, size of the true effects, formulas over the whole range."""
    q = score(Known(name, D), e, sigma, arm); F = [(f, f"N({f['truth']}: {f['true_form']}) = {f['value']}") for f in q["forms"] if f["verdict"] == "selected"]
    ok = lambda f: f.get("right", family(f["value"]) == f["true_form"])
    return dict(wrong_facts=[f"{w['claim']}: {w['status']}" for w in q["facts_wrong"]], undecided=[k for k, v in e.ledger.facts.items() if v["status"] == "undecided"], right_forms=[s for f, s in F if ok(f)], wrong_forms=[s for f, s in F if not ok(f)], structure_correct=q["structure_ok"])


def study(name, approach, planner, sampling="broad", sigma=1e-3, seed=0, n=2500, budget=8000, verbose=True, baselines=True, model="sonnet", url=None, ablate=()):
    fn = TARGETS[name][0]; r = np.random.default_rng(5000 + seed)
    if approach == "query":
        src = QuerySource(fn, D, sigma, budget, seed)
    else:
        X = (broad if sampling == "broad" else iid)(n, D, r); src = DatasetSource(X, fn(X) + sigma*r.standard_normal(n), seed)
    pl = LLMPlanner(model, url) if planner == "llm" else RulePlanner()
    def show(h):
        if verbose:
            print(f"[{h['step']:2}] {h['action']} {json.dumps(h['args'])}\n     why: {h['why']}\n     -> {json.dumps(h['result'], default=str)[:330]}", flush=True)
    e = Engine(src, pl, log=show, ablate=ablate); e.run(); t = np.random.default_rng(77); test = {"iid": iid(3000, D, t), "broad": broad(3000, D, t)}
    sc = lambda p: {k: float(np.sqrt(np.mean((p(x) - fn(x))**2))/fn(x).std()) for k, x in test.items()}
    pred, k, certs = F.finish(e, seed); f = e.final.fit; unexplained = float(np.sqrt(f.rss/f.dof)/e.src.y.std()); kind = "neural-symbolic"
    out_frac = {a: f.outside(x) for a, x in test.items()}
    noise_ok = f.rss/f.dof/e.noise.var < 1.5 if e.noise else unexplained < .05
    mlp, kp, v = F.fit_mlp(src.X, src.y, seed)
    if not noise_ok and v < unexplained:                             # honest fallback: the structure search failed
        pred, k, certs, kind = mlp, kp, [], "fully neural"
    tc = truth_check(name, e, "query" if approach == "query" else sampling, sigma); kinds = {c.kind for c in f.comps}; lr = any(c.cheb is not None for c in f.coords)
    if kind != "fully neural" and kinds == {"symbolic"} and not lr: kind = "fully symbolic"
    res = dict(target=name, approach=approach, sampling=sampling if approach == "data" else None, planner=planner, sigma=sigma, seed=seed, kind=kind, graph="one unstructured network N(x)" if kind == "fully neural" else e.final.describe(e.noise)["graph"], structure_explains_data=bool(noise_ok), rows_or_queries=src.used, rows_fitted=len(src.y), parameters=k, error=sc(pred), outside_training_range=out_frac,
               **tc, certificates=certs, next_experiment=suggest(e) if approach == "data" else None, llm_calls=getattr(pl, "calls", 0), llm_cost_usd=round(getattr(pl, "cost", 0), 3), seconds=round(e.seconds, 1),
               facts=e.ledger.view(), history=e.history, nodes=[q.describe(e.noise) for q in e.nodes], final_node=e.final.id)
    if baselines:
        p, kk = F.fit_deepsets(src.X, src.y, seed); res["baselines"] = {"DeepSets": dict(parameters=kk, error=sc(p)), "MLP": dict(parameters=kp, error=sc(mlp))}
    return res


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("target", choices=TARGETS); a.add_argument("--approach", choices=("query", "data"), default="query"); a.add_argument("--planner", choices=("rules", "llm"), default="rules"); a.add_argument("--sampling", choices=("iid", "broad"), default="broad")
    a.add_argument("--noise", type=float, default=1e-3); a.add_argument("--seed", type=int, default=0); a.add_argument("--model", default="sonnet"); a.add_argument("--no-baselines", action="store_true"); a.add_argument("--out", default="results/runs"); q = a.parse_args()
    r = study(q.target, q.approach, q.planner, q.sampling, q.noise, q.seed, baselines=not q.no_baselines, model=q.model)
    os.makedirs(q.out, exist_ok=True); fn = f"{q.out}/{q.target}-{q.approach}{'-' + q.sampling if q.approach == 'data' else ''}-{q.planner}-n{q.noise:g}-s{q.seed}.json"; json.dump(r, open(fn, "w"), indent=1, default=str)
    print(f"\nRESULT {r['kind']}: {r['graph']}\n  parameters {r['parameters']}, error {r['error']}, outside range {r['outside_training_range']}\n  structure correct {r['structure_correct']}, wrong facts {r['wrong_facts']}, forms right {r['right_forms']} wrong {r['wrong_forms']}, undecided {r['undecided']}\n  certificates {r['certificates']}\n  next experiment {r['next_experiment']}\n  baselines {r.get('baselines')}\n  wrote {fn}")
