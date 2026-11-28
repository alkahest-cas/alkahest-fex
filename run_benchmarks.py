"""D5 benchmark driver: Alkahest's FEX backend on the published FEX benchmarks.

Every number in README.md's head-to-head table comes from the JSON this
script writes. For each (problem, d, seed) it runs

    fex.solve    (symbolic analysis -> pruned FEX search, exact fused
                  Laplacian/Jacobian, LM/BFGS fitting)
    fex.finalize (filter / group / snap coefficients -> exact symbolic
                  residual at the fitted d -> lift to symbolic d and prove
                  for every d -> emit a Lean certificate)

and measures the relative L2 error on 20 000 fresh points.

Problems (paper -> key):
  Liang & Yang, FEX, arXiv:2206.10121 (JMLR 2025)
    poisson            -Delta u = -d on [-1,1]^d, u = 1/2 |x|^2           d = 10..50
    conservation       reference-code convention: d counts t, [0,1]^d       d = 5..53
    conservation_text  the paper's printed convention: d spatial, x in [-1,1]^d
    nls                -Delta u + u^3 + V u = 0, u = exp(sum cos x_i / d)/3  d = 6..48
    eigen              -Delta u + |x|^2 u = lambda u on [-3,3]^d (lambda = d)
    eigen_quartic      V = |x|^2 + 0.1 sum x_i^4 (no closed form)          d = 10..18
  Song, Cameron & Yang, committor FEX, arXiv:2306.12268 (SISC 2025)
    committor          double well, beta^-1 = 0.2, d = 10 (strong form)
    committor_ritz     same, the paper's variational (Ritz) loss
  Hardwick, Liang & Yang, FEX-PG, arXiv:2410.00835 (JCP 2025)
    pide4              eq. (32), mu = 1, sigma^2 = 1e-4 as FEX-PG states    d = 2..100
    pide4_tdnn         eq. (32) with the source paper's mu = 0.1 (Lu et al., arXiv:2307.02766)
    pide5              eq. (33), consistent RHS (2d-1)/d, mu = 1, jump var 1e-8 (#601's choice)
    pide5_tdnn         eq. (33), consistent RHS, mu = 0.1, jump var 1e-4 (Lu et al.'s jump law)
  Multi-scale FEX, arXiv:2510.22497 (tried, see README)
    pb1                Delta u - u = f on the unit ball, u = sum cos(2 x_i)   d = 10, 100
    osc2d              -Delta u = 2 mu^2 sin(mu x1) sin(mu x2), mu = 7 pi, square with 3 holes

Usage:
    python run_benchmarks.py suite [--problems a,b] [--seeds 3] [--dims k=1,2] --json results/suite.json
    python run_benchmarks.py gpu --json results/gpu.json
    python run_benchmarks.py table results/suite.json > results/table.md
    python run_benchmarks.py env --json results/env.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import platform
import subprocess
import sys
import time
from fractions import Fraction as Q
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "scripts"))

import alkahest as ak  # noqa: E402
import bench_f4 as B  # noqa: E402  (vendored, unchanged)
from alkahest import fex  # noqa: E402

DIMS = {
    "poisson": [10, 20, 30, 40, 50],
    "conservation": [5, 11, 17, 23, 29, 35, 41, 47, 53],
    "conservation_text": [5, 29, 53],
    "nls": [6, 12, 18, 24, 30, 36, 42, 48],
    "eigen": [2, 4, 6, 8, 10, 12, 14, 16, 18],
    "eigen_quartic": [10, 12, 14, 16, 18],
    "committor": [10],
    "committor_ritz": [10],
    "pide4": [2, 4, 6, 8, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100],
    "pide4_tdnn": [10, 50, 100],
    "pide5": [25, 50, 75, 100],
    "pide5_tdnn": [25, 50, 75, 100],
    "pb1": [10, 100],
    "osc2d": [2],
}

NUMERIC_ONLY = {"committor", "committor_ritz", "eigen_quartic"}

# ---------------------------------------------------------------------------
# Problems not in the vendored harness
# ---------------------------------------------------------------------------


def make_pide(kind: str, d: int, mu: Q, var: Q):
    """FEX-PG eq. (32) (pide4) / eq. (33) (pide5) with jump mean mu and jump
    variance var; eq. (33) uses the RHS its stated solution satisfies,
    (2d-1)/d * theta^2 (see scripts/erratum_check.py)."""
    jet = fex.Jet(d + 1, time=0)
    pool = jet.pool
    x = jet.x[1:]
    lam = Q(3, 10)
    r2 = sum(v**2 for v in x)
    rat = lambda q: pool.rational(q.numerator, q.denominator)  # noqa: E731
    if kind == "pide4":
        theta = Q(3, 10)
        rhs = lam * (mu**2 + var) + theta**2
        return fex.Problem.pide(
            d + 1, time=0, diffusion=theta, jump=fex.GaussianJump(lam, mu, var),
            rhs=rat(rhs), terminal=r2 / d, T=1, jet=jet,
        )
    eps, theta = Q(1, 20), Q(1, 5)
    c0 = lam * (mu**2 + var) + Q(2 * d - 1, d) * theta**2
    rhs = rat(c0) + rat(eps / d) * r2 ** pool.rational(3, 2)
    return fex.Problem.pide(
        d + 1, time=0,
        drift=fex.RadialDrift(lambda r: rat(eps / 2) * r),
        diffusion=fex.BidiagonalDiffusion(theta),
        jump=fex.GaussianJump(lam, mu, var),
        rhs=rhs, terminal=r2 / d, T=1, jet=jet,
    )


def pide5_family(prob, mu: Q, var: Q):
    """Eq. (33) in symbolic d: one d cannot determine (2d-1)/d."""
    fs = fex.family_symbols(prob)
    pool = fs.pool
    rat = lambda q: pool.rational(q.numerator, q.denominator)  # noqa: E731
    lam, theta, eps = rat(Q(3, 10)), rat(Q(1, 5)), rat(Q(1, 20))
    r2 = fs.sum(lambda xi: xi**2)
    rhs = (lam * (rat(mu) ** 2 + rat(var)) + (2 * fs.d - 1) / fs.d * theta**2
           + eps / fs.d * r2 ** pool.rational(3, 2))
    return {"rhs": rhs, "bc": r2 / fs.d}


def _conservation_family(prob):
    """The FEX paper's family: (pi d/4) u_t - sum_i u_{x_i} = 0, u(0,x) = sin(pi/4 sum_i x_i),
    with d the number of spatial coordinates (= family_symbols' d)."""
    fs = fex.family_symbols(prob)
    pool = fs.pool
    q = pool.pi() * pool.rational(1, 4)
    return {"time_coeff": q * fs.d, "space_coeff": pool.integer(-1),
            "bc": ak.sin(q * fs.sum(lambda x: x)), "rhs": pool.integer(0)}


PAPER_FAMILY = {"conservation": _conservation_family, "conservation_text": _conservation_family}


def _ball(n, d, rng, surface=False):
    g = rng.normal(size=(n, d))
    g /= np.linalg.norm(g, axis=1, keepdims=True)
    if surface:
        return g
    return g * rng.uniform(size=(n, 1)) ** (1.0 / d)


OSC_HOLES = [((-0.5, 0.5), 0.1), ((0.5, 0.5), 0.2), ((0.5, -0.5), 0.2)]


def make_extra(kind: str, d: int, rng, n_test: int = 20000):
    unary = list(fex.PAPER_UNARY)
    if kind == "conservation_text":
        # (pi d / 4) u_t - sum_{i<=d} u_{x_i} = 0, t in [0,1], x in [-1,1]^d,
        # u(0,x) = sin(pi/4 sum x_i); exact u = sin(t + pi/4 sum x_i).
        dim = d + 1
        coef = [d * B.C] + [-1.0] * d
        prob = fex.Problem.transport(coef, bc=lambda x: ak.sin(B.C * sum(x[1:])), time=0)
        big = d >= 36
        ni, nb = (20000, 4000) if big else (5000, 1000)
        xi = fex.sample_box(ni, dim, -1.0, 1.0, rng)
        xi[:, 0] = rng.uniform(0, 1, ni)
        xb = fex.sample_initial_slice(nb, dim, -1.0, 1.0, 0, 0.0, rng)
        xt = fex.sample_box(n_test, dim, -1.0, 1.0, rng)
        xt[:, 0] = rng.uniform(0, 1, n_test)
        exact = lambda p: np.sin(p[:, 0] + B.C * p[:, 1:].sum(1))  # noqa: E731
        return prob, xi, xb, xt, exact, unary, "plain"
    if kind in ("pide4", "pide4_tdnn", "pide5", "pide5_tdnn"):
        base = kind.split("_")[0]
        if kind == "pide4":
            mu, var = Q(1), Q(1, 10000)
        elif kind == "pide4_tdnn":
            mu, var = Q(1, 10), Q(1, 10000)
        elif kind == "pide5":
            mu, var = Q(1), Q(1, 10**8)
        else:
            mu, var = Q(1, 10), Q(1, 10000)
        prob = make_pide(base, d, mu, var)
        prob._d5_family = (mu, var) if base == "pide5" else None
        dim = d + 1
        xi = fex.sample_box(5000, dim, -1.0, 1.0, rng)
        xi[:, 0] = rng.uniform(0.0, 1.0, 5000)
        xb = fex.sample_initial_slice(1000, dim, -1.0, 1.0, 0, 1.0, rng)
        xt = fex.sample_box(n_test, dim, -1.0, 1.0, rng)
        xt[:, 0] = rng.uniform(0.0, 1.0, n_test)
        exact = lambda p: (p[:, 1:] ** 2).sum(1) / d  # noqa: E731
        return prob, xi, xb, xt, exact, unary, "plain"
    if kind == "pb1":
        # Multi-scale FEX §4.1 Example 1 (from DeepMartNet): Delta u - u = f
        # on the unit ball, u = sum cos(2 x_i), f = -5 u, Dirichlet g = u.
        jet = fex.Jet(d)
        x = jet.x
        usol = sum(ak.cos(2 * v) for v in x)
        prob = fex.Problem.from_operator(jet, jet.lap - jet.u, rhs=-5 * usol, bc=usol)
        xi = _ball(5000, d, rng)
        xb = _ball(1000, d, rng, surface=True)
        xt = _ball(n_test, d, rng)
        exact = lambda p: np.cos(2 * p).sum(1)  # noqa: E731
        return prob, xi, xb, xt, exact, unary, "plain"
    if kind == "osc2d":
        # Multi-scale FEX §4.2: -Delta u = 2 mu^2 sin(mu x1) sin(mu x2), mu = 7 pi,
        # on [-1,1]^2 minus three disks (first domain), Dirichlet u = exact.
        mu = 7 * math.pi
        jet = fex.Jet(2)
        x = jet.x
        usol = ak.sin(mu * x[0]) * ak.sin(mu * x[1])
        prob = fex.Problem.poisson(2, rhs=2 * mu**2 * usol, bc=usol, jet=jet)

        def inside(p):
            ok = np.ones(len(p), bool)
            for (cx, cy), r in OSC_HOLES:
                ok &= (p[:, 0] - cx) ** 2 + (p[:, 1] - cy) ** 2 > r * r
            return ok

        def sample(n):
            out = np.empty((0, 2))
            while len(out) < n:
                p = rng.uniform(-1, 1, size=(2 * n, 2))
                out = np.vstack([out, p[inside(p)]])
            return out[:n]

        xi = sample(5000)
        outer = fex.sample_box_boundary(600, 2, -1.0, 1.0, rng)
        rims = []
        for (cx, cy), r in OSC_HOLES:
            a = rng.uniform(0, 2 * np.pi, 400)
            rims.append(np.c_[cx + r * np.cos(a), cy + r * np.sin(a)])
        xb = np.vstack([outer, *rims])
        xt = sample(n_test)
        exact = lambda p: np.sin(mu * p[:, 0]) * np.sin(mu * p[:, 1])  # noqa: E731
        return prob, xi, xb, xt, exact, unary, "plain"
    return None


def make(kind, d, rng):
    out = make_extra(kind, d, rng)
    if out is not None:
        return out
    return B.make(kind, d, rng)


# ---------------------------------------------------------------------------
# One run
# ---------------------------------------------------------------------------


def run_one(kind, d, seed, epochs=200, lean_dir=None, finalize=True):
    rng = np.random.default_rng(seed)
    prob, xi, xb, xt, exact, unary, mode = make(kind, d, rng)
    t0 = time.perf_counter()
    res = fex.solve(prob, xi, xb, unary=unary, epochs=epochs, rng=rng, stall_epochs=20)
    t_solve = time.perf_counter() - t0
    err = B.rel_l2(res, prob, xt, exact, mode)
    row = {
        "problem": kind, "d": d, "seed": seed,
        "solve_s": round(t_solve, 3),
        "seconds_to_target": None if res.seconds_to_target is None else round(res.seconds_to_target, 3),
        "loss": res.loss, "key": res.key, "rel_l2": err,
        "candidates_scored": res.candidates_scored,
        "proposal": res.proposal.name if res.proposal is not None else None,
        "attempts": [
            {k: a.get(k) for k in ("proposal", "search_loss", "original_loss", "key", "seconds")}
            for a in getattr(res, "attempts", []) or []
        ],
    }
    lam = B.eigenvalue_of(res, prob, xt, 0.1 if kind == "eigen_quartic" else 0.0)
    if lam is not None:
        row["eigenvalue"] = lam
        row["eigenvalue_reference"] = prob.reference_eigenvalue
        row["eigenvalue_rel_err"] = abs(lam - prob.reference_eigenvalue) / prob.reference_eigenvalue
    row["total_s"] = row["solve_s"]
    if not finalize or kind in NUMERIC_ONLY or err > 1e-4:
        return row
    fam = getattr(prob, "_d5_family", None)
    family = pide5_family(prob, *fam) if fam else None
    t1 = time.perf_counter()
    try:
        out = fex.finalize(res, prob, family=family)
    except Exception as exc:  # report, never hide
        row["finalize_error"] = f"{type(exc).__name__}: {exc}"[:300]
        return row
    row["finalize_s"] = round(time.perf_counter() - t1, 3)
    row["total_s"] = round(row["solve_s"] + row["finalize_s"], 3)
    v = out["verification"]
    conc, sym = v.get("concrete") or {}, v.get("symbolic_d") or {}
    row.update({
        "finalize_exact": out["exact"],
        "expr": str(out["expr"])[:300],
        "concrete_status": conc.get("status"),
        "concrete_interior": conc.get("interior_verified"),
        "concrete_boundary": str(conc.get("boundary"))[:200],
        "symbolic_d_status": sym.get("status"),
        "symbolic_d_interior": sym.get("interior_verified"),
        "symbolic_d_expr": str(sym.get("expr"))[:300],
        "symbolic_d_family": str(sym.get("family"))[:600],
        "symbolic_d_family_inferred": sym.get("family_inferred"),
        "symbolic_d_bc": str(sym.get("bc"))[:300],
        "taylor_exact_on_solution": conc.get("taylor_exact_on_solution"),
        "eigenvalue_exact": str(out.get("eigenvalue")) if out.get("eigenvalue") is not None else None,
    })
    if kind in PAPER_FAMILY:
        # The paper prints a family in d; prove *that* one explicitly as well, since a
        # single fitted d can be consistent with several families (e.g. (d-1)pi/4 = pi at d = 5).
        try:
            out2 = fex.finalize(res, prob, family=PAPER_FAMILY[kind](prob))
            s2 = out2["verification"].get("symbolic_d") or {}
            row["paper_family_status"] = s2.get("status")
            row["paper_family_interior"] = s2.get("interior_verified")
            row["paper_family"] = str(s2.get("family"))[:400]
        except Exception as exc:
            row["paper_family_error"] = f"{type(exc).__name__}: {exc}"[:300]
    cert = out.get("certificate") or {}
    row["certificate"] = cert.get("status")
    row["certificate_path"] = cert.get("path")
    row["certificate_reason"] = str(cert.get("reason"))[:200]
    if cert.get("lean") and lean_dir:
        h = hashlib.sha1(cert["lean"].encode()).hexdigest()[:10]
        fn = Path(lean_dir) / f"{kind}_{d}_{seed}_{h}.lean"
        fn.write_text(cert["lean"])
        row["certificate_file"] = str(fn)
    return row


# ---------------------------------------------------------------------------
# Environment record
# ---------------------------------------------------------------------------


def env_record() -> dict:
    def sh(cmd):
        try:
            return subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30).stdout.strip()
        except Exception as exc:  # pragma: no cover
            return f"<{exc}>"

    commit = os.environ.get("ALKAHEST_COMMIT") or sh(
        f"git -C {os.environ.get('ALKAHEST_SRC', '.')} rev-parse HEAD")
    return {
        "alkahest_commit": commit,
        "alkahest_version": ak.__version__,
        "alkahest_file": ak.__file__,
        "wheel_features": os.environ.get("ALKAHEST_FEATURES", "parallel egraph cranelift groebner system-gmp"),
        "python": sys.version.split()[0],
        "numpy": np.__version__,
        "hostname": platform.node(),
        "cpu": sh("lscpu | grep 'Model name' | sed 's/.*: *//'"),
        "nproc": os.cpu_count(),
        "mem": sh("free -g | awk '/Mem:/{print $2\" GB\"}'"),
        "gpus": sh("nvidia-smi --query-gpu=index,name,driver_version,memory.total --format=csv,noheader"),
        "rayon_threads": os.environ.get("RAYON_NUM_THREADS"),
        "loadavg_at_start": os.getloadavg(),
        "started": time.strftime("%Y-%m-%d %H:%M:%S %Z"),
        "note": "shared multi-user machine; wall times include other users' load",
    }


