"""Experiment 2: N coupled oscillators (Moshinsky model generalised) — FEX at
small N in D = 1, 2, 3, exact finalize, lift to every N; then a proof for
every N *and every dimension D* (symbolic D, #653).

H = Σ_m (−½Δ_m + ½|x_m|²) + ½ Σ_{i<j} r_ij²   (ω = 1, k = 1).
Reference (normal modes): log ψ = −½Σ|x_m|² − (Ω−1)/(2N) Σ r_ij², Ω = √(1 + N),
E₀ = D/2 (1 + (N−1)Ω).

Part B (symbolic D): the lifted closed form, re-written with component sums
Σ_{c=1}^{D}, is passed to `verify_many_body(..., dim=D)`; and the same for
general ω, Ω (k = (Ω²−ω²)/N) and the D-dimensional Calogero-type model of the
test suite.  The rewrite to symbolic D is done by this script, by hand from
the lifted form — `lift_many_body` itself lifts in N only.
"""

from __future__ import annotations

import sys
import time

import alkahest as ak
import alkahest.experimental as akx
import numpy as np
from alkahest import fex

from common import env, log, save, timed

NS = [2, 3, 4, 5, 6, 7, 8]
PLAN = {3: [0, 1, 2], 1: [0, 1, 2], 2: [0, 1, 2]}
if "--quick" in sys.argv:
    NS, PLAN = [2, 3, 4], {3: [0]}


def problem(n, d):
    return fex.Problem.many_body(n, d, one_body=lambda r: r**2 / 2, pair=lambda r: r**2 / 2)


def part_a():
    rows, lifts = [], []
    for d, seeds in PLAN.items():
        for seed in seeds:
            results = []
            for n in NS:
                prob = problem(n, d)
                tpl = fex.Template.many_body("B(P2,R2)", n, d)
                rng = np.random.default_rng(1000 * seed + 10 * d + n)
                pts = fex.sample_particles(300, n, d, min_distance=0.05, rng=rng)
                row = {"system": "coupled_oscillators", "seed": seed, "N": n, "D": d}
                t0 = time.perf_counter()
                try:
                    res = fex.solve_many_body(tpl, prob, pts, epochs=30, batch=32, rng=rng)
                    row["solve_s"] = round(time.perf_counter() - t0, 3)
                    out = fex.finalize_many_body(res, prob, template=tpl, points=pts)
                    row["total_s"] = round(time.perf_counter() - t0, 3)
                    row["skeleton"] = tpl.describe(res.e)
                    row["expr"] = str(out.get("expr"))
                    row["energy"] = str(out["energy"])
                    row["energy_float"] = out.get("energy_float")
                    row["energy_reference"] = d / 2 * (1 + (n - 1) * np.sqrt(1 + n))
                    row["exact"] = bool(out.get("exact"))
                    row["verification"] = out["verification"]["status"]
                    if out.get("exact") and out["verification"]["status"] == "exactly_verified":
                        results.append((prob, out))
                except Exception as exc:
                    row["error"] = f"{type(exc).__name__}: {exc}"
                    row["total_s"] = round(time.perf_counter() - t0, 3)
                log(row)
                rows.append(row)
            lift = {"system": "coupled_oscillators", "D": d, "seed": seed, "from_N": [o["particles"][0] for _, o in results]}
            with timed(lift, "lift_s"):
                try:
                    lifted = fex.lift_many_body(results)
                    lift["status"] = lifted["status"]
                    lift["energy_N"] = str(lifted["energy"])
                    lift["psi"] = str(lifted["psi"])
                    ver = lifted.get("verification") or {}
                    lift["concrete"] = [(c.get("n"), c.get("status")) for c in ver.get("concrete", [])]
                    lift["conditions"] = ver.get("conditions", [])
                    lift["domain"] = ver.get("domain")
                    pool = results[0][0].jet.pool
                    Nsym = pool.symbol("N")
                    lift["energy_at"] = {}
                    for big in (10, 100, 1000):
                        val = ak.subs(lifted["energy"], {Nsym: pool.integer(big)})
                        lift["energy_at"][big] = {"exact": str(ak.simplify(val)), "float": float(d / 2 * (1 + (big - 1) * np.sqrt(1 + big)))}
                except Exception as exc:
                    lift["status"] = f"error: {type(exc).__name__}: {exc}"
            log(lift)
            lifts.append(lift)
    return rows, lifts


