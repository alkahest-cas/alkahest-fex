"""Neural-symbolic graphs: f(x) = const + sum_j component_j(coordinates), coordinates = pooled averages mean_i phi(x_i)."""
import re
import numpy as np
from numpy.polynomial import chebyshev as Ch
from scipy.interpolate import BSpline
from scipy.optimize import least_squares
import alkahest as ak

PN = ("a", "b", "c", "e", "g", "h", "k", "m", "p", "q")          # free parameters allowed in formulas (v4: 10, for FEX candidates)


class Formula:
    """A formula in one variable with free parameters, parsed, differentiated and compiled by Alkahest."""
    cache = {}

    def __new__(cls, text, var="w"):
        if (text, var) not in cls.cache:
            o = super().__new__(cls); o._init(text, var); cls.cache[text, var] = o
        return cls.cache[text, var]

    def _init(self, text, var):
        if len(text) > 160:
            raise ValueError("formula too long")
        self.text, self.var, self.pool = text, var, ak.ExprPool()
        names = set(re.findall(r"[A-Za-z_]\w*", text))
        self.S = {n: self.pool.symbol(n) for n in (var, *PN)}; sym = dict(self.S)
        self.expr = ak.parse(text, self.pool, sym)
        if set(sym) != set(self.S):
            raise ValueError(f"unknown names {sorted(set(sym) - set(self.S))}; use {var} and {PN}")
        self.params = [n for n in PN if n in names]
        outs = [self.expr] + [ak.diff(self.expr, self.S[q]).value for q in self.params]
        self.f = ak.compile_expr(outs, [self.S[var], *(self.S[q] for q in self.params)])

    def __call__(self, w, p=(), jac=False):
        w = np.asarray(w, float); z = w.ravel()
        with np.errstate(all="ignore"):
            r = np.asarray(ak.numpy_eval(self.f, z, *(np.full_like(z, float(q)) for q in p)))
        return r.reshape(-1, *w.shape) if jac else r[0].reshape(w.shape)

    def bind(self, p):
        """Text with parameter values filled in."""
        v = dict(zip(self.params, p))
        return re.sub(r"[A-Za-z_]\w*", lambda m: f"({v[m[0]]:.6g})" if m[0] in v else m[0], self.text)


class Coord:
    """mean_i w_i*phi(x_i); phi is a formula in t (kind 'symbolic') or a Chebyshev expansion (kind 'learned')."""
    def __init__(self, formula=None, params=(), cheb=None, weights=None):
        self.formula, self.params, self.weights = formula, tuple(params), weights
        self.cheb = None if cheb is None else np.asarray(cheb, float)
        self.kind = "learned" if cheb is not None else "weighted" if weights is not None else "symbolic"

    tag = ""                    # tells several learned functions apart

    def phi(self, t):
        return Ch.chebval(t, self.cheb) if self.cheb is not None else Formula(self.formula, "t")(t, self.params)

    def __call__(self, x):
        h = self.phi(x); return h.mean(1) if self.weights is None else h@self.weights/x.shape[1]

    @property
    def name(self):
        if self.cheb is not None:
            return "learned" + self.tag
        return ("weighted " if self.weights is not None else "") + (Formula(self.formula, "t").bind(self.params) if self.params else self.formula)

    def range(self):
        v = self.phi(np.linspace(-1, 1, 2001)); s = 1 if self.weights is None else np.abs(self.weights).mean()
        return float(v.min()*s), float(v.max()*s)


def pair_features(X, deg=4):
    """Neighbour-pair averages mean_i T_a(x_i) T_b(x_{i+1}), a, b = 0..deg (not both 0): a basis for learned pair functions."""
    T = [np.ones_like(X), X]
    for _ in range(deg - 1):
        T.append(2*X*T[-1] - T[-2])
    L, R = [t[:, :-1] for t in T], [t[:, 1:] for t in T]
    return np.stack([(L[a]*R[b]).mean(1) for a in range(deg + 1) for b in range(deg + 1) if a + b], 1)


PAIR = {"x_i*x_j": lambda a, b: a*b, "abs(x_i-x_j)": lambda a, b: np.abs(a - b), "(x_i-x_j)^2": lambda a, b: (a - b)**2}
EXTREME = {"max(t)": lambda X: X.max(1), "min(t)": lambda X: X.min(1)}


