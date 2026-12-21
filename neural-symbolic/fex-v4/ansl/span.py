"""Learn several inner functions at once, without a library.

f(x) = F(<phi_1>, ..., <phi_r>) with unknown phi_j is a multi-index model on the pooled Chebyshev averages T(x). Steps:
1. a low-rank tanh network y ~ a.tanh(W C T + b) finds the r-dimensional span C (Levenberg-Marquardt, started from gradients);
2. if F is additive, its Hessians are diagonal in the right basis of that span: joint diagonalisation finds the basis;
3. Gauss-Newton polishes the curves with spline outer functions; 4. library functions inside the span replace learned curves if BIC agrees."""
import itertools
import numpy as np
from numpy.polynomial import chebyshev as Ch
from .model import Coord, Comp, Fit

DEG = 15


def features(X):
    T = np.empty((len(X), DEG)); a, b = np.ones_like(X), X            # Chebyshev recurrence, pooled on the fly
    for k in range(DEG):
        T[:, k] = b.mean(1); a, b = b, 2*X*b - a
    return T


def lm(res_jac, p, iters=60):
    r, J = res_jac(p, True); c = r@r; lam = 1e-2
    for _ in range(iters):
        A, g = J.T@J, J.T@r; dA = np.diag(A) + 1e-10*np.trace(A)/len(p); ok = False
        for _ in range(8):
            try: q = p - np.linalg.solve(A + lam*np.diag(dA), g)
            except np.linalg.LinAlgError: lam *= 10; continue
            c2 = float(np.sum(res_jac(q, False)[0]**2))
            if c2 < c: ok = True; break
            lam *= 5
        if not ok: break
        done = c - c2 < 1e-4*c; p, c, lam = q, c2, max(lam/5, 1e-9); r, J = res_jac(p, True)
        if done: break
    return p, c


def net_span(T, y, r, K, C0, seed=0, iters=60):
    """Fit y = a.tanh(W (T C') + b) + c with C of shape (r, m)."""
    n, m = T.shape; q = np.random.default_rng(seed)
    C0 = np.linalg.qr(C0.T)[0].T; Z = T@C0.T; s = Z.std(0); C0 = C0/s[:, None]; Z = Z/s; W = q.normal(size=(K, r)); W *= (q.uniform(.3, 2.5, K)/np.linalg.norm(W, axis=1))[:, None]; b = -np.sum(W*Z[q.integers(n, size=K)], 1)
    H = np.column_stack([np.tanh(Z@W.T + b), np.ones(n)]); co = np.linalg.solve(H.T@H + 1e-4*np.eye(K+1), H.T@y); i1, i2, i3, i4 = r*m, r*m + K*r, r*m + K*r + K, r*m + K*r + 2*K
    un = lambda p: (p[:i1].reshape(r, m), p[i1:i2].reshape(K, r), p[i2:i3], p[i3:i4], p[-1]); reg = 1e-5*np.sqrt(n)*y.std()
    def rj(p, jac):
        C, W, b, a, c = un(p); Z = T@C.T; H = np.tanh(Z@W.T + b); res = np.r_[H@a + c - y, reg*p]
        if not jac: return res, None
        S = (1 - H**2)*a; G = S@W; return res, np.vstack([np.column_stack([(G[:, :, None]*T[:, None, :]).reshape(n, -1), (S[:, :, None]*Z[:, None, :]).reshape(n, -1), S, H, np.ones(n)]), reg*np.eye(len(p))])
    p, c = lm(rj, np.r_[C0.ravel(), W.ravel(), b, co], iters); return un(p), float(np.sum(rj(p, False)[0][:n]**2)), len(p)


def grad_hess(net, Z):
    _, W, b, a, _ = net; H = np.tanh(Z@W.T + b); S = (1 - H**2)*a; return S@W, np.einsum("nk,ki,kj->nij", -2*H*S, W, W)


