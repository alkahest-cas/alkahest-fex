"""Finish a run: distil splines into small tanh networks, certify formulas, and measure held-out error."""
from fractions import Fraction
import numpy as np
from scipy.optimize import least_squares
import alkahest as ak
from .model import Formula


def fit_net(Z, y, K, seed=0, restarts=2):
    """One hidden tanh layer, y ~ a.tanh(Wz+b)+c, Levenberg-Marquardt."""
    n, r = Z.shape; best = None
    def un(p): return p[:K*r].reshape(K, r), p[K*r:K*r+K], p[K*r+K:-1], p[-1]
    def f(p, Z): W, b, a, c = un(p); return np.tanh(Z@W.T + b)@a + c
    def jac(p):
        W, b, a, c = un(p); T = np.tanh(Z@W.T + b); S = (1-T**2)*a; return np.column_stack([(S[:, :, None]*Z[:, None]).reshape(n, -1), S, T, np.ones(n)])
    for s in range(restarts):
        q = np.random.default_rng(seed + s); W = q.normal(size=(K, r)); W *= (q.uniform(2, 12, K)/np.linalg.norm(W, axis=1))[:, None]; b = -np.sum(W*Z[q.integers(n, size=K)], 1)
        H = np.column_stack([np.tanh(Z@W.T + b), np.ones(n)]); co = np.linalg.solve(H.T@H + 1e-6*np.eye(K+1), H.T@y)
        o = least_squares(lambda p: f(p, Z) - y, np.r_[W.ravel(), b, co], jac, method="lm" if n > K*(r+2)+1 else "trf", max_nfev=300)
        if best is None or o.cost < best[0]:
            best = (o.cost, o.x)
    p = best[1]; return (lambda Z: f(p, Z)), un(p), len(p)


def certify(net, text, const, lo, hi, tol=.02, max_boxes=20000):
    """Rigorous bound on sup |net(w) - formula(w) - const| for w in [lo,hi] by branch and bound in ball arithmetic."""
    W, b, a, c = net; F = Formula(text); p, x = F.pool, F.S["w"]; e = p.float(float(c) - float(const))
    for wi, bi, ai in zip(W[:, 0], b, a):
        e = e + p.float(float(ai))*ak.tanh(p.float(float(wi))*x + p.float(float(bi)))
    e = e - F.expr; de = ak.diff(e, x).value; up = lambda B: abs(B.mid_exact()) + B.rad_exact()
    todo, L, U, n = [(Fraction(float(lo)), Fraction(float(hi)))], Fraction(0), Fraction(0), 0
    while todo:
        l, r = todo.pop(); n += 1; m = Fraction(float((l+r)/2)); h = max(r-m, m-l); hf = float(h)*(1+1e-12) + 1e-300
        B = ak.interval_eval(e, {x: ak.ArbBall(float(m), 0.)}); L = max(L, abs(B.mid_exact()) - B.rad_exact())
        bd = up(B) + Fraction(hf)*up(ak.interval_eval(de, {x: ak.ArbBall(float(m), hf)}))
        if bd <= L*Fraction(1 + tol) or bd < Fraction(1, 10**9):
            U = max(U, bd)
        elif n > max_boxes:
            return None
        else:
            todo += [(l, m), (m, r)]
    return dict(upper=float(U)*(1+1e-12), lower=float(L), boxes=n)


def finish(engine, seed=0):
    """Final model: neural parts as tanh networks (with parameter counts), plus certificates for every formula."""
    f = engine.final.fit; V = f.comp_values(f.Z); nets, npar, certs = {}, 1, []
    S = lambda Z, on: (Z[:, list(on)] - f.lo[list(on)])/(f.hi[list(on)] - f.lo[list(on)])*2 - 1
    res = f.y - f.predict(Z=f.Z)
    for i, c in enumerate(f.comps):
        if c.kind == "flex":
            K = 24 if len(c.on) == 1 else 60; nets[i], _, k = fit_net(S(f.Z, c.on), V[i] + res, K, seed); npar += k
        else:
            npar += len(Formula(c.text).params)
            lo, hi = float(f.lo[c.on[0]]), float(f.hi[c.on[0]]); p = f.params_of(i); txt = Formula(c.text).bind(p) if len(p) else c.text
            # an independent network trained on the same partial data, compared with the formula
            h = lambda z: 2*(z - lo)/(hi - lo) - 1; z = f.Z[:, c.on[0]]; _, (W, b, a, c0), _ = fit_net(h(z)[:, None], V[i] + res, 10, seed, 1)
            W2, b2 = W*2/(hi - lo), b - W[:, 0]*(1 + 2*lo/(hi - lo)); q = certify((W2, b2, a, c0), txt, 0., lo, hi)
            certs.append(dict(coordinate=f.coords[c.on[0]].name, formula=txt, over=[lo, hi], certified_sup_error=q and q["upper"], boxes=q and q["boxes"]))
    for q in f.coords:
        npar += (len(q.cheb) - 1 if q.cheb is not None else len(q.params)) + (len(q.weights) if q.weights is not None else 0)
    def pred(X):
        Z = np.clip(np.column_stack([c(X) for c in f.coords]), f.lo, f.hi); V = f.comp_values(Z)
        return f.coef[0] + sum(nets[i](S(Z, c.on)) if i in nets else V[i] for i, c in enumerate(f.comps))
    return pred, npar, certs


