"""Experiment 7: certified energy brackets for helium (exact reference −2.903724377,
Pekeris 1959) — Rayleigh upper bounds and Temple lower bounds, exact tier.

Temple needs a proved ε₁ ≤ E₁ (the next level in the sector).  For helium-like
V and an exchange-symmetric trial, Alkahest derives ε₁ by Bazley's
intermediate problem (−2.16539, against the true 2¹S level −2.14597) and
certifies it by an exact rational inertia count.  Each row is a rigorous
interval that contains E₀; the lower bounds are loose (see README).
"""

from __future__ import annotations

import alkahest as ak
from alkahest.experimental import derive_e1_lower, rayleigh_bound, temple_bound

from common import env, log, save, timed

HE = -2.903724377034


def main():
    pool = ak.ExprPool()
    r1, r2, r12 = pool.symbol("r1"), pool.symbol("r2"), pool.symbol("r12")
    v = -2 * r1**-1 - 2 * r2**-1 + r12**-1
    hy = [r1, r2, r12]
    q = pool.rational
    trials = [
        ("unscreened e^{-2(r1+r2)}", ak.exp(-2 * (r1 + r2))),
        ("screened e^{-27/16 (r1+r2)}", ak.exp(-q(27, 16) * (r1 + r2))),
        ("Eckart open shell a=109/50, b=119/100", ak.exp(-q(109, 50) * r1 - q(119, 100) * r2) + ak.exp(-q(119, 100) * r1 - q(109, 50) * r2)),
        ("Hylleraas (1 + 3 r12/10) e^{-37/20 (r1+r2)}", (1 + q(3, 10) * r12) * ak.exp(-q(37, 20) * (r1 + r2))),
    ]
    rows = []
    for name, psi in trials:
        row = {"trial": name}
        with timed(row):
            try:
                t = temple_bound(psi, hy, v, coords="hylleraas")
                row.update(lower=t.lower, upper=t.upper, exact_upper=t.exact_upper, tier=t.tier,
                           rigorous=t.rigorous, e1_source=str(getattr(t, "e1_source", ""))[:200],
                           contains_exact=bool(t.lower <= HE <= t.upper),
                           upper_gap_to_exact=t.upper - HE, lower_gap_to_exact=HE - t.lower)
            except Exception as exc:
                row["error"] = f"{type(exc).__name__}: {exc}"
        log(row)
        rows.append(row)
    # Hylleraas 3-parameter trial e^{-a(r1+r2)} (1 + c r12 + d (r1-r2)^2), rational grid scan on the
    # Rayleigh quotient (every grid point is itself a valid upper bound), then Temple at the best point
    from fractions import Fraction as F

    best = None
    scan = {}
    with timed(scan):
        for a in [F(k, 100) for k in range(174, 190, 2)]:
            for cc in [F(k, 100) for k in range(20, 44, 4)]:
                for dd in [F(k, 100) for k in range(0, 20, 4)]:
                    psi = (1 + q(cc.numerator, cc.denominator) * r12 + q(dd.numerator, dd.denominator) * (r1 - r2) ** 2) * ak.exp(
                        -q(a.numerator, a.denominator) * (r1 + r2))
                    try:
                        u = rayleigh_bound(psi, hy, v, coords="hylleraas").upper
                    except Exception:
                        continue
                    if best is None or u < best[0]:
                        best = (u, a, cc, dd)
    scan["points"] = 8 * 6 * 5
    log("scan", scan, best)
    u, a, cc, dd = best
    name = f"Hylleraas-3 (1 + {cc} r12 + {dd} (r1-r2)^2) e^{{-{a} (r1+r2)}} (grid-scan best)"
    psi = (1 + q(cc.numerator, cc.denominator) * r12 + q(dd.numerator, dd.denominator) * (r1 - r2) ** 2) * ak.exp(
        -q(a.numerator, a.denominator) * (r1 + r2))
    row = {"trial": name, "scan_seconds": scan["seconds"]}
    with timed(row):
        t = temple_bound(psi, hy, v, coords="hylleraas")
    row.update(lower=t.lower, upper=t.upper, exact_upper=t.exact_upper, tier=t.tier, rigorous=t.rigorous,
               contains_exact=bool(t.lower <= HE <= t.upper), upper_gap_to_exact=t.upper - HE, lower_gap_to_exact=HE - t.lower)
    log(row)
    rows.append(row)
    # refine: maximise the Temple lower bound on a finer rational grid around the Rayleigh optimum
    def h3(a, cc, dd):
        return (1 + q(cc.numerator, cc.denominator) * r12 + q(dd.numerator, dd.denominator) * (r1 - r2) ** 2) * ak.exp(
            -q(a.numerator, a.denominator) * (r1 + r2))

    _, a0, c0, d0 = best
    bt = None
    scan2 = {}
    with timed(scan2):
        for da in range(-3, 4):
            for dc in range(-3, 4):
                for ddd in range(-3, 4):
                    a, cc, dd = a0 + F(da, 100), c0 + F(dc, 100), d0 + F(ddd, 100)
                    try:
                        t = temple_bound(h3(a, cc, dd), hy, v, coords="hylleraas")
                    except Exception:
                        continue
                    if bt is None or t.lower > bt[0]:
                        bt = (t.lower, a, cc, dd, t.upper)
    log("temple refine", scan2, bt)
    _, a, cc, dd, _ = bt
    row = {"trial": f"Hylleraas-3 (1 + {cc} r12 + {dd} (r1-r2)^2) e^{{-{a} (r1+r2)}} (max-Temple refine)", "scan_seconds": scan2["seconds"], "scan_points": 343}
    with timed(row):
        t = temple_bound(h3(a, cc, dd), hy, v, coords="hylleraas")
    row.update(lower=t.lower, upper=t.upper, exact_upper=t.exact_upper, exact_lower=t.exact_lower, tier=t.tier, rigorous=t.rigorous,
               contains_exact=bool(t.lower <= HE <= t.upper), upper_gap_to_exact=t.upper - HE, lower_gap_to_exact=HE - t.lower)
    log(row)
    rows.append(row)
    e1 = {}
    with timed(e1):
        d = derive_e1_lower(v, hy, coords="hylleraas", psi=ak.exp(-2 * (r1 + r2)))
    e1.update({k: (str(val)[:300]) for k, val in d.items()})
    e1["true_2_1S"] = -2.145974046
    log(e1)
    # Cartesian Gaussian trial: Rayleigh only, Boys functions
    x1, y1, z1, x2, y2, z2 = (pool.symbol(n) for n in ("x1", "y1", "z1", "x2", "y2", "z2"))
    vc = (-2 / ak.sqrt(x1**2 + y1**2 + z1**2) - 2 / ak.sqrt(x2**2 + y2**2 + z2**2)
          + 1 / ak.sqrt((x1 - x2) ** 2 + (y1 - y2) ** 2 + (z1 - z2) ** 2))
    row = {"trial": "Cartesian Gaussian e^{-3/5 (r1^2+r2^2)} (Rayleigh only)"}
    with timed(row):
        g = rayleigh_bound(ak.exp(-q(3, 5) * (x1**2 + y1**2 + z1**2 + x2**2 + y2**2 + z2**2)), [x1, y1, z1, x2, y2, z2], vc)
    row.update(upper=g.upper, tier=g.tier, rigorous=g.rigorous, contains_exact=bool(HE <= g.upper))
    log(row)
    rows.append(row)
    save("exp7_helium_bounds.json", {"env": env(), "exact_reference": HE, "rows": rows, "e1": e1})


if __name__ == "__main__":
    main()
