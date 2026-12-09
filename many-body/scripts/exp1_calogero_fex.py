"""Experiment 1: Calogero–Moser (harmonic trap + g/r², 1-D) — FEX search at
small N, exact finalize at each N, lift to a proof for every N.

H = −½ Σ ∂ᵢ² + ½ Σ xᵢ² + g Σ_{i<j} (xᵢ − xⱼ)⁻²,  g = λ(λ − 1).
Reference (Calogero 1971): log ψ = λ Σ log|xᵢ − xⱼ| − Σ xᵢ²/2, E₀ = N/2 + λN(N−1)/2.

For each coupling λ ∈ {2, 3} and seed ∈ {0, 1, 2}: FEX (`B(P,R2)`, 30 epochs,
300 points) at N = 3 … 7, `finalize_many_body` (exact energy at that N), then
`lift_many_body` over the five N.  Afterwards the lifted energy is evaluated
at N = 10, 100, 1000, and — as an *independent float64 sanity check*, not a
proof — the local energy of the lifted ψ is evaluated from hand-written
derivatives at random configurations with N = 10, 100, 1000.
"""

from __future__ import annotations

import sys
import time

import alkahest as ak
import numpy as np
from alkahest import fex

from common import env, log, save, timed

NS = [3, 4, 5, 6, 7]
SEEDS = [0, 1, 2]
LAMS = [2, 3, 1.5]
SCALE_N = [10, 20, 40, 80, 120]
if "--quick" in sys.argv:
    NS, SEEDS, LAMS, SCALE_N = [3, 4, 5], [0], [2], [10]


def problem(n, lam):
    g = lam * (lam - 1)
    return fex.Problem.many_body(n, 1, one_body=lambda r: r**2 / 2, pair=lambda r: g / r**2)


def local_energy_float(n, lam, rng, samples=5):
    """E_L = −½ Σ (∂²v + (∂v)²) + V for v = λ Σ log|xᵢ−xⱼ| − Σ x²/2 (hand derivatives)."""
    g = lam * (lam - 1)
    out = []
    for _ in range(samples):
        x = np.sort(rng.normal(size=n) * np.sqrt(lam * n) * 0.5)
        d = x[:, None] - x[None, :]
        np.fill_diagonal(d, np.inf)
        inv = 1.0 / d
        dv = lam * inv.sum(axis=1) - x
        d2v = -lam * (inv**2).sum(axis=1) - 1.0
        iu = np.triu_indices(n, 1)
        V = 0.5 * (x**2).sum() + g * (1.0 / (x[:, None] - x[None, :])[iu] ** 2).sum()
        out.append(-0.5 * (d2v + dv**2).sum() + V)
    return np.array(out)


def _scale_one(n, q, scaled_tol=True):
    # solve_many_body's target_loss (1e-20) is absolute; the centred loss of the exact solution grows with
    # the energy scale (~N^2), so at N = 80 the physical solution (4e-19) misses it while the singular
    # lambda -> 1 - lambda solution (smaller energies) passes.  scaled_tol=True scales it like N^4.
    tol = 1e-20 * max(1.0, (n / 20) ** 4) if scaled_tol else 1e-20
    row = {"lambda": 2, "N": n, "seed": 0, "target_loss": tol}
    try:
        prob = problem(n, 2)
        tpl = fex.Template.many_body("B(P,R2)", n, 1)
        rng = np.random.default_rng(5000 + n)
        # wider cloud at large N (sampling with min_distance fails otherwise); the proof does not use the points
        pts = fex.sample_particles(300, n, 1, scale=max(1.0, n**0.5 / 1.5), min_distance=0.01, rng=rng)
        row["sample_scale"] = max(1.0, n**0.5 / 1.5)
        t0 = time.perf_counter()
        res = fex.solve_many_body(tpl, prob, pts, epochs=30, batch=32, rng=rng, target_loss=tol)
        row["solve_s"] = round(time.perf_counter() - t0, 3)
        row["skeleton"] = tpl.describe(res.e)
        sel = (res.attempts or [{}])[0].get("selection") or {}
        row["selected_physical"] = sel.get("physical")
        row["exact_solutions_seen"] = [round(s_["energy"], 6) for s_ in sel.get("solutions", [])]
        # the default cap of the exact check is 20 000 pieces (about N = 37); raised here
        out = fex.finalize_many_body(res, prob, template=tpl, points=pts, verify_max_terms=3_000_000)
        row["total_s"] = round(time.perf_counter() - t0, 3)
        row["energy"] = str(out["energy"])
        row["params_exact"] = [str(p) for p in out.get("params", [])]
        row["pieces"] = out["verification"].get("pieces")
        row["verify_s"] = out["verification"].get("seconds")
        row["energy_reference"] = n / 2 + 2 * n * (n - 1) / 2
        row["exact"] = bool(out.get("exact"))
        row["verification"] = out["verification"]["status"]
    except Exception as exc:
        row["error"] = f"{type(exc).__name__}: {exc}"
    q.put(row)