def fit_mlp(X, y, seed=0, steps=4000, width=128):
    """Fully neural fallback and baseline."""
    import torch, torch.nn as nn
    torch.manual_seed(seed); dev = f"cuda:{seed % torch.cuda.device_count()}" if torch.cuda.is_available() else "cpu"; A = nn.SiLU
    net = nn.Sequential(nn.Linear(X.shape[1], width), A(), nn.Linear(width, width), A(), nn.Linear(width, 1)).to(dev); m, s = y.mean(), y.std()
    nv = len(y)//8; x, t = torch.tensor(X, dtype=torch.float32, device=dev), torch.tensor((y-m)/s, dtype=torch.float32, device=dev); opt = torch.optim.AdamW(net.parameters(), 2e-3, weight_decay=1e-3); sch = torch.optim.lr_scheduler.OneCycleLR(opt, 2e-3, steps); best, bs = 1e9, None
    for i in range(steps):
        j = torch.randint(nv, len(t), (256,), device=dev); l = ((net(x[j])[:, 0] - t[j])**2).mean(); opt.zero_grad(); l.backward(); opt.step(); sch.step()
        if i % 100 == 99:
            with torch.no_grad(): v = ((net(x[:nv])[:, 0] - t[:nv])**2).mean().item()
            if v < best: best, bs = v, {k: q.clone() for k, q in net.state_dict().items()}
    net.load_state_dict(bs)
    def pred(Q):
        with torch.no_grad(): return np.concatenate([net(torch.tensor(q, dtype=torch.float32, device=dev))[:, 0].cpu().numpy() for q in np.array_split(Q, 4)])*s + m
    return pred, sum(p.numel() for p in net.parameters()), float(np.sqrt(best))


def fit_deepsets(X, y, seed=0, steps=6000):
    """The strong symmetric baseline."""
    import torch, torch.nn as nn
    torch.manual_seed(seed); dev = f"cuda:{seed % torch.cuda.device_count()}" if torch.cuda.is_available() else "cpu"; A = nn.SiLU
    h = nn.Sequential(nn.Linear(1, 64), A(), nn.Linear(64, 64), A(), nn.Linear(64, 16)).to(dev); o = nn.Sequential(nn.Linear(16, 128), A(), nn.Linear(128, 128), A(), nn.Linear(128, 1)).to(dev); net = lambda x: o(h(x[..., None]).mean(1))[:, 0]
    P = [*h.parameters(), *o.parameters()]; m, s = y.mean(), y.std(); nv = len(y)//10; x, t = torch.tensor(X, dtype=torch.float32, device=dev), torch.tensor((y-m)/s, dtype=torch.float32, device=dev); opt = torch.optim.AdamW(P, 2e-3, weight_decay=1e-5); sch = torch.optim.lr_scheduler.OneCycleLR(opt, 2e-3, steps); best, bs = 1e9, None
    for i in range(steps):
        j = torch.randint(nv, len(t), (256,), device=dev); l = ((net(x[j]) - t[j])**2).mean(); opt.zero_grad(); l.backward(); opt.step(); sch.step()
        if i % 200 == 199:
            with torch.no_grad(): v = ((net(x[:nv]) - t[:nv])**2).mean().item()
            if v < best: best, bs = v, [p.detach().clone() for p in P]
    with torch.no_grad():
        for p, q in zip(P, bs): p.copy_(q)
    def pred(Q):
        with torch.no_grad(): return np.concatenate([net(torch.tensor(q, dtype=torch.float32, device=dev)).cpu().numpy() for q in np.array_split(Q, 16)])*s + m
    return pred, sum(p.numel() for p in P)
