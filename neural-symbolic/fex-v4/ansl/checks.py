"""Property checks (v3). A planner chooses what to check; these functions decide whether it holds.

Two kinds of verdict:
- on data, about f: is the neural curve of a component consistent with a shape property over the range the data cover?
  supported / rejected / undecided, with the same detection limit as every other test (an effect of size tau must be seen).
- by proof, about a formula: does a fitted formula have the property over the whole possible range of its coordinate?
  proved / disproved / undecided, by Alkahest's verified_sign on the derivative (rigorous ball arithmetic).

A property that the problem statement gives (or a planner asks to require) is enforced on formulas only if the data do
not reject it. It then constrains the formula outside the data, where the data say nothing."""
import numpy as np
from scipy.optimize import lsq_linear
from scipy.stats import f as Fdist
import alkahest as ak
from .core import effect_upper
from .model import Formula

PROPS = ("increasing", "decreasing", "convex", "concave")


def greville(K):
    kn = np.r_[[0]*3, np.linspace(0, 1, K - 2), [1]*3]
    return np.array([kn[j+1:j+4].mean() for j in range(K)])


def shape_map(prop, K):
    """Coefficients c (length K, c[K-1] = 0 as in Fit.block) = M @ theta, with bounds on theta, that give the shape."""
    if prop in ("increasing", "decreasing"):
        M = np.array([[1. if m > j else 0. for m in range(1, K)] for j in range(K)])*(-1 if prop == "increasing" else 1)
        return M, np.zeros(K - 1), np.full(K - 1, np.inf)
    x = greville(K); r = lambda v: np.maximum(v, 0)
    M = np.column_stack([x - x[-1]] + [r(x - x[m]) - r(x[-1] - x[m]) for m in range(1, K - 1)])
    lo, hi = np.r_[-np.inf, np.zeros(K - 2)], np.r_[np.inf, np.full(K - 2, np.inf)]
    if prop == "concave":
        lo, hi = np.r_[-np.inf, np.full(K - 2, -np.inf)], np.r_[np.inf, np.zeros(K - 2)]
    return M, lo, hi


def data_check(g, i, prop, tau, alpha):
    """g: a Fit whose component i is a neural curve of one coordinate. Constrained against free least squares."""
    if prop not in PROPS:
        raise ValueError(f"property must be one of {PROPS}")
    K = g.K[i]
    if len(K) != 1:
        raise ValueError("only components of one variable")
    K = K[0]; n = g.n; sy = [c for c in g.comps if c.kind == "symbolic"]
    yy = g.y - sum((v for v, c in zip(g.comp_values(g.Z), g.comps) if c.kind == "symbolic"), np.zeros(n))
    blocks = {j: g.block(g.Z, j, Kj) for j, Kj in sorted(g.K.items())}
    A = np.column_stack([np.ones(n)] + list(blocks.values()))
    cu, *_ = np.linalg.lstsq(A, yy, rcond=None); rss_u = float(np.sum((yy - A@cu)**2))
    M, lo, hi = shape_map(prop, K); Bi = blocks[i]@M[:K-1]
    cols = [np.ones((n, 1))] + [Bi if j == i else b for j, b in blocks.items()]; Ac = np.column_stack(cols)
    lb = np.concatenate([[-np.inf]] + [lo if j == i else np.full(b.shape[1], -np.inf) for j, b in blocks.items()])
    ub = np.concatenate([[np.inf]] + [hi if j == i else np.full(b.shape[1], np.inf) for j, b in blocks.items()])
    sc = np.linalg.norm(Ac, axis=0) + 1e-300
    o = lsq_linear(Ac/sc, yy, bounds=(lb*sc, ub*sc), lsmr_tol="auto", max_iter=5000)
    rss_c = float(np.sum((yy - (Ac/sc)@o.x)**2))
    rank = np.linalg.matrix_rank(A); dof = n - rank - sum(len(Formula(c.text).params) for c in sy); m = K - 1
    s2 = rss_u/dof; Fs = max(rss_c - rss_u, 0)/m/s2; p = float(Fdist.sf(Fs, m, dof))
    up = float(np.sqrt(effect_upper(Fs, m, dof)*m*s2/n)); a = g.comps[i].on[0]
    st = "rejected" if p < alpha else "supported" if up < tau else "undecided"
    return dict(status=st, p=p, violation_rms=float(np.sqrt(max(rss_c - rss_u, 0)/n)), effect_upper_bound=up, relevant_effect=float(tau),
                checked_on=[round(float(g.lo[a]), 4), round(float(g.hi[a]), 4)], queries=0)


def prove(text, params, prop, lo, hi):
    """Does the fitted formula have the property on [lo, hi]? Rigorous: 'proved', 'disproved' or 'undecided'."""
    F = Formula(text); x = F.S["w"]; e = F.expr
    if len(params):
        e = ak.subs(e, {F.S[q]: float(v) for q, v in zip(F.params, params)})
    d = ak.diff(e, x).value
    if prop in ("convex", "concave"):
        d = ak.diff(d, x).value
    pred = "nonnegative" if prop in ("increasing", "convex") else "nonpositive"
    try:
        v = ak.verified_sign(d, [(x, float(lo), float(hi))], pred)
    except Exception as err:                                  # an expression the prover cannot enclose
        return "undecided", str(err)[:80]
    return {"true": "proved", "false": "disproved"}.get(v, "undecided"), None
