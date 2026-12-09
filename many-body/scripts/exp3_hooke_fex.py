"""Experiment 3: Hooke's atom (harmonium, two electrons in a harmonic trap with
Coulomb repulsion), ω = 1/2 — FEX search with the VMC loss, exact finalize.

H = −½(Δ₁ + Δ₂) + (r₁² + r₂²)/8 + 1/r₁₂.
Reference (Kais, Herschbach & Levine 1989; Taut 1993): ψ = (1 + r₁₂/2) e^{−(r₁²+r₂²)/4}, E = 2.

N = 2 only: Hooke's atom is not exactly solvable for N ≥ 3, so there is no lift in N.
Then an independent check with the rigorous energy-bounds module: the found
closed form is separated (c.m. + relative, an exact identity for this H) and
its Rayleigh quotient and Temple bound computed in the exact tier.
"""

from __future__ import annotations

import sys
import time
from fractions import Fraction

import alkahest as ak
import numpy as np
from alkahest import fex
from alkahest.experimental import rayleigh_bound, temple_bound

from common import env, log, save, timed

SEEDS = [9, 0, 1, 2, 3, 4, 5, 6, 7, 8]
if "--quick" in sys.argv:
    SEEDS = [9]


def main():
    rows = []
    for seed in SEEDS:
        prob = fex.Problem.many_body(2, 3, one_body=lambda r: r**2 / 8, pair=lambda r: 1 / r, loss="vmc")
        tpl = fex.Template.many_body("B(U(P),R2)", 2, 3, unary=["id", "sq", "exp", "log"], binary=["+"])
        row = {"system": "hooke", "omega": "1/2", "seed": seed, "N": 2, "D": 3}
        t0 = time.perf_counter()
        try:
            res = fex.solve_many_body(tpl, prob, rounds=2, walkers=128, steps=30, rng=np.random.default_rng(seed))
            row["solve_s"] = round(time.perf_counter() - t0, 3)
            row["skeleton"] = tpl.describe(res.e)
            vmc = getattr(res, "vmc", None)
            if vmc is not None:
                row["vmc_energy_statistical"] = float(vmc.energy)
                row["vmc_error_statistical"] = float(getattr(vmc, "error", float("nan")))
            out = fex.finalize_many_body(res, prob)
            row["total_s"] = round(time.perf_counter() - t0, 3)
            row["expr"] = str(out.get("expr"))
            row["energy"] = str(out.get("energy"))
            row["exact"] = bool(out.get("exact"))
            row["verification"] = out["verification"]["status"]
        except Exception as exc:
            row["error"] = f"{type(exc).__name__}: {exc}"
            row["total_s"] = round(time.perf_counter() - t0, 3)
        log(row)
        rows.append(row)

    # rigorous bounds on the closed form (separated: H = H_cm + H_rel)
    pool = ak.ExprPool()
    r = pool.symbol("r")
    half = pool.rational(1, 2)
    b = {}
    with timed(b):
        rel = rayleigh_bound(
            (1 + half * r) * ak.exp(-pool.rational(1, 8) * r**2), [r], pool.rational(1, 16) * r**2 + r**-1,
            coords="radial", dim=3, mass=Fraction(1, 2),
        )
        cm = rayleigh_bound(ak.exp(-half * r**2), [r], pool.rational(1, 4) * r**2, coords="radial", dim=3, mass=2)
        t = temple_bound(
            (1 + half * r) * ak.exp(-pool.rational(1, 8) * r**2), [r], pool.rational(1, 16) * r**2 + r**-1,
            coords="radial", dim=3, mass="1/2",
        )
    b.update(
        relative_rayleigh_upper=rel.upper, relative_tier=rel.tier, relative_exact_upper=rel.exact_upper,
        cm_rayleigh_upper=cm.upper, cm_exact_upper=cm.exact_upper,
        total_upper=rel.upper + cm.upper,
        relative_temple=[t.lower, t.upper], relative_temple_width=t.width, temple_rigorous=t.rigorous,
        temple_e1_source=getattr(t, "e1_source", None),
        note="relative motion: E_rel in [Temple, Rayleigh]; c.m. energy 3/4 exact; total 2",
    )
    log(b)
    save("exp3_hooke.json", {"env": env(), "runs": rows, "bounds": b})


if __name__ == "__main__":
    main()
