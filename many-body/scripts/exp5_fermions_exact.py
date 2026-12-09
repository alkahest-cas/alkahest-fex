"""Experiment 5: spinless fermions in a 1-D harmonic trap — exact antisymmetry and
the exact ground state E = N²/2.

(a) Every N: ψ_F = ∏_{i<j}(x_i − x_j) e^{−Σx²/2}; `exchange_symmetry_symbolic`
    proves antisymmetry for every N, `verify_many_body` proves Hψ = (N²/2)ψ for
    every N (negative control: E + 1 refuted).
(b) Concrete N = 2 … 8: the Slater determinant of the N lowest Hermite orbitals,
    its closed form (Vandermonde), exact antisymmetry and `verify_eigenstate`
    (a polynomial identity) for E = N²/2; E − ½ must be refuted.
(c) A refuted claim with a witness: a symmetric function claimed antisymmetric.
(d) Calogero–Moser at λ = 1 is |ψ_F| (bosonised free fermions): symmetric, same energy.
"""

from __future__ import annotations

import sys

import alkahest as ak
import alkahest.experimental as akx
from alkahest.experimental import (
    SlaterDeterminant,
    exchange_symmetry,
    exchange_symmetry_symbolic,
)

from common import env, log, save, timed

NMAX = 8 if "--quick" not in sys.argv else 5


def every_n():
    rows = []
    p = ak.ExprPool()
    x = p.symbol("x")
    N = p.symbol("N", "integer")
    i, j = p.symbol("i", "integer"), p.symbol("j", "integer")
    xi, xj = akx.particle(x, i), akx.particle(x, j)
    psi = akx.pair_product(xi - xj, i, j, N) * ak.exp(-akx.Sum(xi**2, i, 1, N) / 2)
    V = akx.Sum(xi**2, i, 1, N) / 2
    for name, E in (("E = N^2/2", N**2 / 2), ("E = N^2/2 + 1 (control)", N**2 / 2 + 1)):
        row = {"case": f"trap fermions, every N: {name}"}
        with timed(row):
            r = akx.verify_many_body(psi, V, E, x, N, concrete=(2, 3, 4))
        row["status"] = r["status"]
        row["concrete"] = [(c["n"], c["status"]) for c in r.get("concrete", [])]
        log(row)
        rows.append(row)
    row = {"case": "trap fermions, every N: exchange symmetry"}
    with timed(row):
        rep = exchange_symmetry_symbolic(psi, [x], N)
    row.update(kind=rep.kind, antisymmetric=rep.antisymmetric.status, symmetric=rep.symmetric.status,
               lemmas=[str(l)[:160] for l in rep.lemmas])
    log(row)
    rows.append(row)
    lam = p.symbol("lambda", "positive")
    cal = akx.pair_product(ak.abs(xi - xj) ** lam, i, j, N)
    row = {"case": "Calogero Jastrow prod|x_i-x_j|^lambda, every N: exchange symmetry"}
    with timed(row):
        row["kind"] = exchange_symmetry_symbolic(cal, [x], N).kind
    log(row)
    rows.append(row)
    return rows


def concrete():
    rows = []
    for n in range(2, NMAX + 1):
        pool = ak.ExprPool()
        X = pool.symbol("X")
        g = ak.exp(-(X**2) / 2)
        herm = [pool.integer(1), X]
        while len(herm) < n:
            k = len(herm) - 1
            herm.append(X * herm[-1] - k * herm[-2])  # probabilists' He_k
        xs = [pool.symbol(f"x{k}") for k in range(1, n + 1)]
        row = {"N": n}
        with timed(row, "build_s"):
            det = SlaterDeterminant([h * g for h in herm[:n]], [X], xs)
            cf = det.closed_form()
        row["closed_form"] = cf.get("kind")
        V = sum(v**2 for v in xs) / 2
        with timed(row, "antisym_s"):
            ex = exchange_symmetry(det.expand(), xs)
        row["exchange_kind"] = ex.kind
        with timed(row, "verify_s"):
            row["E=N^2/2"] = det.verify_eigenstate(V, pool.rational(n * n, 2)).status
        with timed(row, "control_s"):
            row["E=N^2/2-1/2 (control)"] = det.verify_eigenstate(V, pool.rational(n * n - 1, 2)).status
        log(row)
        rows.append(row)
    return rows


def witness():
    pool = ak.ExprPool()
    x1, x2, x3 = (pool.symbol(f"x{i}") for i in (1, 2, 3))
    gauss = ak.exp(pool.rational(-1, 2) * (x1**2 + x2**2 + x3**2))
    e2 = (x1 * x2 + x1 * x3 + x2 * x3) * gauss
    bad = exchange_symmetry(e2, [x1, x2, x3])
    w = bad.antisymmetric.witness
    return {"claim": "e2(x)·gauss antisymmetric", "status": bad.antisymmetric.status,
            "swap": w.get("swap") if w else None, "point": str(w.get("point")) if w else None}


def main():
    a = every_n()
    b = concrete()
    c = witness()
    log(c)
    save("exp5_fermions_exact.json", {"env": env(), "every_N": a, "concrete_N": b, "witness": c})


if __name__ == "__main__":
    main()
