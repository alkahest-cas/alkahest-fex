"""Benchmark on randomly generated targets: python bench.py OUT.jsonl --seeds 0:200 --sigma 1e-3 1e-2 --arms query broad iid --procs 14 [--ablate power] [--planner llm --url URL --model M]"""
import argparse, itertools, json, os, re, time, traceback
from multiprocessing import Pool
import numpy as np
from ansl.core import QuerySource, DatasetSource, iid, broad
from ansl.engine import Engine, form_key
from ansl.planner import RulePlanner, LLMPlanner
from ansl.model import Formula, Fit, Comp
from ansl.randgen import RandomTarget, TT
from ansl import probes as P

GOOD_INNER, GOOD_FORM = .02, .05       # relative error allowed for an inner function / for a formula over the whole possible range


def rel(v, M):
    """Relative distance of a curve from the span of M and a constant, with the coefficients."""
    A = np.column_stack([np.ones(len(v)), M]); c = np.linalg.lstsq(A, v, rcond=None)[0]; return float(np.std(v - A@c)/np.std(v)), c


def match_coords(T, f):
    """Which found coordinate equals which true one (up to scale and offset), and does the found span contain all true ones?"""
    cv = [c.phi(TT) for c in f.coords]; pairs = {}; span = True; un = [i for i, c in enumerate(f.coords) if c.weights is None]
    for j, p in enumerate(T.phis):
        w = T.weights is not None and j > 0
        if w:
            hit = [i for i, c in enumerate(f.coords) if c.weights is not None and np.corrcoef(c.weights, T.weights)[0, 1] > .95]
            if hit: pairs[j] = (hit[0], None)
            span &= bool(hit); continue
        for i in un:
            e, c = rel(p(TT), cv[i][:, None])
            if e < GOOD_INNER: pairs.setdefault(j, (i, c))
        span &= bool(un) and rel(p(TT), np.column_stack([cv[i] for i in un]))[0] < GOOD_INNER
    return pairs, span


def score(T, e, sigma, approach):
    f = e.final.fit; pairs, span = match_coords(T, f) if T.structure else ({}, False); out = dict(found=[c.name for c in f.coords], found_structure=("single" if len(f.coords) == 1 else "joint" if len(f.comps) == 1 else "additive"))
    additive = len(f.comps) == len(f.coords); same = len(f.coords) == len(T.phis)
    out["span_ok"] = bool(T.structure and span and same)
    out["structure_ok"] = None if T.structure is None else bool(out["span_ok"] and (additive and len(pairs) == len(T.phis) if T.structure != "joint" else not additive))
    # each fact is judged by the size of the true effect on the noise-free function, against the size the test claimed to exclude
    q = QuerySource(T, T.d, 0., 10**9, 99); wrong = []; checked = {"supported": 0, "rejected": 0}; by = {}
    Xn = broad(6000, T.d, np.random.default_rng(3)); yn = T(Xn)
    for k, v in e.ledger.facts.items():
        st = v["status"]
        if st not in ("supported", "rejected") or k == "coordinates_detected" or k.startswith("property "): continue
        nm = k.split("[")[0]; n = e.nodes[v["node"]] if v.get("node") is not None else None
        if nm in ("permutation_invariant", "no_position_effect_beyond"): eff = 0. if T.symmetric else P.symmetry_q(q, None, 0)["rms"]
        elif nm == "additive_in_inputs": eff = P.additive_q(q, None, 0)["rms"]
        elif approach == "query" and nm == "coordinates_suffice": eff = P.sufficiency_q(q, None, 0, n.fit.coords)["rms"]
        elif approach == "query" and nm == "outer_additive": eff = P.outer_additive_q(q, None, 0, n.fit.coords)["rms"]
        else:
            g = n.fit; X = Xn if approach == "broad" else iid(6000, T.d, np.random.default_rng(3)); y = yn if approach == "broad" else T(X)
            h = Fit(g.coords, [Comp((j,)) for j in range(len(g.coords))] if nm == "outer_additive" else [Comp(c.on) for c in g.comps], X, y); eff = float(np.sqrt(h.rss/h.n))
        checked[st] += 1; b = by.setdefault(nm, [0, 0, 0]); b[0 if st == "supported" else 1] += 1
        if (st == "supported" and eff > v["relevant_effect"]) or (st == "rejected" and eff < 1e-6): wrong.append(dict(claim=k, status=st, true_effect=eff, limit=v["relevant_effect"])); b[2] += 1
    out.update(facts_checked=checked, facts_wrong=wrong, facts_by_kind=by)
    inv = {i: (j, c) for j, (i, c) in pairs.items()}; forms = []
    for i, c in enumerate(f.comps):                              # verdict on every component whose coordinate is right
        if len(c.on) != 1 or c.on[0] not in inv or T.structure == "joint" or not out["structure_ok"]: continue
        j, co = inv[c.on[0]]; q = f.coords[c.on[0]]; led = e.ledger.facts.get(form_key(f, i), {}); st = led.get("status", "not tried"); st = "selected" if c.kind == "symbolic" and st == "selected" else "undecided" if c.kind == "symbolic" else "neural"; r = dict(truth=T.outers[j][0], true_form=T.outers[j][1], verdict=st, value=c.text)
        if c.kind == "symbolic" and co is None:                 # v4: weighted coordinate; map found -> true coordinate on data
            Xw = broad(4000, T.d, np.random.default_rng(4)); co = rel(T.coords(Xw)[j], np.column_stack([q(Xw)]))[1]
        if c.kind == "symbolic" and co is not None:
            lo, hi = q.range(); z = np.linspace(lo, hi, 400); F = Formula(c.text)(z, f.params_of(i)); t = T.outer(j, co[0] + co[1]*z); dz = (z >= f.lo[c.on[0]]) & (z <= f.hi[c.on[0]])
            er = lambda m: float(np.std((F - t)[m])/np.std(t)) if np.isfinite(F[m]).all() else float("inf")
            r.update(error_full_range=er(np.ones(400, bool)), error_in_data=er(dz)); r["right"] = r["error_full_range"] < GOOD_FORM
        forms.append(r)
    out["forms"] = forms; return out


