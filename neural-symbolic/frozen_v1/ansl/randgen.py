"""Randomly generated hidden functions with known structure. Test split: seeds 0-999. Development split: seeds 10000+.

Every target has standard deviation 1 on broad inputs. Planners never see this file."""
import numpy as np
from numpy.polynomial import chebyshev as Ch
from .core import broad

LIB = {"t": lambda t: t, "t^2": lambda t: t**2, "t^3": lambda t: t**3, "t^4": lambda t: t**4, "abs(t)": np.abs, "sin(2*t)": lambda t: np.sin(2*t), "cos(2*t)": lambda t: np.cos(2*t),
       "sin(3*t)": lambda t: np.sin(3*t), "cos(3*t)": lambda t: np.cos(3*t), "exp(t)": np.exp, "tanh(3*t)": lambda t: np.tanh(3*t)}
FAMILIES = ["single", "single", "additive2", "additive2", "additive2", "additive3", "joint", "joint", "weighted", "control"]
TT = np.linspace(-1, 1, 801)


def rand_inner(r):
    k = r.integers(5); a, b = r.uniform(1.5, 4), r.uniform(-.6, .6)
    if k == 0: return f"t*exp(-{a:.2f}*t^2)", lambda t: t*np.exp(-a*t**2)
    if k == 1: return f"sin({a:.2f}*t+{b:.2f})", lambda t: np.sin(a*t + b)
    if k == 2: return f"1/(1+{a:.2f}*(t-{b:.2f})^2)", lambda t: 1/(1 + a*(t - b)**2)
    if k == 3: return f"tanh({a:.2f}*(t-{b:.2f}))", lambda t: np.tanh(a*(t - b))
    c = np.r_[0, r.normal(size=int(r.integers(2, 6)))]; return "random polynomial", lambda t: Ch.chebval(t, c)


def gp(r, dim=1):
    """Smooth random function on [0,1]^dim (Gaussian process by random Fourier features): no short formula."""
    l = r.uniform(.12, .4); W, b, a = r.normal(size=(300, dim))/l, r.uniform(0, 2*np.pi, 300), r.normal(size=300)/np.sqrt(150)
    return lambda u: np.cos(np.asarray(u)@W.T + b)@a


def rand_outer(r, lo, hi):
    """Outer function of w on [lo, hi]; returns (class, text, function). class: library | other formula | no formula."""
    h = max(abs(lo), abs(hi)); q = r.random(); b = r.choice([-1, 1])*r.uniform(1., 4.)/h; c = r.uniform(lo, hi)
    if q < .4:
        k = r.integers(8)
        return [("library", "a*w", lambda w: w*np.sign(b)), ("library", "a*sin(b*w)", lambda w: np.sin(b*w)), ("library", "a*tanh(b*w)", lambda w: np.tanh(b*w)), ("library", "a*exp(b*w)", lambda w: np.exp(.7*b*w)),
                ("library", "a*w+b*w^2", lambda w: b*w + .3*(b*w)**2), ("library", "a*w+b*w^3", lambda w: b*w - .2*(b*w)**3), ("library", "a*cos(b*w)", lambda w: np.cos(b*w)), ("library", "a/(1+b^2*w^2)", lambda w: 1/(1 + (b*w)**2))][k]
    if q < .6:
        B = abs(b)*h/(hi - lo)*2; k = r.integers(4)
        return [("other formula", "exp(-(b*(w-c))^2)", lambda w: np.exp(-(B*(w - c))**2)), ("other formula", "sin(b*w+c)", lambda w: np.sin(B*(w - lo) + c)),
                ("other formula", "w/(1+b^2*w^2)", lambda w: w/(1 + (b*w)**2)), ("other formula", "log(1+exp(b*(w-c)))", lambda w: np.logaddexp(0, 2*B*(w - c)))][k]
    g = gp(r); return "no formula", "GP sample", lambda w: g(((np.asarray(w) - lo)/(hi - lo))[..., None])