# ---------------------------------------------------------------------------
# Modes
# ---------------------------------------------------------------------------


def suite(args):
    problems = args.problems.split(",") if args.problems else list(DIMS)
    dims = dict(DIMS)
    for spec in args.dims or []:
        k, v = spec.split("=")
        dims[k] = [int(t) for t in v.split(",")]
    if args.lean_dir:
        Path(args.lean_dir).mkdir(parents=True, exist_ok=True)
    rec = {"env": env_record(), "rows": []}
    out = Path(args.json) if args.json else None
    for kind in problems:
        for d in dims[kind]:
            for seed in range(args.seeds):
                row = run_one(kind, d, seed, args.epochs, args.lean_dir)
                rec["rows"].append(row)
                print(json.dumps(row), flush=True)
                if out:  # checkpoint after every row
                    rec["env"]["loadavg_now"] = os.getloadavg()
                    out.write_text(json.dumps(rec, indent=1))
    rec["env"]["finished"] = time.strftime("%Y-%m-%d %H:%M:%S %Z")
    if out:
        out.write_text(json.dumps(rec, indent=1))


def gpu(args):
    ns = argparse.Namespace(batch=args.batch, threads=int(os.environ.get("RAYON_NUM_THREADS", 8)))
    rows = B.gpu(ns)
    rec = {"env": env_record(), "rows": rows}
    if args.json:
        Path(args.json).write_text(json.dumps(rec, indent=1))