class FeatCoord(Coord):
    """v3, a wider hypothesis space: a neighbour-pair average mean_i psi(x_i, x_{i+1}) (library psi, or learned in the
    pair_features basis) or an extreme max_i / min_i x_i. Not a pooled average of one input, so phi() does not exist."""
    def __init__(self, label, kind, coef=None):
        super().__init__(None); self.label, self.kind, self.coef = label, kind, None if coef is None else np.asarray(coef, float)

    @property
    def nfree(self):
        return 0 if self.coef is None else len(self.coef) - 1

    def __call__(self, X):
        if self.kind == "extreme":
            return EXTREME[self.label](X)
        if self.coef is not None:
            return pair_features(X)@self.coef
        return PAIR[self.label](X[:, :-1], X[:, 1:]).mean(1)

    def phi(self, t):
        raise ValueError(f"{self.name} is not an average of one input")

    @property
    def name(self):
        return ("neighbour mean " if self.kind == "pair" else "") + self.label

    def range(self):
        if self.kind == "extreme":
            return -1., 1.
        g = np.linspace(-1, 1, 201); A, B = np.meshgrid(g, g)
        v = PAIR[self.label](A, B) if self.coef is None else pair_features(np.stack([A.ravel(), B.ravel()], 1))@self.coef*1.
        return float(v.min()), float(v.max())


def make_coord(k):
    """A coordinate from its library name."""
    if k in EXTREME:
        return FeatCoord(k, "extreme")
    if k in PAIR:
        return FeatCoord(k, "pair")
    return Coord(k)


class Comp:
    """One additive component: 'flex' (spline while searching, a tanh network in the final model) or 'symbolic'."""
    def __init__(self, on, text=None):
        self.on, self.text, self.params = tuple(on), text, None
        self.K = None

    @property
    def kind(self):
        return "symbolic" if self.text else "flex"


def spl(z, lo, hi, K):
    k = 3; u = np.clip((z - lo)/(hi - lo), 0, 1); kn = np.r_[[0]*k, np.linspace(0, 1, K-k+1), [1]*k]
    return BSpline(kn, np.eye(K), k)(u)


def spl_d(z, lo, hi, K):
    k = 3; u = np.clip((z - lo)/(hi - lo), 0, 1); kn = np.r_[[0]*k, np.linspace(0, 1, K-k+1), [1]*k]
    return BSpline(kn, np.eye(K), k).derivative()(u)/(hi - lo)


GRID = {1: [(5,), (8,), (13,), (20,), (30,)], 2: [(8, 5), (13, 6), (20, 6), (30, 6), (5, 8), (6, 13), (6, 20), (6, 30), (13, 13), (20, 12), (20, 20), (30, 13), (13, 30)], 3: [(8, 5, 5), (13, 5, 5), (5, 13, 5), (5, 5, 13)]}