def additive_basis(net, T, rng):
    """Rows A such that F is as additive as possible in A z. Simultaneous diagonalisation of Hessians, best of several random pairs."""
    Z = T@net[0].T; r = Z.shape[1]; Hs = grad_hess(net, Z[rng.choice(len(Z), min(300, len(Z)), replace=False)])[1]; best = (np.inf, np.eye(r))
    for _ in range(60):
        H1, H2 = (np.tensordot(rng.normal(size=len(Hs)), Hs, 1) for _ in range(2))
        try: V = np.linalg.eig(np.linalg.solve(H2, H1))[1]
        except np.linalg.LinAlgError: continue
        if np.abs(V.imag).max() > 1e-8 or np.linalg.cond(V.real) > 1e4: continue
        V = V.real; D = np.einsum("ia,nij,jb->nab", V, Hs, V); dg = np.einsum("naa->na", D); s = np.sqrt((dg**2).mean(0)) + 1e-300; E = D/np.sqrt(s[:, None]*s[None]); off = float((E**2).mean(0).sum() - np.trace((E**2).mean(0)))
        if off < best[0]: best = (off, np.linalg.inv(V))
    return best


def as_coord(q):
    return q if isinstance(q, Coord) else Coord(q)


def make(C, fixed):
    L = [j for j in range(len(C)) if fixed[j] is None]
    out = []
    for j in range(len(C)):
        if fixed[j] is not None: out.append(as_coord(fixed[j])); continue
        c = Coord(cheb=np.r_[0, C[j]]); c.tag = "" if len(L) == 1 else f"_{L.index(j)+1}"; out.append(c)
    return out


def polish(X, T, y, C, fixed, comps, iters=15):
    """Gauss-Newton on all learned curves together, outer splines re-solved at each step (variable projection)."""
    C = np.array([c/np.abs(c).max() for c in C]); L = [j for j in range(len(C)) if fixed[j] is None]; Zf = {j: as_coord(fixed[j])(X) for j in range(len(C)) if fixed[j] is not None}
    def fit(C, Ks=None): return Fit(make(C, fixed), [Comp(c) for c in comps], None, y, np.column_stack([Zf[j] if j in Zf else T@C[j] for j in range(len(C))]), Ks)
    f = fit(C); lam = 1e-3
    for _ in range(iters if L else 0):
        D = np.column_stack([f.grad(f.Z, j)[:, None]*T for j in L]); B = np.column_stack([np.ones(len(y))] + [f.block(f.Z, i, K) for i, K in sorted(f.K.items())]); r = y - f.predict(Z=f.Z)
        U, s, _ = np.linalg.svd(B, full_matrices=False); U = U[:, s > 1e-9*s[0]]; P = D - U@(U.T@D); A = P.T@P; g = P.T@(r - U@(U.T@r)); ok = False
        for _ in range(5):
            st = np.linalg.solve(A + lam*np.diag(np.diag(A) + 1e-9*np.trace(A)/len(A)), g).reshape(len(L), -1); C2 = C.copy(); C2[L] += st; C2[L] /= np.abs(C2[L]).max(1, keepdims=True); h = fit(C2, f.K)
            if h.rss < f.rss: ok = True; break
            lam *= 10
        if not ok: break
        done = f.rss - h.rss < 1e-4*f.rss; C, f, lam = C2, h, max(lam/10, 1e-9)
        if done: break
    return C, fit(C)


def cost(f, fixed):
    """BIC including the hidden parameters of learned curves (scale is free)."""
    return f.bic + sum(DEG - 1 for q in fixed if q is None)*np.log(f.n)


def name(X, T, y, C, fixed, comps, lib, tol=.12):
    """Replace learned curves by library functions lying in the learned span, as long as BIC improves."""
    t = np.linspace(-1, 1, 401); C, f = polish(X, T, y, C, fixed, comps); fixed = list(fixed)
    while True:
        V = np.column_stack([np.ones_like(t)] + [c.phi(t) for c in f.coords]); cand = []
        for k in lib:
            if k in fixed: continue
            v = Coord(k).phi(t); q = np.linalg.lstsq(V, v, rcond=None)[0]; e = np.std(v - V@q)/np.std(v)
            if e < tol: cand.append((e, k, q[1:]*V[:, 1:].std(0)/v.std()))
        tries = []
        for e, k, w in sorted(cand, key=lambda q: q[0])[:4]:
            for j in range(len(C)):
                if fixed[j] is None and abs(w[j]) > .1: tries.append((k, j))
        best = None
        for k, j in tries[:8]:
            g2 = list(fixed); g2[j] = k; C2, h = polish(X, T, y, C, g2, comps, 6)
            if cost(h, g2) < cost(f, fixed) and (best is None or cost(h, g2) < cost(best[1], best[2])): best = (C2, h, g2)
        if best is None: return C, f, fixed
        C, f, fixed = best