def _median(xs):
    xs = sorted(x for x in xs if x is not None)
    return None if not xs else xs[len(xs) // 2]


def table(args):
    rows = []
    for p in args.inputs:
        rows += json.loads(Path(p).read_text())["rows"]
    groups: dict = {}
    for r in rows:
        groups.setdefault((r["problem"], r["d"]), []).append(r)
    print("| problem | d | solved (rel. L² ≤ 1e-6) | solve s (median) | finalize s (median) "
          "| rel. L² (median) | exact at fitted d | proved for all d | Lean cert emitted |")
    print("|---|---|---|---|---|---|---|---|---|")
    for (kind, d), rs in groups.items():
        n = len(rs)
        ok = sum(r["rel_l2"] <= 1e-6 for r in rs)
        conc = sum(bool(r.get("concrete_interior")) for r in rs)
        sym = sum(bool(r.get("symbolic_d_interior")) for r in rs)
        cert = sum(r.get("certificate") == "emitted" for r in rs)
        fm = _median([r.get("finalize_s") for r in rs])
        extra = ""
        if "eigenvalue_rel_err" in rs[0]:
            extra = f" (λ rel. err {_median([r['eigenvalue_rel_err'] for r in rs]):.1e})"
        print(f"| {kind} | {d} | {ok}/{n} | {_median([r['solve_s'] for r in rs]):.2f} "
              f"| {'—' if fm is None else f'{fm:.2f}'} | {_median([r['rel_l2'] for r in rs]):.1e}{extra} "
              f"| {conc}/{n} | {sym}/{n} | {cert}/{n} |")


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="mode", required=True)
    s = sub.add_parser("suite")
    s.add_argument("--problems")
    s.add_argument("--dims", action="append")
    s.add_argument("--seeds", type=int, default=3)
    s.add_argument("--epochs", type=int, default=200)
    s.add_argument("--json")
    s.add_argument("--lean-dir")
    g = sub.add_parser("gpu")
    g.add_argument("--batch", type=int, default=1024)
    g.add_argument("--json")
    t = sub.add_parser("table")
    t.add_argument("inputs", nargs="+")
    e = sub.add_parser("env")
    e.add_argument("--json")
    args = ap.parse_args(argv)
    if args.mode == "suite":
        suite(args)
    elif args.mode == "gpu":
        gpu(args)
    elif args.mode == "table":
        table(args)
    else:
        r = env_record()
        print(json.dumps(r, indent=1))
        if args.json:
            Path(args.json).write_text(json.dumps(r, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