class Fit:
    """Least-squares fit of a graph. Flexible parts are linear (splines); formula parameters use variable projection."""
    def __init__(self, coords, comps, X, y, Z=None, Ks=None):
        self.coords, self.comps, self.n = coords, comps, len(y)
        self.Z = np.column_stack([c(X) for c in coords]) if Z is None else Z
        self.lo, self.hi = self.Z.min(0), self.Z.max(0) + 1e-12; self.y = y
        fx = [i for i, c in enumerate(comps) if c.kind == "flex"]; best = None
        Ks = dict(Ks or {}); cur = {i: Ks.get(i, GRID[len(comps[i].on)][2 if len(comps[i].on) < 3 else 0]) for i in fx}
        for i in [i for i in fx if i not in Ks] or [None]:       # one pass of coordinate descent on resolution
            opts = [cur] if i is None else [{**cur, i: K} for K in GRID[len(comps[i].on)] if np.prod(K) < .3*self.n] or [cur]
            for o in opts:
                r = self._solve(o)
                if best is None or r["bic"] < best["bic"]:
                    best, cur = r, o
        self.__dict__.update(best); self.K = cur

    def block(self, Z, i, K, deriv=None):
        cols = None
        for j, (a, k) in enumerate(zip(self.comps[i].on, K)):
            B = (spl_d if deriv == j else spl)(Z[:, a], self.lo[a], self.hi[a], k)
            cols = B if cols is None else (cols[:, :, None]*B[:, None, :]).reshape(len(Z), -1)
        return cols[:, :-1] if len(K) == 1 else cols

    def _solve(self, Ks):
        n, y = self.n, self.y; A = np.column_stack([np.ones(n)] + [self.block(self.Z, i, K) for i, K in sorted(Ks.items())])
        U, s, Vt = np.linalg.svd(A, full_matrices=False); q = s > 1e-9*s[0]; U, s, Vt = U[:, q], s[q], Vt[q]
        P = lambda M: M - U@(U.T@M); sy = [(c, Formula(c.text)) for c in self.comps if c.kind == "symbolic"]; np_ = [len(f.params) for _, f in sy]; tot = sum(np_)
        def parts(p):
            o, k = [], 0
            for (c, f), m in zip(sy, np_):
                o.append(f(self.Z[:, c.on[0]], p[k:k+m], jac=True)); k += m
            return o
        pbest, rss = np.empty(0), None
        if sy:
            def res(p):
                v = P(y - sum(q[0] for q in parts(p))); return np.where(np.isfinite(v), v, 1e6)
            def jac(p):
                J = np.concatenate([q[1:] for q in parts(p)]).T; return -P(np.where(np.isfinite(J), J, 0))
            if tot:
                r = np.random.default_rng(0); warm = np.concatenate([c.params if c.params is not None else getattr(f, "warm", None) if getattr(f, "warm", None) is not None and len(f.warm) == m else [np.nan]*m for (c, f), m in zip(sy, np_)])
                starts = [warm] if not np.isnan(warm).any() else [np.where(np.isnan(warm), r.choice([-1, 1], tot)*np.exp(r.uniform(-1.6, 2.1, tot)), warm) for _ in range(10)] + [np.ones(tot)]
                for p0 in starts:
                    if not np.isfinite(res(p0)).all() or np.abs(res(p0)).max() > 1e5:
                        continue
                    try:
                        o = least_squares(res, p0, jac, method="trf", x_scale="jac", max_nfev=60)
                    except (ValueError, np.linalg.LinAlgError):
                        continue
                    if rss is None or 2*o.cost < rss*(1 - 1e-9):
                        rss, pbest = 2*o.cost, o.x
            else:
                rss = float(np.sum(res(pbest)**2))
        if sy and rss is None:
            return dict(bic=np.inf, rss=np.inf, k=0, p=pbest, coef=np.zeros(A.shape[1]), dof=1)
        target = y - (sum(q[0] for q in parts(pbest)) if sy else 0)
        coef = Vt.T@((U.T@target)/s); rss = float(np.sum((target - A@coef)**2)) + 1e-300; k = int(q.sum()) + tot
        return dict(bic=n*np.log(rss/n) + k*np.log(n), rss=rss, k=k, p=pbest, coef=coef, dof=n - k)

    def comp_values(self, Z):
        """Value of each component at coordinate rows Z (clipped to the fitted range)."""
        Z = np.clip(Z, self.lo, self.hi); out, j, k = [None]*len(self.comps), 1, 0
        for i, K in sorted(self.K.items()):
            B = self.block(Z, i, K); out[i] = B@self.coef[j:j+B.shape[1]]; j += B.shape[1]
        for i, c in enumerate(self.comps):
            if c.kind == "symbolic":
                f = Formula(c.text); m = len(f.params); out[i] = f(Z[:, c.on[0]], self.p[k:k+m]); k += m
        return out

    def params_of(self, i):
        k = 0
        for j, c in enumerate(self.comps):
            if c.kind == "symbolic":
                m = len(Formula(c.text).params)
                if j == i:
                    return self.p[k:k+m]
                k += m

    def predict(self, X=None, Z=None):
        Z = np.column_stack([c(X) for c in self.coords]) if Z is None else Z
        return self.coef[0] + sum(self.comp_values(Z))

    def grad(self, Z, a):
        """d prediction / d coordinate a (flexible parts, central difference)."""
        h = 1e-4*(self.hi[a] - self.lo[a]); E = np.zeros(Z.shape[1]); E[a] = h
        return (self.predict(Z=Z + E) - self.predict(Z=Z - E))/(2*h)

    def outside(self, X):
        Z = np.column_stack([c(X) for c in self.coords]); return float(np.mean(((Z < self.lo) | (Z > self.hi)).any(1)))


def structure(comps):
    return "single" if len(comps) == 1 and len(comps[0].on) == 1 else "joint" if len(comps) == 1 else "additive"
