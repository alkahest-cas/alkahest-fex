"""Hidden functions. Planners never see this file; they only see a Source."""
import numpy as np
from scipy.integrate import solve_ivp

_s = solve_ivp(lambda t, y: [y[1], -0.2*y[1] + y[0] - y[0]**3 + 0.3*np.cos(1.2*t)], (0, 10), [0.1, 0.0],
               rtol=1e-11, atol=1e-12, dense_output=True)


def g(u):
    """Forced Duffing trajectory on t = 10u: smooth, no elementary closed form."""
    u = np.asarray(u, float)
    return _s.sol(10*u.ravel())[0].reshape(u.shape)


_r = np.random.default_rng(12345)
_W1, _B1, _W2 = _r.normal(0, .25, (40, 100)), _r.uniform(-1, 1, 40), _r.normal(0, .25, 40)
m = lambda h: h.mean(1)

# name -> (function, inner functions, outer structure, which parts are elementary)
TARGETS = {
    "mixed": (lambda x: g(m(x**2)) + .3*np.sin(m(x)), {"t^2", "t"}, "additive"),
    "symbolic": (lambda x: m(np.sin(2*x) + x**2), {"learned"}, "single"),
    "interacting": (lambda x: g(m(x**2))*(1 + .5*m(x)), {"t^2", "t"}, "joint"),
    "three_coords": (lambda x: g(m(x**2)) + .3*np.sin(m(x)) + np.tanh(2*m(x**3)), {"t", "t^2", "t^3"}, "additive"),
    "weighted": (lambda x: g(m(x**2)) + .3*np.sin(m(x*np.linspace(.5, 1.5, x.shape[1]))), {"t^2", "weighted"}, "additive"),
    "exotic": (lambda x: np.tanh(4*m(x*np.exp(-3*x**2))) + .2*m(x*np.exp(-3*x**2)), {"learned"}, "single"),
    "unstructured": (lambda x: np.tanh(x@_W1.T + _B1)@_W2, None, None),
}


class Known:
    """The hidden truth in the form bench.score expects. Used for scoring only, after a run."""
    def __init__(self, name, d):
        fn, inner, outer = TARGETS[name]; T, S = (lambda t: t), (lambda t: t**2); self.fn, self.d, self.structure, self.weights = fn, d, outer, None; self.symmetric = name not in ("weighted", "unstructured"); sin = ("library", "a*sin(b*w)", lambda w: .3*np.sin(w)); G = ("no formula", "Duffing trajectory", g); e = lambda t: t*np.exp(-3*t**2)
        self.phis, self.outers = {"mixed": ([S, T], [G, sin]), "symbolic": ([lambda t: np.sin(2*t) + t**2], [("library", "a*w", lambda w: w)]), "interacting": ([S, T], [("no formula", "joint", None)]), "three_coords": ([S, T, lambda t: t**3], [G, sin, ("library", "a*tanh(b*w)", lambda w: np.tanh(2*w))]),
                                  "weighted": ([S, T], [G, sin]), "exotic": ([e], [("other formula", "tanh(4w) + 0.2w", lambda w: np.tanh(4*w) + .2*w)]), "unstructured": ([], [])}[name]
        if name == "weighted": self.weights = np.linspace(.5, 1.5, d)

    def __call__(self, x):
        return self.fn(x)

    def outer(self, j, w):
        return self.outers[j][2](w)
