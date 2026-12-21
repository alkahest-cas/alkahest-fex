"""Structure tests. *_q query the target; *_d use only the table."""
import itertools
import numpy as np
from numpy.polynomial import chebyshev as Ch
from scipy.stats import chi2
from .core import broad, sequential_null, nested_F, ALPHA, BudgetError

MAX_ROUNDS = 60       # give up (undecided) when almost no matching pairs of inputs exist
from .model import Coord, Comp, Fit, Formula, pair_features

INNER = ["t", "t^2", "t^3", "t^4", "abs(t)", "sin(2*t)", "cos(2*t)", "sin(3*t)", "cos(3*t)", "exp(t)", "tanh(3*t)"]
GRID_T = np.linspace(-1, 1, 17)


# ------------------------------------------------------------ approach 1: queries
def symmetry_q(src, noise, tau, alpha=ALPHA):
    """Swap blocks that hold very different values, plus random permutations."""
    d = src.d
    def gen(n):
        r = src.rng; lo, hi = broad(n, d, r), broad(n, d, r); x = np.where(r.random((n, 1)) < .5, hi, lo).copy(); y = x.copy()
        for k in range(n):
            if k % 4 == 3:
                y[k] = x[k][r.permutation(d)]; continue
            w = int(r.choice([d//2, d//4, d//8])); I = np.arange(w); J = np.arange(d - w, d)      # contiguous ends
            if k % 4 == 2:
                q = r.permutation(d); I, J = q[:w], q[w:2*w]
            s = r.uniform(.4, 1); x[k, I], x[k, J] = np.clip(s + .2*x[k, I], -1, 1), np.clip(-s + .2*x[k, J], -1, 1)
            y[k] = x[k]; y[k, I], y[k, J] = x[k, J], x[k, I]
        return src.query(x) - src.query(y)
    return sequential_null(src, noise, gen, 2, tau, alpha=alpha)


def additive_q(src, noise, tau, alpha=ALPHA):
    """Mixed second difference over two halves of the variables."""
    d = src.d
    def gen(n):
        r = src.rng; a, b = broad(n, d, r), broad(n, d, r); out = 0
        M = np.argsort(r.random((n, d)), 1) < d//2
        for i, j in itertools.product((0, 1), (0, 1)):
            out = out + (-1)**(i+j)*src.query(np.where(M, b if i else a, b if j else a))
        return out
    return sequential_null(src, noise, gen, 4, tau, alpha=alpha)


def inner_curves_q(src, noise, B=100):
    """Set a few inputs to t and watch f from many base points. The SVD rank counts coordinates that the test can see."""
    d, T = src.d, len(GRID_T); u0 = src.used; xb = broad(B, d, src.rng); m = 1
    for m in (1, 4):                                    # move more inputs only if the signal is weak
        z = np.repeat(xb, T, 0); z[:, :m] = np.tile(GRID_T, B)[:, None]
        R = src.query(z).reshape(B, T); R = R - R.mean(1, keepdims=True); s = np.sqrt(noise.var)
        U, sv, Vt = np.linalg.svd(R, full_matrices=False); thr = 1.15*s*(np.sqrt(B) + np.sqrt(T-1)); rank = int((sv > thr).sum())
        if rank and sv[0] > 8*thr:
            break
    L = {k: Formula(k, "t")(GRID_T) for k in INNER}; L = {k: v - v.mean() for k, v in L.items()}; fits = []
    for c in itertools.combinations(L, max(1, min(rank, 3))):
        Q = np.linalg.qr(np.stack([L[k] for k in c], 1))[0]; q = float(np.sum((R - R@Q@Q.T)**2)/noise.var)
        fits.append((q/(B*(T - 1 - len(c))), c, chi2.sf(q, B*(T-1-len(c)))))
    fits.sort(key=lambda q: q[0]); cheb = [Ch.chebfit(GRID_T, Vt[k], 9) for k in range(max(rank, 1))]
    return dict(rank=rank, singular_values_over_threshold=[round(float(q), 2) for q in (sv/thr)[:5]], best=list(fits[0][1]), chi2_per_dof=float(fits[0][0]), p=float(fits[0][2]),
                runner_up=list(fits[1][1]), runner_up_chi2=float(fits[1][0]), inputs_moved=m, cheb=cheb, curve=Vt[:max(rank, 1)], queries=src.used - u0)


def match(x, target, coords, iters=40):
    """Move rows of x inside the cube until their coordinates equal target (Gauss-Newton)."""
    x = x.copy(); n, d = x.shape; h = 1e-5
    for _ in range(iters):
        e = target - np.column_stack([c(x) for c in coords])
        J = np.stack([(c.phi(np.clip(x+h, -1, 1)) - c.phi(np.clip(x-h, -1, 1)))/(np.clip(x+h, -1, 1) - np.clip(x-h, -1, 1))*(1 if c.weights is None else c.weights)/d for c in coords], 1)
        G = J@J.transpose(0, 2, 1) + 1e-12*np.eye(len(coords)); x = np.clip(x + np.einsum("nrd,nr->nd", J, np.linalg.solve(G, e[..., None])[..., 0]), -1, 1)
    return x, np.abs(target - np.column_stack([c(x) for c in coords])).max(1) < 1e-9


def sufficiency_q(src, noise, tau, coords, alpha=ALPHA):
    """Two inputs with equal coordinates but otherwise different must give the same f."""
    def gen(n):
        A, B, k, t = [], [], 0, 0
        while k < n:
            t += 1
            if t > MAX_ROUNDS: raise BudgetError("no matching pairs")
            r = src.rng; a, b = broad(4*n, src.d, r), broad(4*n, src.d, r); za, zb = (np.column_stack([c(v) for c in coords]) for v in (a, b))
            j = np.argmin((((za[:, None] - zb[None])/(za.std(0) + 1e-9))**2).sum(-1), 1)       # start from a nearby partner
            b, ok = match(b[j], za, coords); A.append(a[ok]); B.append(b[ok]); k += int(ok.sum())
        return src.query(np.concatenate(A)[:n]) - src.query(np.concatenate(B)[:n])
    return sequential_null(src, noise, gen, 2, tau, alpha=alpha)


def outer_additive_q(src, noise, tau, coords, alpha=ALPHA):
    """Rectangles in coordinate space: first coordinate against the others."""
    def gen(n):
        out, k, t = [], 0, 0
        while k < n:
            t += 1
            if t > MAX_ROUNDS: raise BudgetError("no matching pairs")
            r = src.rng; N = 4*n; a, b = broad(N, src.d, r), broad(N, src.d, r); a, b = .8*a, .8*b
            za, zb = (np.column_stack([c(v) for c in coords]) for v in (a, b)); z3, z4 = za.copy(), zb.copy(); z3[:, 0], z4[:, 0] = zb[:, 0], za[:, 0]
            x3, o3 = match(a, z3, coords); x4, o4 = match(b, z4, coords); ok = np.flatnonzero(o3 & o4)[:n]
            if len(ok):
                out.append(src.query(a[ok]) + src.query(b[ok]) - src.query(x3[ok]) - src.query(x4[ok])); k += len(ok)
        return np.concatenate(out)
    return sequential_null(src, noise, gen, 4, tau, alpha=alpha)


def spread(src, n, coords):
    """Choose n points that cover coordinate space evenly. Generating candidates is free; only n are evaluated."""
    P = broad(8000, src.d, src.rng); Z = np.column_stack([c(P) for c in coords]); Z = (Z - Z.min(0))/(np.ptp(Z, 0) + 1e-12)
    b = {1: 400, 2: 22, 3: 9}.get(Z.shape[1], 5); cell = np.ravel_multi_index(np.minimum((Z*b).astype(int), b-1).T, (b,)*Z.shape[1])
    _, inv, cnt = np.unique(cell, return_inverse=True, return_counts=True); w = 1/cnt[inv]
    return P[src.rng.choice(len(P), n, replace=False, p=w/w.sum())]


# ------------------------------------------------------------ approach 2: a fixed table
def select_coords_d(X, y, maxr=3):
    """Compare flexible models on every small set of library averages, by BIC. Returns the best model of each size."""
    M = {k: Coord(k) for k in INNER}; Z = {k: c(X) for k, c in M.items()}; out = []
    for r in range(1, maxr+1):
        res = []
        pool = itertools.combinations(INNER, r) if r < 3 else [c for c in itertools.combinations(INNER, 3) if set(out[-1][0][1]) <= set(c) or set(out[-1][1][1]) <= set(c)]
        for c in pool:
            zz = np.column_stack([Z[k] for k in c]); KK = (13,) if len(y) >= 400 else (5,)
            cp = [Comp((i,)) for i in range(r)]
            f = Fit([M[k] for k in c], cp, None, y, zz, {i: (30,) if len(y) >= 1000 and i == 0 else KK for i in range(r)}) if r > 1 else Fit([M[c[0]]], cp, None, y, zz)
            bic = f.bic
            if r == 2:
                for K2 in ((13, 6), (6, 13)) if len(y) >= 600 else ((8, 5), (5, 8)):
                    bic = min(bic, Fit([M[k] for k in c], [Comp((0, 1))], None, y, zz, {0: K2}).bic)
                h = Fit([M[k] for k in c], cp, None, y, zz, {0: KK, 1: (30,)}) if len(y) >= 1000 else f; bic = min(bic, h.bic)
            res.append((float(bic), c))
        res.sort(key=lambda q: q[0]); top = []
        for _, c in res[:10]:                                       # full-resolution refit of the short list
            zz = np.column_stack([Z[k] for k in c]); fs = [Fit([M[k] for k in c], [Comp((i,)) for i in range(r)], None, y, zz)]
            if r == 2:
                fs.append(Fit([M[k] for k in c], [Comp((0, 1))], None, y, zz))
            top.append((float(min(f.bic for f in fs)), c))
        out.append(sorted(top, key=lambda q: q[0]))
    return out


def cheb_features(X, deg=9):
    return np.stack([Ch.chebval(X, np.eye(deg+1)[k]).mean(1) for k in range(1, deg+1)], 1)


def learn_coordinate(X, y, base=(), feats=None, start=None, iters=25):
    """Add one learned coordinate z = T c to given base coordinates: y = sum F_j(base_j) + F(Tc). Gauss-Newton on c.

    Returns (c, fit). T holds pooled Chebyshev averages (a learned inner function) or the inputs (position weights)."""
    T = cheb_features(X) if feats is None else feats; m = T.shape[1]; base = list(base); nb = len(base); best = None
    Zb = np.column_stack([c(X) for c in base]) if base else np.empty((len(y), 0)); cps = [Comp((j,)) for j in range(nb+1)]; dummy = base + [Coord("t")]
    if nb:
        f0 = Fit(base, cps[:nb], None, y, Zb); B0 = np.column_stack([np.ones(len(y))] + [f0.block(Zb, i, K) for i, K in f0.K.items()])
    else:
        B0 = np.ones((len(y), 1))
    starts = [np.linalg.lstsq(np.column_stack([T, B0]), y, rcond=1e-9)[0][:m]] + ([np.asarray(start)] if start is not None else [])
    fit = lambda c, Ks=None: Fit(dummy, cps, None, y, np.column_stack([Zb, T@c]), Ks)
    for c in starts:
        if not np.abs(c).max() > 0:
            continue
        c = c/np.abs(c).max(); lam = 1.; f = fit(c)
        for _ in range(iters):
            D = f.grad(f.Z, nb)[:, None]*T; B = np.column_stack([np.ones(len(y))] + [f.block(f.Z, i, K) for i, K in sorted(f.K.items())])
            step = np.linalg.lstsq(np.column_stack([D, B]), y - f.predict(Z=f.Z), rcond=1e-8)[0][:m]; c2 = c + lam*step; c2 = c2/np.abs(c2).max(); g = fit(c2, f.K)
            if g.rss < f.rss:
                done = f.rss - g.rss < 1e-6*f.rss; c, f, lam = c2, g, min(1., 2*lam)
                if done:
                    break
            else:
                lam /= 3
                if lam < 1e-2:
                    break
        f = fit(c)
        if best is None or f.bic < best[1].bic:
            best = c, f
    return best


def residual_F(fit, X, y, extra, tau, alpha=ALPHA):
    """Do extra columns explain the residual of a fitted graph? Nested F test against the same flexible basis."""
    A = [np.ones(len(y))] + [fit.block(fit.Z, i, K) for i, K in sorted(fit.K.items())]
    yy = y - sum((v for v, c in zip(fit.comp_values(fit.Z), fit.comps) if c.kind == "symbolic"), np.zeros(len(y)))
    A = np.column_stack(A); E = extra - extra.mean(0); E = E/(E.std(0) + 1e-300)
    def rss(M):
        U, s, _ = np.linalg.svd(M, full_matrices=False); U = U[:, s > 1e-8*s[0]]; return float(np.sum((yy - U@(U.T@yy))**2)), U.shape[1]
    r0, k0 = rss(A); r1, k1 = rss(np.column_stack([A, E]))
    if k1 == k0 or len(y) - k1 < 20:
        return dict(status="undecided", reason="too few rows", queries=0)
    v = nested_F(r0, r1, k1 - k0, len(y) - k1, len(y), tau, alpha); left = float(np.sqrt(r1/(len(y) - k1)))
    if v["status"] == "supported" and left > tau:
        v.update(status="undecided", reason=f"an rms of {left:.3g} stays unexplained; it may be noise or structure this test cannot see")
    return v


def symmetry_d(fit, X, y, tau, alpha=ALPHA):
    """Position matters iff per-position terms explain what the pooled model leaves."""
    return residual_F(fit, X, y, X - X.mean(1, keepdims=True), tau, alpha)


def sufficiency_d(fit, X, y, tau, alpha=ALPHA):
    """Do other pooled averages (and their squares) explain the residual?"""
    M = np.stack([Ch.chebval(X, np.eye(8)[k]).mean(1) for k in range(1, 8)], 1); M = M - M.mean(0)
    W = np.column_stack([pair_features(X, 2), X.max(1), X.min(1)])           # v3: neighbour pairs and extremes can be missing too
    return residual_F(fit, X, y, np.column_stack([M, M[:, :4]**2, M[:, :1]*M[:, 1:4], W]), tau, alpha)
