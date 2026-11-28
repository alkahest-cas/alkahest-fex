"""Build d5_demo.ipynb (unexecuted). Execute with:

    PYTHONPATH=<alkahest site> LEANPROJ=<lake project> RAYON_NUM_THREADS=8 \
      jupyter nbconvert --to notebook --execute --inplace d5_demo.ipynb \
      --ExecutePreprocessor.timeout=1200
"""

from pathlib import Path

import nbformat as nbf

HERE = Path(__file__).resolve().parent.parent
nb = nbf.v4.new_notebook()
cells = []
md = lambda s: cells.append(nbf.v4.new_markdown_cell(s.strip()))  # noqa: E731
code = lambda s: cells.append(nbf.v4.new_code_cell(s.strip()))  # noqa: E731

md(r"""
# D5: end-to-end verified FEX in symbolic *d*

This notebook runs **one benchmark end to end**: the cubic nonlinear Schrödinger equation of Liang & Yang
(FEX, arXiv:2206.10121, eq. for $-\Delta u + u^3 + Vu = 0$ on $[-1,1]^d$) at $d = 12$. The steps are:

1. **analyze**: symbolic analysis of the operator proposes the substitution $u = e^{v}$ and a pruned operator vocabulary;
2. **search**: FEX search, using the exact fused Laplacian and parameter Jacobian;
3. **finalize**: filter, group and snap the coefficients, then prove the PDE exactly at $d=12$;
4. **lift**: rewrite the solution and the PDE family with a symbolic $d$, and prove it **for every $d$**;
5. **Lean**: emit a Lean 4 certificate for $d = 12$, check it with the Lean kernel and audit its axioms.

At the end the notebook loads the full benchmark table produced by `run_benchmarks.py`. It then re-checks the eq. (33) erratum independently with SymPy.
""")

code(r"""
import json, os, sys, time, subprocess, textwrap
from pathlib import Path
import numpy as np
import alkahest as ak
from alkahest import fex

HERE = Path.cwd()
sys.path.insert(0, str(HERE))
import run_benchmarks as RB

env = json.loads((HERE / "results/env.json").read_text())
print("alkahest", ak.__version__, "from", ak.__file__)
print("alkahest commit (benchmarks):", env["alkahest_commit"])
print("threads:", os.environ.get("RAYON_NUM_THREADS"), "| host:", env["hostname"], "|", env["cpu"])
""")

md(r"""
## 1. The problem

$-\Delta u + u^3 + V u = 0$ on $[-1,1]^d$ with
$V(x) = -\tfrac19 \exp\!\big(\tfrac2d\sum_i \cos x_i\big) + \sum_i\big(\tfrac{\sin^2 x_i}{d^2} - \tfrac{\cos x_i}{d}\big)$.
The paper's stated solution is $u^\star = \tfrac13 \exp\!\big(\tfrac1d \sum_i \cos x_i\big)$. The paper reports that FEX finds the
$\exp(\cos(\cdot))$ structure here with relative errors of order $10^{-5}$.
""")

code(r"""
d, seed = 12, 0
rng = np.random.default_rng(seed)
prob, xi, xb, xt, exact, unary, mode = RB.make("nls", d, rng)
an = fex.analyze(prob)
print(an)
""")

md("## 2. Search (analysis + pruned FEX search)")

code(r"""
t0 = time.perf_counter()
res = fex.solve(prob, xi, xb, unary=unary, epochs=200, rng=rng, stall_epochs=20)
t_solve = time.perf_counter() - t0
err = RB.B.rel_l2(res, prob, xt, exact, mode)
print(f"found skeleton  : {res.key}   (proposal: {res.proposal.name if res.proposal else None})")
print(f"training loss   : {res.loss:.2e}")
print(f"candidates      : {res.candidates_scored}")
print(f"wall time       : {t_solve:.2f} s on {os.environ.get('RAYON_NUM_THREADS')} CPU threads")
print(f"rel. L2 (20 000 fresh points): {err:.2e}")
""")

md(r"""
## 3–4. Finalize: snap, prove at $d=12$, lift to symbolic $d$ and prove for all $d$

`finalize` turns the float candidate into an exact expression and checks the residual **symbolically**, with no sampling.
It then rewrites the expression and the PDE data with a symbolic dimension $d$ and an indexed sum $\sum_{i=1}^d$, and proves
that residual identically zero. The data's family in $d$ (here: $V$ with its $2/d$, $1/d^2$, $1/d$) is inferred from the single fitted
$d$, and is reported so that it can be checked against the paper.
""")

code(r"""
t1 = time.perf_counter()
out = fex.finalize(res, prob)
t_fin = time.perf_counter() - t1
v = out["verification"]
print(f"finalize: {t_fin:.2f} s, exact = {out['exact']}")
print("\nexact solution at d = 12:\n ", out["expr"])
print("\nverdict at d = 12      :", v["concrete"]["status"], "| PDE residual:", v["concrete"]["pde"][0]["residual"],
      "| method:", v["concrete"]["pde"][0]["method"])
sym = v["symbolic_d"]
print("\nsolution for symbolic d:", sym["expr"])
print("family (inferred)      :", sym["family"])
print("verdict for every d    :", sym["status"], "| residual:", sym["pde"][0]["residual"])
""")