def priors_for(T, kind):
    """v3: shape statements about the true outer functions, as a problem statement might give them. kind: true | false."""
    out = []
    if kind == "none" or T.structure not in ("single", "additive") or T.weights is not None:
        return out
    for j, nm in enumerate(T.names):
        if nm not in P.INNER:
            continue
        lo, hi = T.ranges[j]; z = np.linspace(lo, hi, 2001); v = T.outer(j, z); d1, d2 = np.diff(v), np.diff(v, 2); s = np.abs(v).max()*1e-9
        holds = {"increasing": (d1 >= -s).all(), "decreasing": (d1 <= s).all(), "convex": (d2 >= -s).all(), "concave": (d2 <= s).all()}
        opp = {"increasing": "decreasing", "decreasing": "increasing", "convex": "concave", "concave": "convex"}
        true = [k for k, h in holds.items() if h]
        if kind == "true" and true:
            out.append(dict(coordinate=nm, property=true[0]))
        elif kind == "false":
            bad = [opp[k] for k in true if not holds[opp[k]]] or [k for k in ("increasing", "convex") if not holds[k]]
            if bad: out.append(dict(coordinate=nm, property=bad[0]))
    return out


def run(job):
    seed, arm, sigma, kw, outf = job; t0 = time.time(); key = dict(seed=seed, arm=arm, sigma=sigma, priors=kw.get("priors", "none"), rep=kw.get("rep", 0), d=kw["d"], n=kw["n"], budget=kw["budget"], planner=kw["planner"], model=kw.get("model"), ablate=list(kw["ablate"]), fex=bool(kw.get("fex")))
    try:
        np.seterr(all="ignore"); T = RandomTarget(seed, kw["d"]); ds = seed + 10**5*kw.get("rep", 0); r = np.random.default_rng(5000 + ds)
        if arm == "query": src = QuerySource(T, T.d, sigma, kw["budget"], ds)
        else:
            X = (broad if arm == "broad" else iid)(kw["n"], T.d, r); s = sigma*(1 if arm == "broad" else 1); src = DatasetSource(X, T(X) + s*r.standard_normal(len(X)), ds)
        pl = LLMPlanner(kw["model"], kw["url"]) if kw["planner"] == "llm" else RulePlanner(); pri = priors_for(T, kw.get("priors", "none")); ctx = {**(dict(priors=pri) if pri else {}), **(dict(fex=True) if kw.get("fex") else {})}; e = Engine(src, pl, ablate=kw["ablate"], context=ctx or None); e.run(); f = e.final.fit
        t = np.random.default_rng(77); err = {}
        for k, X in (("broad", broad(3000, T.d, t)), ("iid", iid(3000, T.d, t))):
            y = T(X); Z = np.column_stack([c(X) for c in f.coords]); ins = ((Z >= f.lo) & (Z <= f.hi)).all(1); p = f.predict(Z=np.clip(Z, f.lo, f.hi)); er = lambda m: float(np.sqrt(np.mean((p - y)[m]**2))/y.std()) if m.sum() > 20 else None; err[k] = er(ins | True); err[k + "_inside"] = er(ins); err[k + "_outside_share"] = float(1 - ins.mean())
        unexpl = float(np.sqrt(f.rss/f.dof)/src.y.std()); chi = f.rss/f.dof/e.noise.var if e.noise else None; explained = chi < 1.5 if e.noise else unexpl < .05; nm = "; ".join(c.name for c in f.coords)
        res = dict(**key, truth=T.describe(), graph=e.final.describe(e.noise)["graph"][:400], explained=bool(explained), chi2=chi, unexplained_share=unexpl, suffice=e.ledger.status(f"coordinates_suffice[{nm}]"), coords_status=e.ledger.status("coordinates_selected"), rows=len(src.y), used=src.used, parameters=f.k, error=err,
                   **score(T, e, sigma, arm), actions=[(h["action"], h["ok"]) for h in e.history], given_priors=pri, property_facts={k: dict(status=v["status"], required=v.get("required"), source=v.get("source")) for k, v in e.ledger.facts.items() if k.startswith("property ")},
                   excluded_by_requirements={k: v.get("excluded_by_requirements") for k, v in e.ledger.facts.items() if v.get("excluded_by_requirements")}, tests_run=e.ledger.tests, calls=getattr(pl, "calls", 0), cost=getattr(pl, "cost", 0), fex_log=e.fex_log, seconds=round(time.time() - t0, 1))
        if kw["planner"] == "llm": res["history"] = [dict(action=h["action"], args=h["args"], why=h["why"], ok=h["ok"]) for h in e.history]
    except Exception:
        res = dict(**key, failed=traceback.format_exc()[-900:])
    with open(outf, "a") as g: g.write(json.dumps(res, default=lambda o: o.item() if hasattr(o, "item") else str(o)) + "\n")
    return seed, arm, sigma, res.get("structure_ok", "FAILED")


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("out"); a.add_argument("--seeds", default="10000:10060"); a.add_argument("--sigma", type=float, nargs="+", default=[1e-3, 1e-2]); a.add_argument("--arms", nargs="+", default=["query", "broad", "iid"]); a.add_argument("--procs", type=int, default=14)
    a.add_argument("--d", type=int, default=100); a.add_argument("--n", type=int, default=2500); a.add_argument("--budget", type=int, default=8000); a.add_argument("--ablate", nargs="*", default=[]); a.add_argument("--planner", default="rules"); a.add_argument("--model"); a.add_argument("--url"); a.add_argument("--priors", default="none", choices=("none", "true", "false")); a.add_argument("--rep", type=int, default=0); a.add_argument("--fex", action="store_true"); q = a.parse_args()
    lo, hi = map(int, q.seeds.split(":")); kw = {k: getattr(q, k) for k in ("d", "n", "budget", "ablate", "planner", "model", "url", "rep", "priors", "fex")}; done = set()
    if os.path.exists(q.out):
        done = {(r["seed"], r["arm"], r["sigma"]) for r in map(json.loads, open(q.out)) if "failed" not in r and r["d"] == q.d and r["n"] == q.n and r["budget"] == q.budget and r["rep"] == q.rep and r.get("priors", "none") == q.priors and r.get("fex", False) == q.fex}
    jobs = [(s, m, g, kw, q.out) for s, m, g in itertools.product(range(lo, hi), q.arms, q.sigma) if (s, m, g) not in done]
    with Pool(q.procs, maxtasksperchild=8) as p:
        for i, r in enumerate(p.imap_unordered(run, jobs, chunksize=1)):
            if i % 20 == 0 or r[-1] == "FAILED": print(i, len(jobs), *r, flush=True)