def scale(limit=900, scaled_tol=True, ns=None):
    """FEX + exact finalize directly at larger N (no lift), each with a time limit."""
    import multiprocessing as mp

    rows = []
    for n in ns or SCALE_N:
        ctx = mp.get_context("spawn")
        q = ctx.Queue()
        pr = ctx.Process(target=_scale_one, args=(n, q, scaled_tol))
        t0 = time.perf_counter()
        pr.start()
        pr.join(limit)
        if pr.is_alive():
            pr.terminate()
            row = {"lambda": 2, "N": n, "seed": 0, "status": f"timeout ({limit} s)"}
        else:
            row = q.get() if not q.empty() else {"N": n, "status": f"exit {pr.exitcode}"}
        row["wall_s"] = round(time.perf_counter() - t0, 3)
        log(row)
        rows.append(row)
        if "timeout" in str(row.get("status", "")):
            break
    return rows


def main():
    if "--scale-only" in sys.argv:
        import json

        from common import RESULTS

        d = json.loads((RESULTS / "exp1_calogero.json").read_text())
        d["fex_at_large_N_default_tol"] = scale(scaled_tol=False, ns=[40, 80])
        d["fex_at_large_N"] = scale()
        save("exp1_calogero.json", d)
        return
    rows, lifts = [], []
    for lam in LAMS:
        for seed in SEEDS:
            results = []
            for n in NS:
                prob = problem(n, lam)
                tpl = fex.Template.many_body("B(P,R2)", n, 1)
                rng = np.random.default_rng(int(1000 * seed + 10 * lam + n))
                pts = fex.sample_particles(300, n, 1, min_distance=0.05, rng=rng)
                row = {"system": "calogero_moser", "lambda": lam, "g": lam * (lam - 1), "seed": seed, "N": n, "D": 1}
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
                    row["energy_reference"] = n / 2 + lam * n * (n - 1) / 2
                    row["exact"] = bool(out.get("exact"))
                    row["verification"] = out["verification"]["status"]
                    if out.get("exact") and out["verification"]["status"] == "exactly_verified":
                        results.append((prob, out))
                except Exception as exc:  # report, never hide
                    row["error"] = f"{type(exc).__name__}: {exc}"
                    row["total_s"] = round(time.perf_counter() - t0, 3)
                log(row)
                rows.append(row)
            lift = {"system": "calogero_moser", "lambda": lam, "seed": seed, "from_N": [o["particles"][0] for _, o in results]}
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
                        val = ak.simplify(ak.subs(lifted["energy"], {Nsym: pool.integer(big)}))
                        lift["energy_at"][big] = str(getattr(val, "value", val))
                except Exception as exc:
                    lift["status"] = f"error: {type(exc).__name__}: {exc}"
            log(lift)
            lifts.append(lift)
    # independent float64 check of the closed form at large N
    rng = np.random.default_rng(7)
    checks = []
    for lam in [l for l in LAMS if l != 1.5]:
        for n in (10, 100, 1000):
            row = {"lambda": lam, "N": n}
            with timed(row):
                el = local_energy_float(n, lam, rng)
            ref = n / 2 + lam * n * (n - 1) / 2
            row.update(
                E_formula=ref,
                E_L_samples=el.tolist(),
                max_rel_dev=float(np.max(np.abs(el - ref)) / ref),
                note="float64, hand-written derivatives of the lifted closed form; numeric sanity check, not a proof",
            )
            log(row)
            checks.append(row)
    sc0 = scale(scaled_tol=False, ns=[40, 80])
    sc = scale()
    save("exp1_calogero.json", {"env": env(), "runs": rows, "lifts": lifts, "large_N_float_check": checks,
                                "fex_at_large_N_default_tol": sc0, "fex_at_large_N": sc})


if __name__ == "__main__":
    main()
