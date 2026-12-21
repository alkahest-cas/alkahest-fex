"""v4: rerun chosen (seed, arm) cases exactly as bench.py does and save, per named component, the data (partial residual),
the true curve and the fitted formula, for the write-up. Usage: python examples_v4.py out.json seed:arm[:fex] ..."""
import json, sys
import numpy as np
from ansl.core import QuerySource, DatasetSource, iid, broad
from ansl.engine import Engine
from ansl.planner import RulePlanner
from ansl.model import Formula
from ansl.randgen import RandomTarget
from bench import match_coords, rel

out = []
for spec in sys.argv[2:]:
    seed, arm, *fx = spec.split(":"); seed = int(seed); np.seterr(all="ignore"); T = RandomTarget(seed, 100); r = np.random.default_rng(5000 + seed)
    if arm == "query": src = QuerySource(T, T.d, 1e-3, 8000, seed)
    else:
        X = broad(2500, T.d, r); src = DatasetSource(X, T(X) + 1e-3*r.standard_normal(len(X)), seed)
    e = Engine(src, RulePlanner(), ablate=[], context=dict(fex=True) if fx else None); e.run(); f = e.final.fit
    pairs, _ = match_coords(T, f); inv = {i: (j, c) for j, (i, c) in pairs.items()}; V = f.comp_values(f.Z); res = f.y - f.predict(Z=f.Z)
    for i, c in enumerate(f.comps):
        if len(c.on) != 1 or c.on[0] not in inv: continue
        j, co = inv[c.on[0]]; q = f.coords[c.on[0]]; a = c.on[0]
        if co is None:
            Xw = broad(4000, T.d, np.random.default_rng(4)); co = rel(T.coords(Xw)[j], np.column_stack([q(Xw)]))[1]
        lo, hi = q.range(); z = np.linspace(lo, hi, 300); t = T.outer(j, co[0] + co[1]*z)
        F = Formula(c.text)(z, f.params_of(i)) if c.kind == "symbolic" else None
        k = np.random.default_rng(0).permutation(len(f.y))[:250]; dz, dy = f.Z[k, a], V[i][k] + res[k]
        sh = float(np.mean(T.outer(j, co[0] + co[1]*f.Z[:, a]) - V[i]))      # put data and formula on the truth's offset
        rec = dict(seed=seed, arm=arm, fex=bool(fx), truth=T.outers[j][0], true_form=T.outers[j][1], verdict=c.kind, formula=Formula(c.text).bind(f.params_of(i)) if c.kind == "symbolic" else None,
                   z=z.round(5).tolist(), truth_curve=t.round(6).tolist(), data_z=dz.round(5).tolist(), data_y=(dy + sh).round(6).tolist(), data_range=[float(f.lo[a]), float(f.hi[a])],
                   formula_curve=None if F is None else (F + float(np.mean(t - F))).round(6).tolist(), fex_log=e.fex_log)
        out.append(rec); print(seed, arm, rec["true_form"], rec["verdict"], rec["formula"], flush=True)
json.dump(out, open(sys.argv[1], "w"))
