"""v3: hidden functions from a wider space than pooled averages of single inputs. Test split: seeds 0-999; development: 10000+.

Families: the old pooled-average ones (single, additive2, joint), plus neighbour-pair averages mean_i psi(x_i, x_{i+1})
(library psi, or a random polynomial psi that only a learned pair function can match), extremes max_i x_i / min_i x_i,
a ratio of two averages, and an unstructured control. Every target has standard deviation 1 on broad_corr inputs."""
import numpy as np
from .core import broad_corr
from .model import PAIR, EXTREME
from .randgen import LIB, rand_inner, rand_outer, gp

FAMILIES = ["single", "additive2", "joint", "pair_lib", "pair_lib+single", "pair_random", "extreme+single", "extreme", "ratio", "control"]


def pair_mean(psi):
    return lambda X: psi(X[:, :-1], X[:, 1:]).mean(1)


def rand_psi(r):
    """Random polynomial pair function with a real cross term (not a function of single inputs)."""
    C = r.normal(size=(3, 3)); C[0, 0] = 0; C[1, 1] += np.sign(C[1, 1])*1.5 if C[1, 1] else 1.5
    return lambda a, b: sum(C[i, j]*a**i*b**j for i in range(3) for j in range(3))


class WideTarget:
    def __init__(self, seed, d=100):
        r = np.random.default_rng([2027, seed]); self.seed, self.d = seed, d; fam = FAMILIES[seed % len(FAMILIES)]; self.family = fam
        P = broad_corr(4000, d, np.random.default_rng([8, seed])); self.names = []; zs = []; taken = []
        def single():
            while True:
                lib = r.random() < .6; nm, f = (lambda k: (k, LIB[k]))(str(r.choice(list(LIB)))) if lib else rand_inner(r)
                if all(nm != q for q in self.names + taken): taken.append(nm); return nm, (lambda X, f=f: f(X).mean(1))   # (fixed after the test run: seed 11 drew tanh(3*t) twice)
        if fam == "control":
            W, b, a = r.normal(0, .25, (40, d)), r.uniform(-1, 1, 40), r.normal(size=40); raw = lambda X: np.tanh(X@W.T + b)@a
            self.structure, self.coords_fn = None, []
        else:
            cs = []
            if fam in ("single", "additive2", "joint"):
                cs = [single() for _ in range({"single": 1, "additive2": 2, "joint": 2}[fam])]
            elif fam.startswith("pair_lib"):
                k = str(r.choice(list(PAIR))); cs = [("neighbour mean " + k, pair_mean(PAIR[k]))] + ([single()] if fam.endswith("single") else [])
            elif fam == "pair_random":
                cs = [("neighbour mean random psi", pair_mean(rand_psi(r)))]
            elif fam.startswith("extreme"):
                k = str(r.choice(list(EXTREME))); cs = [(k, EXTREME[k])] + ([single()] if fam.endswith("single") else [])
            elif fam == "ratio":
                (n1, f1), (n2, f2) = single(), ("exp(t)", lambda X: np.exp(X).mean(1)); cs = [(n1, f1), (n2, f2)]
            self.names = [c[0] for c in cs]; self.coords_fn = [c[1] for c in cs]
            Z = [f(P) for f in self.coords_fn]; self.ranges = [(float(z.min()), float(z.max())) for z in Z]
            if fam in ("joint", "ratio"):
                self.structure = "joint"
                if fam == "ratio":
                    s = r.uniform(1, 3); G = lambda Z: np.tanh(s*(Z[0] - Z[0].mean())/(Z[1] + 1e-9)/np.std((Z[0] - Z[0].mean())/Z[1]))
                    m0 = Z[0].mean(); G = lambda Z, s=s, m0=m0, sd=np.std((Z[0] - m0)/Z[1]): np.tanh(s*(Z[0] - m0)/Z[1]/sd)
                else:
                    (a1, b1), (c1, e1) = self.ranges; g = gp(r, 2); G = lambda Z: g(np.column_stack([(Z[0] - a1)/(b1 - a1), (Z[1] - c1)/(e1 - c1)]))
                raw = lambda X: G([f(X) for f in self.coords_fn])
            else:
                self.structure = "single" if len(cs) == 1 else "additive"; outs = []
                for j, (lo, hi) in enumerate(self.ranges):
                    while True:
                        cl, tx, f = rand_outer(r, lo, hi); v = f(Z[j])
                        if v.std() > 1e-3: break
                    outs.append(lambda w, f=f, s=r.uniform(.4, 1)/v.std(): s*f(w))
                self.outer_fns = outs; raw = lambda X: sum(o(f(X)) for o, f in zip(outs, self.coords_fn))
        v = raw(P); self._m, self._s = v.mean(), v.std(); self.raw = raw

    def coords(self, X):
        return [f(X) for f in self.coords_fn]

    def __call__(self, X):
        return (self.raw(X) - self._m)/self._s

    def describe(self):
        return dict(seed=self.seed, family=self.family, coords=self.names, structure=self.structure)
