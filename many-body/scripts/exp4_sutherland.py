"""Experiment 4: Calogero–Sutherland (N particles on a ring of length L, 1/sin² pair
interaction) — proved for every N by the symbolic-N verifier.

This one is *not* found by FEX: the pooled pair leaves apply one unary φ to
r_ij with no inner scale, so the Jastrow factor ∏|sin(π r_ij/L)|^λ (a log of a
sin of a scaled distance) is outside the search space (GAPS).  The closed form
is supplied by hand (Sutherland 1971) and Alkahest proves it for every N,
symbolic λ and L.  Also: the independent concrete-N expansion check at
N = 2 … 5 with a time limit (N = 5 was refused by a term cap on 12/07).
"""

from __future__ import annotations

import multiprocessing as mp

import alkahest as ak
import alkahest.experimental as akx

from common import env, log, save, timed


def build():
    p = ak.ExprPool()
    x, N = p.symbol("x"), p.symbol("N")
    i, j = p.symbol("i"), p.symbol("j")
    lam, L = p.symbol("lambda"), p.symbol("L")
    kappa = p.pi() / L
    xi, xj = akx.particle(x, i), akx.particle(x, j)
    sn = ak.sin(kappa * (xi - xj))
    psi = akx.pair_product(ak.abs(sn) ** lam, i, j, N)
    V = lam * (lam - 1) * kappa**2 * akx.pair_sum(sn**-2, i, j, N)
    E = kappa**2 * lam**2 * N * (N**2 - 1) / 6
    return p, x, N, lam, psi, V, E


def concrete(n, q, lam_value=None):
    p, x, N, lam, psi, V, E = build()
    if lam_value is not None:
        sub = {lam: p.integer(lam_value)}
        psi, V, E = ak.subs(psi, sub), ak.subs(V, sub), ak.subs(E, sub)
    try:
        r = akx.verify_many_body_concrete(psi, V, E, x, N, n)
        q.put(f"{r.get('status')} (method: {r.get('method')})")
    except Exception as exc:
        q.put(f"error: {type(exc).__name__}: {exc}")


def main():
    p, x, N, lam, psi, V, E = build()
    rows = []
    row = {"case": "sutherland_every_N"}
    with timed(row):
        r = akx.verify_many_body(psi, V, E, x, N, concrete=(2, 3, 4))
    row.update(
        status=r["status"],
        concrete=[(c["n"], c["status"]) for c in r.get("concrete", [])],
        conditions=r.get("conditions", []),
        domain=r.get("domain"),
    )
    log(row)
    rows.append(row)
    row = {"case": "sutherland_every_N_lambda=2"}
    two = {lam: p.integer(2)}
    with timed(row):
        r = akx.verify_many_body(ak.subs(psi, two), ak.subs(V, two), ak.subs(E, two), x, N, concrete=(2, 3, 4))
    row.update(status=r["status"], concrete=[(c["n"], c["status"]) for c in r.get("concrete", [])],
               conditions=r.get("conditions", []))
    log(row)
    rows.append(row)
    row = {"case": "sutherland_wrong_energy (negative control)"}
    with timed(row):
        r = akx.verify_many_body(psi, V, E + 1, x, N, concrete=(2,))
    row["status"] = r["status"]
    log(row)
    rows.append(row)
    for n, lv in ((5, None), (5, 2), (6, 2)):
        row = {"case": f"independent concrete expansion, N={n}, lambda={'symbolic' if lv is None else lv}", "timeout_s": 300}
        ctx = mp.get_context("spawn")
        q = ctx.Queue()
        pr = ctx.Process(target=concrete, args=(n, q, lv))
        with timed(row):
            pr.start()
            pr.join(300)
            if pr.is_alive():
                pr.terminate()
                row["status"] = "timeout (300 s)"
            else:
                row["status"] = q.get() if not q.empty() else f"exit {pr.exitcode}"
        log(row)
        rows.append(row)
    save("exp4_sutherland.json", {"env": env(), "rows": rows})


if __name__ == "__main__":
    main()