NEGLIGIBLE = .002      # an extra coordinate must explain more than this share of f's spread


CANCEL = 5.            # parts of a sum may not be larger than this many times f itself


def cancels(f):
    """G(u+ev) - G(u-ev) imitates a product with two nearly equal coordinates and large opposite parts. Such sums are artefacts."""
    if len(f.comps) > 1:
        R = np.abs(np.corrcoef(f.Z.T)) - np.eye(len(f.comps))
        if R.max() > .9995: return True
    return len(f.comps) > 1 and max(float(np.std(v)) for v in f.comp_values(f.Z)) > CANCEL*float(np.std(f.y))


def prune(X, T, y, f, fixed, lib):
    """Drop coordinates one at a time, refit the rest, and keep the smaller graph unless it is clearly worse."""
    cheb = lambda c: c.cheb[1:] if c.cheb is not None else Ch.chebinterpolate(c.phi, DEG)[1:]
    fixed = list(fixed); dropped = []
    while len(f.coords) > 1:
        best = None; r = len(f.coords); joint = len(f.comps) == 1
        for j in range(r):
            keep = [i for i in range(r) if i != j]
            if fixed[j] is not None and isinstance(fixed[j], Coord): continue                   # a position-weighted average is tested separately
            C = np.array([cheb(f.coords[i]) for i in keep]); fx = [fixed[i] for i in keep]; comps = [tuple(range(r - 1))] if joint else [(i,) for i in range(r - 1)]
            for fr in {tuple(fx), tuple(q if isinstance(q, Coord) else None for q in fx)}:       # survivors may move: free them again
                try: C2, g, fr = name(X, T, y, C, list(fr), comps, lib)
                except (np.linalg.LinAlgError, ValueError): continue
                loss = np.sqrt(max(g.rss - f.rss, 0)/f.n)/y.std()
                if cancels(g): continue
                if (cost(g, fr) < cost(f, fixed) or loss < NEGLIGIBLE) and (best is None or g.rss < best[0].rss): best = (g, fr, float(loss))
        if best is None: break
        f, fixed, loss = best; dropped.append(loss)
    return f, fixed, dropped


def search(X, y, lib, start=None, maxr=4, seed=0):
    """Best additive and joint model for each number of learned coordinates. Returns [(cost, Fit, fixed)]."""
    T = features(X); sd = T.std(0); Ts = T/sd; yy = (y - y.mean())/y.std(); n = len(y); rng = np.random.default_rng(seed); K0 = 24 if n >= 800 else 10
    full, rs0, _ = net_span(Ts, yy, DEG, K0, np.eye(DEG), seed, 25); G = grad_hess(full, Ts@full[0].T)[0]@full[0]; V = np.linalg.svd(G, full_matrices=False)[2]; out, last = [], np.inf
    for r in range(1, maxr + 1):
        S = [V[:r]] + ([np.asarray(start)[:r]*sd] if start is not None and len(start) >= r else []); nets = []
        for i, C0 in enumerate(S): nets.append(net_span(Ts, yy, r, (16, 40, 48, 48)[r-1] if n >= 800 else 10, C0, seed + i))
        net, rss, _ = min(nets, key=lambda q: q[1]); C = net[0]/sd; st = []
        if r > 1:
            A = additive_basis(net, Ts, rng)[1]; st.append((A@C, [(j,) for j in range(r)]))
        else: st.append((C, [(0,)]))
        if r in (2, 3): st.append((np.linalg.qr(C.T)[0].T, [tuple(range(r))]))
        here = np.inf
        for C1, comps in st:
            try: C2, f, fx = name(X, T, y, C1, [None]*r, comps, lib)
            except (np.linalg.LinAlgError, ValueError): continue
            if cancels(f): continue
            c = cost(f, fx); out.append((c, f, fx)); here = min(here, c)
        if here > last - 5: break                                  # one more coordinate did not pay
        last = here
    out.sort(key=lambda q: q[0]); best = None
    for _, f, fx in out[:2]:
        g, fx, dropped = prune(X, T, y, f, fx, lib); loss = np.sqrt(max(g.rss - out[0][1].rss, 0)/n)/y.std(); r = (len(g.coords), cost(g, fx))
        if (loss < NEGLIGIBLE or cost(g, fx) < out[0][0]) and (best is None or r < best[0]): best = (r, g, fx, dropped)
    return (best[1], best[2], best[3]) if best else (out[0][1], out[0][2], [])