def part_b():
    p = ak.ExprPool()
    x, N, D, c = p.symbol("x"), p.symbol("N"), p.symbol("D"), p.symbol("c")
    i, j, k = p.symbol("i"), p.symbol("j"), p.symbol("k")
    om, Om = p.symbol("omega"), p.symbol("Omega")
    co = lambda a: akx.particle(x, a, c)  # noqa: E731
    n2 = lambda a: akx.Sum(co(a) ** 2, c, 1, D)  # noqa: E731
    r2 = lambda a, b: akx.Sum((co(a) - co(b)) ** 2, c, 1, D)  # noqa: E731
    dot = lambda m, a, b: akx.Sum((co(m) - co(a)) * (co(m) - co(b)), c, 1, D)  # noqa: E731
    out = []

    def run(name, psi, V, E, note, **kw):
        row = {"case": name, "note": note}
        with timed(row):
            try:
                r = akx.verify_many_body(psi, V, E, x, N, dim=D, concrete=(2,), **kw)
                row["status"] = r["status"]
                for key in ("dims", "degree_in_d", "body_points", "conditions"):
                    if key in r:
                        row[key] = r[key]
            except Exception as exc:
                row["status"] = f"error: {type(exc).__name__}: {exc}"
        log(row)
        out.append(row)

    # (1) the lifted FEX closed form (omega = k = 1), written for symbolic D
    sq = ak.sqrt(N + 1)
    psi = ak.exp(-akx.Sum(n2(i), i, 1, N) / 2 - (sq - 1) / (2 * N) * akx.pair_sum(r2(i, j), i, j, N))
    V = akx.Sum(n2(i), i, 1, N) / 2 + akx.pair_sum(r2(i, j), i, j, N) / 2
    E = D * (1 + (N - 1) * sq) / 2
    run("oscillators_lifted_FEX_form", psi, V, E, "omega = k = 1; FEX-lifted form, every N and every D")
    run("oscillators_lifted_wrong_D", psi, V, E + (D - 3) / 2, "negative control: wrong D-dependence (must not verify)")
    # (2) general omega, Omega
    a = (Om - om) / N
    kk = (Om**2 - om**2) / N
    psi = ak.exp(-om / 2 * akx.Sum(n2(i), i, 1, N) - a / 2 * akx.pair_sum(r2(i, j), i, j, N))
    V = om**2 / 2 * akx.Sum(n2(i), i, 1, N) + kk / 2 * akx.pair_sum(r2(i, j), i, j, N)
    run("oscillators_general", psi, V, D * (om / 2 + (N - 1) * Om / 2), "symbolic omega, Omega; every N and every D")
    # (3) D-dimensional Calogero-type model (lambda = 2)
    lam = p.integer(2)
    psi = akx.pair_product(r2(i, j) ** (lam / 2), i, j, N) * ak.exp(-om / 2 * akx.Sum(n2(i), i, 1, N))

    def f(m, a_, b_):
        return dot(m, a_, b_) * r2(m, a_) ** -1 * r2(m, b_) ** -1

    tri = f(i, j, k) + f(j, i, k) + f(k, i, j)
    T = 2 * akx.Sum(akx.Sum(akx.Sum(tri, k, j + 1, N), j, i + 1, N), i, 1, N)
    V = om**2 / 2 * akx.Sum(n2(i), i, 1, N) + lam * (lam + D - 2) * akx.pair_sum(r2(i, j) ** -1, i, j, N) + lam**2 / 2 * T
    E = om * D * N / 2 + lam * om * N * (N - 1) / 2
    run("calogero_type_D_dim", psi, V, E, "lambda = 2 with the 3-body term T; reduces to Calogero-Moser at D = 1")
    return out


def main():
    rows, lifts = part_a() if "--b-only" not in sys.argv else ([], [])
    b = part_b()
    save("exp2_oscillators.json", {"env": env(), "runs": rows, "lifts": lifts, "symbolic_D": b})


if __name__ == "__main__":
    main()
