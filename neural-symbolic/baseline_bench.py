"""Tuned DeepSets on the same random targets, many targets trained at once on a GPU.
python baseline_bench.py OUT.jsonl --seeds 10000:10060 --n 2500 8000 --sigma 1e-3 1e-2 --gpu 0 [--configs 0 3 5]
Each configuration is recorded with its validation error, so the best one can be picked per target (the fair, strong baseline)."""
import argparse, itertools, json, os, time
import numpy as np
import torch, torch.nn.functional as Fn
from ansl.core import broad, iid
from ansl.randgen import RandomTarget

CONFIGS = [dict(w=w, k=k, act=a, lr=lr, steps=st) for w, k, a, lr, st in
           [(64, 16, "silu", 2e-3, 6000), (64, 16, "silu", 2e-3, 20000), (128, 32, "silu", 1e-3, 20000), (128, 8, "silu", 3e-3, 20000), (128, 32, "tanh", 2e-3, 20000), (64, 8, "tanh", 4e-3, 20000), (128, 64, "gelu", 2e-3, 20000), (128, 4, "silu", 2e-3, 20000), (128, 64, "gelu", 2e-3, 60000)]]
ACT = {"silu": Fn.silu, "tanh": torch.tanh, "gelu": Fn.gelu}


def layers(M, dims, g, dev):
    P = []
    for a, b in zip(dims[:-1], dims[1:]):
        P += [(torch.randn(M, b, a, generator=g, device=dev)/a**.5).requires_grad_(), torch.zeros(M, b, 1, device=dev, requires_grad=True)]
    return P


def fwd(P, x, act):
    for i in range(0, len(P), 2):
        x = torch.baddbmm(P[i+1], P[i], x)
        if i + 2 < len(P): x = act(x)
    return x


def net(H, O, x, act):                      # x: (M, batch, d) -> (M, batch)
    M, B, d = x.shape; h = fwd(H, x.reshape(M, 1, B*d), act); return fwd(O, h.reshape(M, -1, B, d).mean(-1), act)[:, 0]


def train(X, Y, c, seed, dev, wd=1e-5, bs=256):
    M, n, _ = X.shape; nv = n//10; g = torch.Generator(dev).manual_seed(seed); act = ACT[c["act"]]; H, O = layers(M, [1, c["w"], c["w"], c["k"]], g, dev), layers(M, [c["k"], 128, 128, 1], g, dev); P = H + O
    opt = torch.optim.AdamW(P, c["lr"], weight_decay=wd, fused=True); sch = torch.optim.lr_scheduler.OneCycleLR(opt, c["lr"], c["steps"]); best = torch.full((M,), 1e9, device=dev); keep = [p.detach().clone() for p in P]
    for i in range(c["steps"]):
        j = torch.randint(nv, n, (bs,), generator=g, device=dev); l = ((net(H, O, X[:, j], act) - Y[:, j])**2).mean(1).sum(); opt.zero_grad(); l.backward(); opt.step(); sch.step()
        if i % 250 == 249:
            with torch.no_grad():
                v = ((net(H, O, X[:, :nv], act) - Y[:, :nv])**2).mean(1); b = v < best; best = torch.where(b, v, best)
                for k, p in zip(keep, P): k[b] = p[b]
    return keep[:len(H)], keep[len(H):], best.sqrt(), act


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("out"); a.add_argument("--seeds", default="10000:10060"); a.add_argument("--n", type=int, nargs="+", default=[2500, 8000]); a.add_argument("--sigma", type=float, nargs="+", default=[1e-3, 1e-2]); a.add_argument("--gpu", type=int, default=0); a.add_argument("--configs", type=int, nargs="+", default=list(range(len(CONFIGS)))); a.add_argument("--chunk", type=int, default=20); a.add_argument("--d", type=int, default=100); q = a.parse_args()
    dev = f"cuda:{q.gpu}"; lo, hi = map(int, q.seeds.split(":")); tt = np.random.default_rng(77); TB, TI = broad(3000, q.d, tt), iid(3000, q.d, tt); torch.backends.cuda.matmul.allow_tf32 = True; f32 = lambda v: torch.tensor(np.asarray(v), dtype=torch.float32, device=dev)
    S = [s for s in range(lo, hi) if RandomTarget(s, q.d).structure is not None]
    for n, sg, k in itertools.product(q.n, q.sigma, range(0, len(S), q.chunk)):
        ss = S[k:k+q.chunk]; Ts = [RandomTarget(s, q.d) for s in ss]; X, Y = [], []
        for s, T in zip(ss, Ts): r = np.random.default_rng(5000 + s); x = broad(n, q.d, r); X.append(x); Y.append(T(x) + sg*r.standard_normal(n))     # same rows as bench.py when n = 2500
        Y = np.array(Y); m, sd = Y.mean(1, keepdims=True), Y.std(1, keepdims=True); Xt, Yt = f32(np.array(X)), f32((Y - m)/sd)
        for ci in q.configs:
            t0 = time.time(); c = CONFIGS[ci]; H, O, v, act = train(Xt, Yt, c, 0, dev); E = {}
            with torch.no_grad():
                for nm, Q in (("broad", TB), ("iid", TI)): E[nm] = np.concatenate([net(H, O, f32(b)[None].expand(len(ss), -1, -1), act).cpu().numpy() for b in np.array_split(Q, 12)], 1)*sd + m
            with open(q.out, "a") as g:
                for i, (s, T) in enumerate(zip(ss, Ts)):
                    er = {nm: float(np.sqrt(np.mean((E[nm][i] - T(Q))**2))/T(Q).std()) for nm, Q in (("broad", TB), ("iid", TI))}
                    g.write(json.dumps(dict(seed=s, family=T.family, n=n, sigma=sg, config=ci, val=float(v[i]), error=er, parameters=sum(p[0].numel() for p in H + O), d=q.d)) + "\n")
            print(n, sg, k, ci, round(time.time() - t0, 1), "median broad", np.median([0]), flush=True)
