"""Independent (SymPy-only, no Alkahest) check of the FEX-PG high-dimensional
PIDE examples, arXiv:2410.00835 eqs. (32)/(33) (labels eqn:3.9 / eqn:3.10 in
the source), which come from Lu, Guo, Yang & Zhu, arXiv:2307.02766 (TD-NN).

For u(t, x) = |x|^2 / d and jumps z ~ N(mu*1, s^2 I) at rate lam, the PIDE
operator is

    L u = u_t + b(x).grad u + 1/2 Tr(sigma sigma^T H(u))
          + lam * E[u(x+z) - u(x) - z.grad u(x)].

The Gaussian expectation is computed exactly: the integrand is a polynomial
in z, so every monomial is replaced by its Gaussian moment.

Run:  python3 scripts/erratum_check.py   (prints a table; exits 1 on surprise)
"""

from __future__ import annotations

import json
import sys

import sympy as sp


def gaussian_moment(k: int, mu, s):
    """E[z^k] for z ~ N(mu, s^2)."""
    z = sp.Symbol("z")
    t = sp.Symbol("t")
    mgf = sp.exp(mu * t + s**2 * t**2 / 2)
    return sp.expand(sp.diff(mgf, t, k).subs(t, 0)), z


def expectation(poly_expr, zs, mu, s):
    """E over independent z_i ~ N(mu, s^2) of a polynomial in zs."""
    p = sp.Poly(sp.expand(poly_expr), *zs)
    out = 0
    for monom, coeff in p.terms():
        term = coeff
        for k in monom:
            term *= gaussian_moment(k, mu, s)[0]
        out += term
    return sp.expand(out)


def operator(d: int, *, drift: str, sigma_kind: str, eps, theta, lam, mu, s):
    xs = sp.symbols(f"x1:{d + 1}", real=True)
    zs = sp.symbols(f"z1:{d + 1}", real=True)
    r2 = sum(v**2 for v in xs)
    u = r2 / d
    grad = sp.Matrix([sp.diff(u, v) for v in xs])
    H = sp.hessian(u, xs)
    if sigma_kind == "scalar":
        Sig = theta * sp.eye(d)
    else:  # theta * (I + S), S = ones on the first sub-diagonal (as printed)
        Sig = theta * (sp.eye(d) + sp.Matrix(d, d, lambda i, j: 1 if i == j + 1 else 0))
    diff_term = sp.Rational(1, 2) * (Sig * Sig.T * H).trace()
    X = sp.Matrix(xs)
    if drift == "linear":  # (eps/2) x . grad u     (eq. 32)
        drift_term = eps / 2 * (X.T * grad)[0]
    else:  # (eps/2) |x| x . grad u                 (eq. 33)
        drift_term = eps / 2 * sp.sqrt(r2) * (X.T * grad)[0]
    shifted = u.subs({v: v + z for v, z in zip(xs, zs)}, simultaneous=True)
    integrand = shifted - u - sum(z * g for z, g in zip(zs, grad))
    jump = lam * expectation(integrand, zs, mu, s)
    # u_t = 0 for this u
    return sp.simplify(drift_term + diff_term + jump), r2


def main() -> int:
    eps, theta, lam, mu, s = sp.symbols("epsilon theta lambda mu s", positive=True)
    rows = []
    ok = True
    for d in range(2, 9):
        # eq. (32): sigma = theta I (scalar), linear drift; printed RHS
        L32, r2 = operator(
            d, drift="linear", sigma_kind="scalar", eps=eps, theta=theta, lam=lam, mu=mu, s=s
        )
        rhs32_fexpg = lam * (mu**2 + s**2) + theta**2 + eps / 2 * r2  # FEX-PG as printed
        rhs32_tdnn = lam * (mu**2 + s**2) + theta**2 + eps / d * r2  # Lu et al. as printed
        res32_fexpg = sp.simplify(L32 - rhs32_fexpg)
        res32_tdnn = sp.simplify(L32 - rhs32_tdnn)
        # eq. (33): sigma = theta (I + S), radial drift; printed RHS (both papers)
        L33, r2 = operator(
            d, drift="radial", sigma_kind="bidiag", eps=eps, theta=theta, lam=lam, mu=mu, s=s
        )
        rhs33_printed = lam * (mu**2 + s**2) + sp.Rational(2 * d - 2, d) * theta**2 + eps / d * r2 ** sp.Rational(3, 2)
        rhs33_consistent = lam * (mu**2 + s**2) + sp.Rational(2 * d - 1, d) * theta**2 + eps / d * r2 ** sp.Rational(3, 2)
        res33_printed = sp.simplify(L33 - rhs33_printed)
        res33_consistent = sp.simplify(L33 - rhs33_consistent)
        row = {
            "d": d,
            "eq32_residual_vs_FEXPG_printed_rhs": str(res32_fexpg),
            "eq32_residual_vs_TDNN_printed_rhs": str(res32_tdnn),
            "eq33_residual_vs_printed_rhs": str(res33_printed),
            "eq33_residual_vs_(2d-1)/d_rhs": str(res33_consistent),
        }
        rows.append(row)
        ok &= sp.simplify(res33_printed - theta**2 / d) == 0
        ok &= res33_consistent == 0
        ok &= res32_tdnn == 0
        ok &= sp.simplify(res32_fexpg.subs(eps, 0)) == 0
    for r in rows:
        print(json.dumps(r))
    # General d: ||I + S||_F^2 counts the nonzeros: d diagonal + (d-1) sub-diagonal.
    dsym = sp.Symbol("d", positive=True, integer=True)
    print(
        "general d: 1/2 Tr(sigma sigma^T (2/d) I) = theta^2 ||I+S||_F^2 / d =",
        sp.simplify(theta**2 * (dsym + (dsym - 1)) / dsym),
    )

    # The printed eq. (33) is itself solvable: its RHS is the consistent one minus theta^2/d,
    # a constant, which u_t absorbs. Its exact solution is u = |x|^2/d + (theta^2/d)(T - t).
    t, T = sp.symbols("t T", real=True)
    for d in (3, 5):
        xs = sp.symbols(f"x1:{d + 1}", real=True)
        Lc, r2 = operator(d, drift="radial", sigma_kind="bidiag", eps=eps, theta=theta, lam=lam, mu=mu, s=s)
        # operator() assumed u_t = 0; the added (theta^2/d)(T-t) contributes u_t = -theta^2/d only
        printed = lam * (mu**2 + s**2) + sp.Rational(2 * d - 2, d) * theta**2 + eps / d * r2 ** sp.Rational(3, 2)
        ok &= sp.simplify(Lc - theta**2 / d - printed) == 0
    print("printed eq. (33) has exact solution |x|^2/d + (theta^2/d)(T-t): verified for d = 3, 5")
    # Relative L2 distance between that solution and the stated |x|^2/d on t in [0,1], x in [-1,1]^d
    # (uniform): ||delta||^2 = (theta^2/d)^2 E(1-t)^2 = (theta^2/d)^2/3 ; ||u||^2 = 1/9 + 4/(45 d).
    th2 = sp.Rational(1, 25)  # theta = 0.2
    for d in (25, 50, 75, 100):
        rel = sp.sqrt((th2 / d) ** 2 / 3) / sp.sqrt(sp.Rational(1, 9) + sp.Rational(4, 45 * d))
        print(f"  d = {d}: rel. L2(stated vs printed-equation solution) = {float(rel):.2e}")
    print("ALL-EXPECTED" if ok else "UNEXPECTED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
