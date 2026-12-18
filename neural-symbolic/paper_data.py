"""Curves for paper.html: re-run the seed-0 example studies and export what each learned part looks like.
Checks that each re-run gives the graph stored in results/runs. Writes results/paper_curves.json."""
import json
from multiprocessing import Pool
import numpy as np
from ansl import final as F
from ansl.core import broad
from ansl.model import Formula
from ansl.targets import TARGETS, Known, g

NAMES = list(TARGETS); WAYS = [("query", "broad"), ("data", "broad"), ("data", "iid")]
R = lambda v: [float(f"{q:.4g}") for q in np.ravel(v)]


def one(a):
    name, (ap, sm) = a; import run_demo as D
    key = f"{name}-{ap}{'-' + sm if ap == 'data' else ''}"; old = json.load(open(f"results/runs/{key}-rules-n0.001-s0.json")); cap = {}
    fin, net, mlp = F.finish, F.fit_net, F.fit_mlp; made = []
    def fit_net(*q, **k): r = net(*q, **k); made.append(r[0]); return r
    def finish(e, seed=0): cap["e"] = e; cap["pred"] = fin(e, seed); return cap["pred"]
    def fit_mlp(*q, **k): r = mlp(*q, **k); cap["mlp"] = r[0]; return r
    F.fit_net, F.finish, F.fit_mlp = fit_net, finish, fit_mlp
    r = D.study(name, ap, "rules", sm, verbose=False, baselines=False); e = cap["e"]; f = e.final.fit; K = Known(name, 100); rng = np.random.default_rng(3)
    out = dict(key=key, same_graph=r["graph"] == old["graph"], graph=r["graph"], stored=old["graph"], error=r["error"], stored_error=old["error"], comps=[], inner=[])
    V = f.comp_values(f.Z); res = f.y - f.predict(Z=f.Z); t = np.linspace(-1, 1, 401); P = [p(t) for p in K.phis]; wt = lambda c: c.weights
    def match(c):                                  # affine map from a true inner function to the learned one
        q = c.phi(t); best = None
        for j, p in enumerate(P):
            A = np.c_[p, np.ones_like(t)]; s = np.linalg.lstsq(A, q, rcond=None)[0]; err = np.std(q - A@s)/np.std(q)
            if best is None or err < best[0]: best = (err, j, s)
        return best
    for c in f.coords:
        b = match(c) if P else None; q = dict(name=c.name, learned=c.cheb is not None, range=R(c.range()))
        if b: q.update(match=b[1], mismatch=float(f"{b[0]:.3g}")); a_, b_ = b[2]; q["t"] = R(t[::10]); q["phi"] = R((c.phi(t)[::10] - b_)/a_); q["true"] = R(P[b[1]][::10])
        out["inner"].append(q)
    for i, c in enumerate(f.comps):
        q = dict(on=[f.coords[a].name for a in c.on], kind=c.kind, lo=R(f.lo[list(c.on)]), hi=R(f.hi[list(c.on)]))
        if len(c.on) == 1:
            a_ = c.on[0]; lo, hi = f.lo[a_], f.hi[a_]; w = np.linspace(lo, hi, 81)
            y = Formula(c.text)(w, f.params_of(i)) if c.kind == "symbolic" else made[i](((w - lo)/(hi - lo)*2 - 1)[:, None])
            q.update(text=Formula(c.text).bind(f.params_of(i)) if c.kind == "symbolic" else None, w=R(w), y=R(y)); b = match(f.coords[a_]) if P else None
            k = rng.choice(f.n, min(130, f.n), replace=False); q["pts"] = [R(f.Z[k, a_]), R((V[i] + res)[k])]
            if b and b[0] < .05 and K.structure != "joint":
                s, o = b[2]; s, o = (s, o) if wt(f.coords[a_]) is None else (1, 0); r0, r1 = f.coords[a_].range(); W = np.linspace(r0, r1, 121); T = lambda w: K.outer(b[1], (w - o)/s); off = float(np.mean(y - T(w))); q.update(tw=R(W), ty=R(T(W) + off))
        out["comps"].append(q)
    X = broad(160, 100, np.random.default_rng(78)); p = cap["mlp"] if r["kind"] == "fully neural" else cap["pred"][0]; out["scatter"] = [R(TARGETS[name][0](X)), R(p(X))]
    if name == "interacting":                      # slices of the whole model at fixed mean x (inputs take two values, half each)
        out["slices"] = []
        for v in (-.5, 0., .5):
            h = np.linspace(0, 1 - abs(v), 41); X = np.where(np.arange(100)[None] % 2 == 0, v + h[:, None], v - h[:, None]); u = (X**2).mean(1)
            Z = np.column_stack([c(X) for c in f.coords]); inside = ((Z >= f.lo) & (Z <= f.hi)).all(1)
            out["slices"].append(dict(v=v, u=R(u), model=R(p(X)), true=R(TARGETS[name][0](X)), inside=inside.astype(int).tolist()))
    return out


if __name__ == "__main__":
    with Pool(11, maxtasksperchild=1) as p:
        out = []
        for q in p.imap_unordered(one, [(n, w) for n in NAMES for w in WAYS], chunksize=1):
            out.append(q); print(q["key"], "same graph" if q["same_graph"] else "DIFFERENT " + q["graph"] + " / " + q["stored"], q["error"], q["stored_error"], flush=True)
    u = np.linspace(0, 1, 161); json.dump(dict(runs={q["key"]: q for q in out}, duffing=[R(u), R(g(u))]), open("results/paper_curves.json", "w"))