md(r"""
### An independent spot check (mpmath, 60 digits)

The proof above is Alkahest's own. As an outside sanity check, we parse the returned closed form into SymPy, take its
Laplacian with SymPy's `diff`, and evaluate the PDE residual at random points with 60-digit **mpmath** arithmetic.
This is a sanity check, not a proof.
""")

code(r"""
import sympy as sp, mpmath as mp
mp.mp.dps = 60
xs = sp.symbols(f"x0:{d}")
S = sum(sp.cos(t) for t in xs)
# parse the expression finalize *returned* (Alkahest's printer uses ^ for powers)
u = sp.sympify(str(out["expr"]).replace("^", "**"), locals={f"x{i}": t for i, t in enumerate(xs)})
print("returned u equals the paper's u* = exp(S/d)/3:", sp.simplify(u - sp.exp(S / d) / 3) == 0)
V = -sp.exp(2 * S / d) / 9 + sum(sp.sin(t)**2 / d**2 - sp.cos(t) / d for t in xs)
resid = -sum(sp.diff(u, t, 2) for t in xs) + u**3 + V * u
f = sp.lambdify(xs, resid, "mpmath")
pts = np.random.default_rng(1).uniform(-1, 1, size=(5, d))
print([mp.nstr(f(*[mp.mpf(float(c)) for c in p]), 3) for p in pts])
""")

md(r"""
## 5. Lean certificate for $d = 12$

The certificate is a Lean 4 file. Its theorem is stated in **ordinary Mathlib notation**: `deriv` along coordinate lines,
`Real.exp` and `Real.cos`, about a plain `noncomputable def fexU`. It is closed by `pde_sound … (by decide +kernel)`, and `pde_sound`
is proved once in `Alkahest.Kernel.Pde`. A reader therefore has to trust the Lean kernel and read the statement, but does not have
to trust Alkahest. We check the file and then ask Lean which axioms the theorem uses. A proof that compiled while depending on
`sorryAx` would show up here.
""")

code(r"""
cert = out["certificate"]
print("status:", cert["status"], "| path:", cert["path"])
print("covers:", cert["covers"])
lean_src = cert["lean"]
Path("lean/certs").mkdir(parents=True, exist_ok=True)
cert_file = Path(f"lean/certs/nls_{d}_notebook.lean")
cert_file.write_text(lean_src)
stmt = lean_src[lean_src.index("theorem"):lean_src.index(":=\n")]
print(textwrap.shorten(stmt, 900, placeholder=" …"))
""")

code(r"""
leanproj = os.environ.get("LEANPROJ")
if leanproj:
    r = subprocess.run(["bash", "lean/check.sh", str(cert_file)], capture_output=True, text=True,
                       env={**os.environ, "LEANPROJ": leanproj})
    print(r.stdout or r.stderr[-2000:])
else:
    print("LEANPROJ not set: skipping the Lean check (see README, 'Lean certificates').")
""")

md(r"""
## 6. The full benchmark table

The table below is produced by `python run_benchmarks.py table results/suite.json` from the 3-seed run recorded in `results/`.
The notebook does not re-run it, because the full run takes about an hour.
""")

code(r"""
import pandas as pd
rec = json.loads((HERE / "results/suite.json").read_text())
df = pd.DataFrame(rec["rows"])
df["solved"] = df.rel_l2 <= 1e-6
g = df.groupby(["problem", "d"], sort=False)
summary = pd.DataFrame({
    "seeds": g.size(),
    "solved": g.solved.sum(),
    "total s (median)": g.total_s.median().round(2),
    "rel. L2 (median)": g.rel_l2.median().map(lambda v: f"{v:.1e}"),
    "exact at fitted d": g.concrete_interior.apply(lambda s: int(s.fillna(False).astype(bool).sum())) if "concrete_interior" in df else None,
    "proved for all d": g.symbolic_d_interior.apply(lambda s: int(s.fillna(False).astype(bool).sum())) if "symbolic_d_interior" in df else None,
    "Lean cert": g.certificate.apply(lambda s: int((s == "emitted").sum())) if "certificate" in df else None,
})
pd.set_option("display.max_rows", 200)
summary
""")

code(r"""
lean = [json.loads(l) for l in (HERE / "lean/check_results.jsonl").read_text().splitlines() if l.strip()]
pd.DataFrame(lean)[["file", "status", "check_s", "axioms", "sorryAx"]]
""")

md(r"""
## 7. The FEX-PG eq. (33) erratum, re-derived without Alkahest

FEX-PG (arXiv:2410.00835) eq. (33) states the RHS term $\frac{2d-2}{d}\theta^2$. That term comes from Lu–Guo–Yang–Zhu
(arXiv:2307.02766), who state the same RHS. With $\sigma = \theta(I+S)$ as printed (ones on the diagonal and the first
sub-diagonal), $\tfrac12\mathrm{Tr}(\sigma\sigma^\top \nabla^2 u) = \tfrac{2d-1}{d}\theta^2$ for $u = |x|^2/d$, so the stated solution leaves a
residual $\theta^2/d$. Alkahest's `finalize` reports this as `proved_nonzero`. Below is a SymPy-only computation that uses the exact
Gaussian moments for the jump term.
""")

code(r"""
print(subprocess.run([sys.executable, "scripts/erratum_check.py"], capture_output=True, text=True).stdout)
""")

nb["cells"] = cells
nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nbf.write(nb, HERE / "d5_demo.ipynb")
print("wrote", HERE / "d5_demo.ipynb")
