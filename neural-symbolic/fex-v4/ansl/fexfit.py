"""v4: Alkahest's FEX as the formula search for one-variable parts of a graph (outer curves and learned inner functions).

alkahest.fex scores candidates against a PDE residual. Regression needs `u(w_k) - y_k` instead, so RegressionEvaluator gives
fex.search an object with the same interface: values and exact parameter Jacobians come from FEX's own compiled evaluator
(`jets`, `value_jacobian`), the fit is Levenberg-Marquardt on the data residual. fex.search's controller, fine-tuning and
leaf pruning run unchanged. The structure the ANSL ledger established is what makes this cheap: FEX searches a tree over
one variable w, not over the 100 inputs."""
import re
import numpy as np
from scipy.optimize import least_squares
import alkahest as ak
from alkahest import fex

UNARY = ["0", "1", "id", "sq", "cube", "exp", "sin", "cos", "log", "abs"]
SHAPES = [("U(B(L,L))", ["+", "*", "/"]), ("U(U(L))", ["+"])]
NAMES = ("a", "b", "c", "e", "g", "h", "k", "m", "p", "q")       # free parameters of a formula (model.PN)


class RegressionEvaluator:
    """Duck-types fex.Evaluator for fex.search: loss = mean (u(w_k) - y_k)^2 with both sides centred (the graph has its own intercept,
    so an additive constant in a candidate is redundant and gets pruned in to_text)."""
    def __init__(self, template, w, y):
        self.template, self.points, self.boundary, self.y = template, np.asarray(w, float).reshape(-1, 1), None, np.asarray(y, float) - np.mean(y)
        self.problem = fex.Problem.poisson(1, rhs=0.0)               # unused except for its 'least_squares' loss and symbols
        self.core = fex.Evaluator(template, self.problem, self.points); self.s = 1/np.sqrt(len(self.y))

    def res(self, e, th):
        u = self.core.jets(e, th, self.points)[0]; r = (u - np.mean(u) - self.y)*self.s
        return np.where(np.isfinite(r), r, 1e6)

    def jac(self, e, th):
        J = self.core.value_jacobian(e, th, self.points); J = (J - J.mean(0))*self.s; return np.where(np.isfinite(J), J, 0.)

    def loss(self, e, th):
        u = self.core.jets(e, th, self.points)[0]
        return float(np.mean((u - np.mean(u) - self.y)**2)) if np.isfinite(u).all() else float("inf")

    def fit(self, es, th0, method="lm", max_iter=50, **kw):
        out = []
        for e, t in zip(np.atleast_2d(es), np.atleast_2d(th0)):
            e = [int(v) for v in e]; best = t
            try:
                if np.isfinite(self.res(e, t)).all():
                    o = least_squares(lambda q: self.res(e, q), t, lambda q: self.jac(e, q), method="trf", max_nfev=max(5, max_iter)); best = o.x
            except (ValueError, np.linalg.LinAlgError, FloatingPointError):
                pass
            out.append(fex.FitResult(e=e, theta=np.asarray(best), loss=self.loss(e, best), iterations=max_iter))
        return out


def search(w, y, rng, noise_var=None, epochs=100, n_max=800):
    """FEX on (w, y) with each template. Returns (candidates, skeletons_scored): candidates are (text, warm values, bic on the
    subsample), best first. Every pooled candidate is pruned (parameters fixed at 0 while BIC improves) before ranking."""
    w, y = np.asarray(w, float), np.asarray(y, float); idx = rng.permutation(len(w))[:n_max]; w, y = w[idx], y[idx]
    found, scored = [], 0
    for shape, binary in SHAPES:
        tpl = fex.Template(shape, unary=UNARY, binary=binary, dim=1); reg = RegressionEvaluator(tpl, w, y); orig = fex.Evaluator
        fex.Evaluator = lambda *a, **k: reg
        try:
            r = fex.search(tpl, reg.problem, reg.points, epochs=epochs, batch=10, score_restarts=2, score_iters=20, finetune_iters=100, finetune_restarts=3, pool_size=8, stall_epochs=25, tie_loss=1.05*noise_var if noise_var else 1e-20, rng=rng)
        finally:
            fex.Evaluator = orig
        scored += r.unique_skeletons
        for c in r.pool:
            red, th, L = prune(tpl, reg, c)
            t = to_text(tpl, c.e, red, th)
            if t and np.isfinite(L):
                found.append((t[0], t[1], len(y)*np.log(max(L, 1e-300)) + len(t[1])*np.log(len(y))))
    seen, out = set(), []
    for t, v, b in sorted(found, key=lambda q: q[2]):
        if t not in seen:
            seen.add(t); out.append((t, v, b))
    return out, scored


def prune(tpl, reg, c):
    """Fix free parameters at 0, refitting the rest, while that lowers BIC; FEX's own redundancy analysis goes first."""
    red = list(tpl.redundant_params(c.e)); th = np.array(c.theta, float); n = len(reg.y)
    for i, v in enumerate(red):
        if v is not None:
            th[i] = v
    def refit(red, th):
        fr = [i for i, v in enumerate(red) if v is None]
        if not fr:
            return th, reg.loss(c.e, th)
        def rr(q):
            t = th.copy(); t[fr] = q; return reg.res(c.e, t)
        def jj(q):
            t = th.copy(); t[fr] = q; return reg.jac(c.e, t)[:, fr]
        try:
            o = least_squares(rr, th[fr], jj, method="trf", max_nfev=40); t = th.copy(); t[fr] = o.x; return t, reg.loss(c.e, t)
        except (ValueError, np.linalg.LinAlgError, FloatingPointError):
            return th, reg.loss(c.e, th)
    th, L = refit(red, th); bic = lambda L, red: n*np.log(max(L, 1e-300)) + sum(v is None for v in red)*np.log(n)
    improved = True
    while improved and np.isfinite(L):
        improved = False
        for i in sorted([i for i, v in enumerate(red) if v is None], key=lambda i: abs(th[i])):
            r2 = list(red); r2[i] = 0.; t2 = th.copy(); t2[i] = 0.; t2, L2 = refit(r2, t2)
            if np.isfinite(L2) and bic(L2, r2) < bic(L, red):
                red, th, L, improved = r2, t2, L2, True; break
    return red, th, L


def to_text(tpl, e, red, th, var="w"):
    """A pruned candidate as formula text with named free parameters and their fitted values (the warm start)."""
    if sum(v is None for v in red) > len(NAMES):
        return None
    p = ak.ExprPool(); x = p.symbol(var); names = iter(NAMES); sy, warm = [], []
    for i, v in enumerate(red):
        if v is None:
            n = next(names); sy.append(p.symbol(n)); warm.append(float(th[i]))
        else:
            sy.append(p.integer(int(v)) if float(v).is_integer() else p.float(float(v)))
    try:
        ex = ak.simplify(tpl.instantiate_symbolic(e, sy, [x])); ex = getattr(ex, "value", ex); txt = str(ex)
    except Exception:
        return None
    txt = re.sub(r"\s+", "", txt)
    return (txt, warm) if len(txt) <= 160 else None