class RandomTarget:
    def __init__(self, seed, d=100):
        r = np.random.default_rng([2026, seed]); self.seed, self.d = seed, d; self.family = FAMILIES[seed % len(FAMILIES)]; self.weights = None; fam = self.family
        self.phis, self.names, self.outers, self.in_library = [], [], [], []; P = broad(4000, d, np.random.default_rng([7, seed])); self.symmetric = True
        if fam == "control":
            self.kind = ["mlp", "neighbours", "six averages"][(seed//10) % 3]; self.structure = None; self.symmetric = self.kind == "six averages"
            if self.kind == "mlp":
                W, b, a = r.normal(0, .25, (40, d)), r.uniform(-1, 1, 40), r.normal(size=40); raw = lambda x: np.tanh(x@W.T + b)@a
            elif self.kind == "neighbours":
                g, c = gp(r), r.uniform(.5, 1); raw = lambda x: g(((x[:, 1:]*x[:, :-1]).mean(1)[:, None] + 1)/2) + c*np.abs(x[:, 1:] - x[:, :-1]).mean(1)
            else:
                C = r.normal(size=(6, 7)); g = [gp(r) for _ in range(6)]; rg = [np.abs(Ch.chebval(TT, np.r_[0, c])).max() for c in C]
                raw = lambda x: sum(gg((Ch.chebval(x, np.r_[0, c]).mean(1)[:, None]/m + 1)/2) for gg, c, m in zip(g, C, rg))
        else:
            m = {"single": 1, "additive2": 2, "additive3": 3, "joint": 2, "weighted": 2}[fam]; self.kind = fam; self.structure = "single" if m == 1 else "joint" if fam == "joint" else "additive"
            while len(self.phis) < m:
                lib = r.random() < .6; nm, f = (lambda k: (k, LIB[k]))(str(r.choice(list(LIB)))) if lib else rand_inner(r); M = np.column_stack([np.ones_like(TT)] + [p(TT) for p in self.phis]); v = f(TT)
                if np.std(v - M@np.linalg.lstsq(M, v, rcond=None)[0]) > .1*np.std(v):              # not nearly a combination of the others
                    self.phis.append(f); self.names.append(nm); self.in_library.append(lib)
            if fam == "weighted":                                                                   # the last average has position weights
                self.phis[1], self.names[1], self.in_library[1] = LIB["t"], "weighted t", True; self.weights = 1 + r.uniform(.3, .8)*np.cos(np.linspace(0, r.uniform(1, 2*np.pi), d) + r.uniform(0, 6)); self.symmetric = False
                if self.names[0] in ("t", "sin(2*t)", "tanh(3*t)"): self.phis[0], self.names[0], self.in_library[0] = LIB["t^2"], "t^2", True
            self.ranges = [(float(p(TT).min()), float(p(TT).max())) for p in self.phis]
            if fam == "joint":
                (a, b), (c, e) = self.ranges; s = lambda Z: np.column_stack([(Z[0] - a)/(b - a), (Z[1] - c)/(e - c)])
                if r.random() < .5:
                    g = gp(r, 2); G = lambda Z: g(s(Z)); txt = "2-D GP sample"
                else:
                    g1, g2 = gp(r), gp(r); k = r.uniform(.5, 1.5); G = lambda Z: g1(s(Z)[:, :1])*(1 + k*g2(s(Z)[:, 1:])); txt = "product of GP samples"
                self.outers = [("no formula", txt, None)]; raw = lambda x: G(self.coords(x))
            else:
                amp, fs = r.uniform(.4, 1, m), []
                for j, (lo, hi) in enumerate(self.ranges):
                    z = self.coords(P)[j]
                    while True:
                        cl, tx, f = rand_outer(r, lo, hi); v = f(z)
                        if v.std() > 1e-3 and not (tx == "a*w" and any(o[1] == "a*w" for o in self.outers)): break     # two linear parts would merge into one
                    self.outers.append((cl, tx, lambda w, f=f, s=amp[j]/v.std(): s*f(w)))
                raw = lambda x: sum(o[2](z) for o, z in zip(self.outers, self.coords(x)))
        v = raw(P); self._m, self._s = v.mean(), v.std(); self.raw = raw

    def coords(self, x):
        return [p(x).mean(1) if self.weights is None or j == 0 else p(x)@self.weights/self.d for j, p in enumerate(self.phis)]

    def outer(self, j, w):
        return self.outers[j][2](w)/self._s

    def __call__(self, x):
        return (self.raw(x) - self._m)/self._s

    def describe(self):
        return dict(seed=self.seed, family=self.family, kind=self.kind, inner=self.names, outer=[o[:2] for o in self.outers], inner_in_library=self.in_library)
