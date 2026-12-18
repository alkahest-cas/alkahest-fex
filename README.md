# Verified FEX in symbolic *d*

_Results found with Claude Opus 5.5_

Benchmarks with closed-form solutions in FEX paper are recovered exactly with a solution proved to solve the PDE in every dimension d.
This covers Liang–Yang FEX (Poisson, linear conservation law, cubic NLS, harmonic eigenproblem) and both high-dimensional PIDEs of FEX-PG (eqs. 32 and 33).

- **Proved for all d: 177 of 180 runs.** 3 seeds × the dimensions each paper reports (up to d = 100; 3 of the 9 for the
  printed-convention conservation law), plus FEX-PG's d = 500.
  "Proved" is a symbolic proof that the residual of the PDE family, with d a symbol, is identically zero.
- **Accuracy and time.** Rel. L² ≤ 7.5×10⁻¹⁵ in float64 (the papers report 10⁻⁵–10⁻⁸ in float32). The median time per solve
  (search + finalize + proof) is 0.3–36 s at d ≤ 100 on 8 CPU threads of a shared machine. The exception is the
  paper-convention conservation law at d = 53, at 191 s, where 2 of 3 seeds fail. FEX-PG reports 752–958 per solve for
  eq. (32), on an A100.
- **Lean certificates.** Every exact Poisson, conservation, NLS and eigen run emits a Lean 4 certificate for its d (99 in the suite). The 10 we checked all pass Lean's
  kernel, using only the standard axioms `propext`, `Classical.choice` and `Quot.sound`. A tampered copy is rejected.
- **The 3 failures** are all at d = 53 of the conservation law:
  - one seed is solved to 5e-15 but its coefficients do not snap to the exact form, so no proof is claimed;
  - two seeds of the paper's printed [−1,1]^d convention are not found by the search (GAPS A3).
- **Limitations.**
  - Both are numeric only, as no closed form exists: the variational committor (1.3e-2, against the paper's 3.51e-3; the strong form
    gets 2.9e-3) and the quartic eigenproblem (λ within 0.5%).
  - The two multi-scale examples we tried (arXiv:2510.22497) are **not solved**.
- **Erratum.** The run turned up an inconsistency in FEX-PG eq. (33), inherited from its source paper. We verified it
  independently of Alkahest (below).

---

## Comparison on the published FEX benchmarks

| problem | paper | d | paper: rel. error | paper: time | Alkahest: time per solve (median over seeds; range over d) | Alkahest: rel. L² (worst median) | solved | verdict |
|---|---|---|---|---|---|---|---|---|
| Poisson −Δu = −d, u = ½‖x‖² | 2206.10121 | 10–50 | “order 10⁻⁷” (float32)&nbsp;[a] | not reported&nbsp;[b] | 0.29–0.97 s | 2.1e-16 | 15/15 | **proved ∀d** 15/15; Lean cert 15/15, **Lean-checked** d = 10, 50 |
| Linear conservation law (reference-code convention&nbsp;[c]) | 2206.10121 | 5–53 | “order 10⁻⁷” (float32)&nbsp;[a] | not reported&nbsp;[b] | 1.4–36.0 s | 5.1e-15 | 27/27 | **proved ∀d** (paper's family) 26/27; Lean cert 26/27, **Lean-checked** d = 5 |
| Linear conservation law (paper's printed convention&nbsp;[c]) | 2206.10121 | 5–53 | “order 10⁻⁷” (float32)&nbsp;[a] | not reported | 1.3–191.1 s | 1.0e+00 | 7/9 | **proved ∀d** (paper's family) 7/9; Lean cert 7/9, **Lean-checked** d = 29 |
| Cubic NLS −Δu + u³ + Vu = 0 (found via u = e^v) | 2206.10121 | 6–48 | “order 10⁻⁵”&nbsp;[a] | not reported | 4.1–20.9 s | 4.0e-16 | 24/24 | **proved ∀d** 24/24; Lean cert 24/24, **Lean-checked** d = 6, 12, 24, 48 |
| Eigenproblem V = ‖x‖² (λ = d) | 2206.10121 | 2–18 | λ error “close to zero” (figure, d = 2–10) | not reported | 0.90–2.6 s | 4.5e-16 | 27/27 | **proved ∀d** 27/27; Lean cert 27/27, **Lean-checked** d = 10, 18 |
| Eigenproblem V = ‖x‖² + 0.1Σxᵢ⁴ (no closed form) | 2206.10121 | 10–18 | figure only (d = 10–18) | not reported | 10.5–13.5 s | 8.1e-03 | — | numeric (no closed form exists); λ within 0.5% of a 1-D FD reference |
| Committor, double well, β⁻¹ = 0.2 (strong form) | 2306.12268 | 10 | 3.51×10⁻³ | not reported | 9.7 s | 2.9e-03 | — | numeric (no closed form exists) |
| Committor, same, paper's variational loss | 2306.12268 | 10 | 3.51×10⁻³ | not reported | 9.3 s | 1.3e-02 | — | numeric (no closed form exists) |
| FEX-PG eq. (32), PIDE with Gaussian jumps | 2410.00835 | 2–100 | 2.05×10⁻⁷ – 9.05×10⁻⁷ | 752–958 (s&nbsp;[d], A100) | 0.48–9.0 s | 3.4e-16 | 42/42 | **proved ∀d** 42/42; no Lean cert (PIDE) |
| FEX-PG eq. (32) at d = 500 | 2410.00835 | 500 | 1.46×10⁻⁶ | not reported | 230.4 s | 1.1e-15 | 3/3 | **proved ∀d** 3/3; no Lean cert (PIDE) |
| eq. (32) with TD-NN's μ = 0.1&nbsp;[e] | 2410.00835 | 10–100 | — | — | 0.65–6.7 s | 3.5e-16 | 9/9 | **proved ∀d** 9/9; no Lean cert (PIDE) |
| FEX-PG eq. (33), radial drift + bidiagonal σ (consistent RHS&nbsp;[f]) | 2410.00835 | 25–100 | 6.97×10⁻⁸ – 1.67×10⁻⁷ | “roughly the same” as eq. (32) | 0.99–8.2 s | 3.5e-16 | 12/12 | **proved ∀d** 12/12; no Lean cert (PIDE) |
| eq. (33) with TD-NN's μ = 0.1, σ₀² = 10⁻⁴&nbsp;[e] | 2410.00835 | 25–100 | — | — | 1.0–6.8 s | 3.5e-16 | 12/12 | **proved ∀d** 12/12; no Lean cert (PIDE) |

Notes:
- *Time per solve* is `fex.solve` (analysis + search) plus `fex.finalize` (snap + exact proofs + certificate), as wall time, with
  `RAYON_NUM_THREADS=8`, on an AMD Threadripper PRO 3955WX. Other users kept the 1-minute load between 6 and 37 during the runs
  (`results/env.json`), so times are noisy. *Rel. L²* is measured against the exact solution on 20 000 fresh points (float64). For
  the eigenproblem it is computed after scaling; for NLS, after fixing the sign. *Solved* means rel. L² ≤ 10⁻⁶.
- *Proved ∀d* counts runs whose solution, rewritten with a symbolic d and `Σᵢ₌₁ᵈ`, makes the residual of the PDE family
  identically zero. The family is the one the paper prints, as audited in `results/families.md`. *Lean cert* counts emitted
  certificates; *Lean-checked* lists the d whose seed-0 certificate we ran through Lean (next section).
- Per-(problem, d) numbers are in `results/table.md`, and every run is in `results/suite.json`.

[a] As stated in the paper's text: "errors of order 10⁻⁷ … since the single-float precision is used" (Poisson, conservation), and
"order 10⁻⁵" for NLS. Per-d values appear only in figures, which we did not read off.
[b] The FEX paper reports no wall times (we checked arXiv v1–v3 and the current source). Instead we re-timed its reference
implementation (github.com/LeungSamWai/Finite-expression-method), unmodified except for timers, on one RTX 3090 here, for 6
search epochs and 200 fine-tune iterations (`scripts/time_ref.sh`). We measured 7.96 s/epoch and 19.9 ms per fine-tune iteration
(Poisson d = 10), 32.2 s and 80.8 ms (d = 50), and 1.65 s and 3.6 ms (conservation d = 5). Extrapolated to the paper's stated
schedule (1000 controller iterations of 10 candidates, then 10 × 20 000 fine-tune iterations), that is **≈3.3 h (Poisson d = 10),
≈13.4 h (d = 50) and ≈0.66 h (conservation d = 5)** per solve. This is an extrapolation, not a measured full run. It also
compares a fixed schedule with Alkahest's early stopping, and a GPU with a CPU. Alkahest's medians for the same rows are
0.3 s, 1.0 s and 1.4 s.
[c] The paper prints `(πd/4)u_t − Σᵢ₌₁ᵈ u_{xᵢ} = 0` with x ∈ [−1,1]^d. Its reference code (and Alkahest's harness, `bench_f4.py`)
counts t in d and uses `(d−1)π/4` on [0,1]^d. We ran both. In the reference convention at d = 5 and 17 the coefficient is exactly
π and 4π, and `finalize`'s *inferred* family is a different (also valid) one. We therefore also proved the paper's family, passed
explicitly, and the table counts that.
[d] FEX-PG's time table gives no unit. Its TD-NN row equals the "Time (s)" row of Lu et al. (arXiv:2307.02766), so these are
presumably seconds.
[e] FEX-PG says its constants follow Lu et al. but gives μ = 1. Lu et al. use μ = 0.1 and σ₀² = 10⁻⁴. These rows show that the
choice does not matter here.
[f] The RHS `(2d−1)/d·θ²` that the stated solution satisfies, in place of the printed `(2d−2)/d·θ²` (see the erratum below).
The family is passed explicitly, since one d cannot determine `(2d−1)/d`.

**GPU evaluator** (`fex.TorchEvaluator`, one RTX 3090; batched Adam, 40 steps, batch 1024 candidates; `results/gpu.json`):

| problem | d | CPU, 8 threads (cand/s) | 3090, float64 | 3090, float32 | max rel. loss diff GPU vs CPU |
|---|---|---|---|---|---|
| poisson | 10 | 156 | 317 | 774 | 7.2e-16 |
| poisson | 50 | 71 | 321 | 769 | 5.5e-16 |
| conservation | 20 | 140 | 635 | 1228 | 5.6e-16 |
| nls | 12 | 95 | 314 | 882 | 4.4e-15 |
| eigen | 10 | 132 | 344 | 853 | 1.1e-13 |
| committor | 10 | 105 | 252 | 647 | 3.3e-15 |
| eigen (u = e^v, centered) | 10 | 104 | 286 | 783 | 5.8e-15 |
| nls (u = e^v, least_squares) | 12 | 62 | 277 | 797 | 2.4e-15 |
| pide4 | 20 | 54 | 146 | 400 | 2.0e-14 |

The GPU path computes the same losses as the Rust CPU evaluator (agreement ≤ 1.1e-13). It is 2.0–4.5× faster than 8 CPU threads in
float64 and 5.0–12.8× in float32. The table runs above used the CPU path only.

---

## Pipeline

```mermaid
flowchart LR
  P["PDE + data<br/>(operator as an expression<br/>in u, ∇u, Δu, x)"] --> A
  A["analyze<br/>symbolic reading of the operator:<br/>substitutions (u = e^v), reductions,<br/>pruned unary vocabulary"] --> S
  S["FEX search<br/>paper's controller and tree;<br/>exact fused Laplacian +<br/>parameter Jacobian (Rust)"] --> F
  F["finalize<br/>filter → group → snap<br/>(LM on the normalised residual)"] --> C
  C["exact residual at fitted d<br/>(symbolic simplify,<br/>exact Gaussian jump integral)"] --> L
  L["lift to symbolic d<br/>Σᵢ₌₁ᵈ, family inferred or given;<br/>prove residual ≡ 0 ∀ d"] --> K
  K["Lean 4 certificate (fitted d)<br/>Alkahest.Kernel.Pde ·<br/>decide +kernel · axioms audited"]
```

1. **The operator is data.** A problem is an expression in jet symbols (`u`, `∇u`, `Δu`, `uₜ`, `x`), built either by
   `fex.Problem.poisson / transport / cubic_schrodinger / eigen / pide / dirichlet` or by `Problem.from_operator(jet, expr, …)`.
   Constants stay exact: FEX-PG's `0.3` is `3/10`.
2. **`fex.analyze`** reads that expression. For example, for `−Δu + u³ + Vu = 0` with `V` containing `exp(2/d·Σcos xᵢ)`, it
   proposes `u = e^v`, which turns the equation into `−Δv − |∇v|² + e^{2v} + V = 0` with a one-leaf solution
   `v = Σcos xᵢ/d − log 3`, and a vocabulary read from the data's functions (`exp-vocabulary` in the notebook). Each proposal
   prunes the unary table; the last proposal is always the paper's unrestricted search.
3. **Search.** This is the paper's risk-seeking policy gradient over the `depth2_sub` tree, each candidate scored by a short
   fit of its parameters. Every candidate's residual **and its exact parameter Jacobian** come from one Rust pass. The pass uses
   Forward-Laplacian jets (O(d) per node, never forming a Hessian), so Levenberg–Marquardt is available as well. PIDE jump terms
   use FEX-PG's Taylor-moment replacement (its eq. 23), built symbolically; it is exact for polynomials of degree ≤ 3 per
   coordinate.
4. **`fex.finalize`: filter, group and snap.** Coefficients at rounding level are dropped, near-equal leaf weights are tied (the
   analogue of FEX-PG's parameter grouping), and constants are snapped to rationals or to `π`, `log 3` and similar. A snap
   must pass a description-length test: a constant that costs `c` bits must match to within `snap_tol·2^{−c}`. Every move is
   accepted only if the refit loss stays under a gate.
5. **Exact verdict at the fitted d.** The residual of the snapped expression is simplified symbolically, with no sampling. For PIDEs
   the jump integral is computed **exactly** from the Gaussian MGF (`fex.gaussian_expectation`); the Taylor surrogate used in
   the search is not used here.
6. **Lift to symbolic d.** The solution and the problem data are rewritten with a symbolic `d` and indexed sums `Σᵢ₌₁ᵈ`, and the residual
   is proved identically zero. The data family (for example NLS's `V` with its `2/d`, `1/d²`, `1/d`) is **inferred from the one
   fitted d** and reported, or it is passed explicitly when one d cannot determine it (FEX-PG eq. 33's `(2d−1)/d`). For every row
   of the table, the proved family was compared with the paper's printed family (`results/families.md`). They agree except
   for the reference-convention conservation law at d = 5 and 17. There the inferred family is a different valid one, so the
   paper's family is also passed explicitly and proved; footnote [c].
7. **Lean 4 certificate** (concrete d). `Alkahest.Kernel.Pde.checkPde` is a reflective checker inside Lean. It differentiates the
   candidate with the kernel's own derivative, substitutes into the operator, and normalises to 0. Its soundness theorem
   `pde_sound` turns `checkPde … = true` (by `decide +kernel`) into a statement in ordinary Mathlib notation. A reader has to
   check that statement against the PDE, but does not have to trust Alkahest.

---

## Lean certificates

`finalize` emits a Lean 4 certificate for every Poisson, conservation, NLS and eigen run that is exact at its fitted d: **99 certificates**
in the suite. We checked a representative set (seed 0 of each listed d) with Lean 4.36.0 and Mathlib v4.36.0, using
`lean/check.sh` (`lake env lean -DwarningAsError=true <file>`, then `#print axioms fex_pde`):

| certificate | d | file size | check wall time (s), incl. import | status | axioms used |
|---|---|---|---|---|---|
| conservation | 5 | 2.4 kB | 15.9 | OK | propext, Classical.choice, Quot.sound |
| conservation_text | 29 | 13.9 kB | 29.5 | OK | propext, Classical.choice, Quot.sound |
| eigen | 10 | 5.1 kB | 15.9 | OK | propext, Classical.choice, Quot.sound |
| eigen | 18 | 9.1 kB | 19.6 | OK | propext, Classical.choice, Quot.sound |
| nls | 12 | 11.9 kB | 16.8 | OK | propext, Classical.choice, Quot.sound |
| nls **(tampered: 1/9 → 1/8 in the statement)** | 12 | 12.0 kB | 53.7 | **rejected** (type mismatch at `pde_sound … rfl`) | includes `sorryAx` (from the error) |
| nls | 24 | 23.8 kB | 24.3 | OK | propext, Classical.choice, Quot.sound |
| nls | 48 | 50.9 kB | 71.7 | OK | propext, Classical.choice, Quot.sound |
| nls | 6 | 6.5 kB | 18.0 | OK | propext, Classical.choice, Quot.sound |
| poisson | 10 | 3.3 kB | 15.7 | OK | propext, Classical.choice, Quot.sound |
| poisson | 50 | 21.8 kB | 59.8 | OK | propext, Classical.choice, Quot.sound |

- Importing `Alkahest.Kernel` with Mathlib alone takes 19.9 s here (`lean/import_baseline.lean`), and it is included in every
  time above. The machine's Lean files sit on a NAS, so import time varies from run to run.
- **Axiom audit.** Every accepted certificate depends on exactly `propext`, `Classical.choice` and `Quot.sound`, Lean's standard
  axioms. There is no `sorryAx`, and no `Lean.ofReduceBool`: the proof uses `decide +kernel`, not `native_decide`. A proof that
  compiles while secretly depending on `sorry` would show `sorryAx` here (the tampered file below does).
- **Negative control.** `nls_12_TAMPERED.lean` is `nls_12.lean` with one constant in the *statement* changed (1/9 → 1/8 in V).
  Lean rejects it: the checker certifies the original operator, so `pde_sound … rfl` no longer matches the statement.
- **What a certificate states** (from `nls_6.lean`): `noncomputable def fexU (x0 … x5 : ℝ) : ℝ := Real.exp (… Real.cos x0 / 6 …) / 3`
  and `theorem fex_pde (x0 … x5 : ℝ) : −(Σᵢ deriv (deriv (fun y => fexU … y …)) xᵢ) + fexU … ^ 3 + fexU … · V(x) = 0`, written out
  in full with `Real.sin`, `Real.cos` and `Real.exp`. The proof term is `pde_sound (u := …) (op := …) … (by decide +kernel) [x0, …] rfl`.
  To trust it you need the Lean kernel and a reading of the statement; you do not need to trust Alkahest.
- Not covered: the PIDEs, symbolic d, and boundary/initial conditions (see Limitations).

Check command:
```bash
LEANPROJ=<lake project with Mathlib v4.36.0 and `lean_lib Alkahest`, `lake build Alkahest` done> \
  bash lean/check.sh lean/certs/*.lean        # one JSON line per file: status, wall time, axioms
```

---

## The FEX-PG eq. (33) erratum

FEX-PG eq. (33) (`eqn:3.10` in the arXiv source) is the coupled-diffusion example

$$u_t + \tfrac{\varepsilon}{2}\|x\|\,x\cdot\nabla u + \tfrac12\mathrm{Tr}(\sigma\sigma^\top H(u)) + \int\big(u(x{+}z)-u-z\cdot\nabla u\big)\nu(dz)
= \lambda(\mu^2+\sigma^2) + \tfrac{2d-2}{d}\theta^2 + \tfrac{\varepsilon}{d}\|x\|^3,\qquad u(T,x)=\tfrac1d\|x\|^2,$$

with $\sigma = \theta(I+S)$, where $S$ has ones on the first sub-diagonal, as printed in the paper's matrix. Its stated solution is
$u = \|x\|^2/d$.

**Claim.** For that $u$, $H(u) = \tfrac2d I$, so $\tfrac12\mathrm{Tr}(\sigma\sigma^\top H) = \tfrac{\theta^2}{d}\|I+S\|_F^2 = \tfrac{2d-1}{d}\theta^2$,
because $I+S$ has $d + (d-1) = 2d-1$ unit entries. The drift and jump terms match the RHS exactly:
$\tfrac{\varepsilon}{2}\|x\|\cdot\tfrac{2}{d}\|x\|^2 = \tfrac{\varepsilon}{d}\|x\|^3$, and $\lambda\,\mathbb E\|z\|^2/d = \lambda(\mu^2+\sigma^2)$.
The stated solution therefore leaves the constant residual **$\theta^2/d$**. The RHS consistent with it has $\tfrac{2d-1}{d}\theta^2$.

**How it was checked.**
- Alkahest's `finalize` refutes the printed RHS (residual `θ²/d`, `proved_nonzero`; `tests/test_fex_g6.py` on `main`). That is #601's finding.
- **Independently of Alkahest**, `scripts/erratum_check.py` builds the operator in SymPy for d = 2…8 with the printed σ. It takes the
  jump expectation from exact Gaussian moments and gets residual θ²/d against the printed RHS and 0 against `(2d−1)/d`, at every
  d (output in `results/erratum_check.txt`).
- **Where it comes from.** The example, and the same `(2d−2)/d`, appear in its source, Lu, Guo, Yang & Zhu, *Temporal difference
  learning for high-dimensional PIDEs with jumps* (arXiv:2307.02766, SISC 2024). FEX-PG inherited it.
- `(2d−2)/d` would be right if one of the 2d−1 nonzeros of σ were absent, for example σ₁₁ = 0. Nothing in either paper suggests that.

**What it affects.** The printed equation is itself solvable. Its RHS is the consistent one minus the constant θ²/d, which a
`u_t` term absorbs, so its exact solution is $u = \|x\|^2/d + \tfrac{\theta^2}{d}(T-t)$ (checked by the script for d = 3, 5). On
t ∈ [0,1], x ∈ [−1,1]^d, that function is **2.7e-3 (d = 25) to 6.9e-4 (d = 100)** away in rel. L² from the stated solution. FEX-PG
reports 7e-8 to 1.7e-7 against the stated solution. So FEX-PG's runs cannot have been solving the equation as printed: the
inconsistency is presumably in the typeset equation only, and the code used a consistent RHS (or a different σ). We cannot confirm
that without their code. The benchmark here uses the consistent `(2d−1)/d` (`pide5`, `pide5_tdnn`).

Two smaller points, also checked by the script:
- FEX-PG eq. (32) prints the drift contribution on the RHS as $\tfrac{\varepsilon}{2}\|x\|^2$, where $\tfrac{\varepsilon}{d}\|x\|^2$ is right
  (Lu et al. print the latter). This is inert because the example sets ε = 0.
- FEX-PG says its constants are "as in [Lu et al.]" and gives μ = 1 for eq. (32). Lu et al. use μ = 0.1, and FEX-PG gives no μ for
  eq. (33). Both readings are run below (`pide4`/`pide5`: μ = 1; `*_tdnn`: μ = 0.1, σ₀² = 10⁻⁴).

---

## Multi-scale / oscillatory cases (arXiv:2510.22497): tried, not solved

Both problems below are from *Multi-Scale Finite Expression Method for PDEs with Oscillatory Solutions on Complex Domains*
(arXiv:2510.22497), run through the same `fex.solve` → `fex.finalize` with the paper's unary table, 3 seeds each.

| problem (arXiv:2510.22497) | d | paper's multi-scale FEX | Alkahest: found | rel. L² (3 seeds) | verdict |
|---|---|---|---|---|---|
| Poisson–Boltzmann ex. 1: Δu − u = f, u = Σᵢ cos(2xᵢ), Dirichlet, unit ball [g] | 10 | (paper runs d = 100) | `L[sq] + L[cos]`, `sin(L[sq] + L[cos])` | 9.2e-5 – 2.6e-4 | **not solved**: `unverified`, no exact form |
| same | 100 | absolute relative error "drops to the order of 10⁻⁶" (text, during fine-tuning) | `L[sq] + L[cos]` (3/3) | 1.5e-7 – 1.7e-7 | **not solved**: `unverified`; finalize took 930–1070 s to refuse (GAPS A4) |
| 2-D Poisson −Δu = 2μ² sin(μx₁) sin(μx₂), μ = 7π, square minus 3 disks [h] | 2 | rel. L² 4.9×10⁻⁷ | `exp(L·L)`, `sin(L + L[cos])`, `cos(L[exp]·L[sin])` | 0.85 – 1.25 | **failed** (the fit does not resolve the oscillation at all) |

What happened, and why:
- **Poisson–Boltzmann: the solution is outside the search space.** Alkahest's leaf is `Σᵢ αᵢ φ(xᵢ) + β`, with φ applied to the
  raw coordinate, so there is no `cos(ωxᵢ)` with ω ≠ 1 and no depth-2 tree builds `Σᵢ cos(2xᵢ)`. The search therefore returns the
  best fit it can, `Σ aᵢxᵢ² + Σ bᵢ cos xᵢ + c`. On the 100-d unit ball every |xᵢ| is ≈ 0.1. There `cos 2x` is very well matched by
  a combination of `x²` and `cos x` (the two agree through order x⁴ for suitable weights), so this fit reaches rel. L² 1.6e-7. That looks like a solve, but it is not one. The exactness gate catches it:
  `finalize` reports `unverified`, snaps nothing and emits no certificate. This is the main point of the pipeline. A numeric
  error of 1e-7 is not by itself evidence that the structure was found.
- **Oscillatory 2-D Poisson: no frequency resolution.** `sin(7πx₁)·sin(7πx₂)` *is* in the search space (`sin(L[id])·sin(L[id])`),
  but inner frequencies start at O(1) and the loss is highly oscillatory in ω. The multi-scale paper's "symbolic spectral
  composition" (a range of scales per periodic operator) and its redesigned linear input layer address exactly this, and
  Alkahest has neither. `fex.analyze` also does not read the frequency 7π out of the right-hand side.
- Both are recorded as capability gaps in `GAPS.md` (A1, A2), with reproducers. Adding scale-augmented operators
  (`sin(k·)`, `cos(k·)` for a ladder of k) to the leaf and inner tables would be the natural first step, and FEX's own
  multi-scale design suggests the same.

[g] The paper says "on a 100-dimensional unit sphere" for ex. 1 and "the unit ball" for ex. 2. We used the ball (interior points
uniform in the ball, boundary points on the sphere) for ex. 1. [h] "First domain": holes at (−0.5, 0.5), (0.5, 0.5), (0.5, −0.5)
with radii 0.1, 0.2, 0.2. The square is not stated in the excerpt we read; we used [−1, 1]².

---

## Limitations

- **The variational committor is worse than the strong form.** With the paper's own Ritz loss (`Problem.dirichlet`, same
  points), Alkahest gets rel. L² 1.2–1.3e-2, against 2.9e-3 for the strong-form least-squares loss. The paper's FEX reports
  3.51e-3 with the variational loss. In our runs the Monte Carlo Ritz energy is a much flatter objective in the transition
  region. Sampling from molecular-dynamics data, as the paper does for its butane example, was not tried here. The committor has
  no closed form, so both verdicts are numeric only.
- **No Lean certificates for PIDEs or for symbolic d.** The all-d proofs, and every PIDE proof, are Alkahest's symbolic residual
  checks (`exactly_verified`), not Lean proofs. A PIDE certificate needs the exact Gaussian jump integral inside the Lean kernel; a
  symbolic-d certificate needs a kernel notion of an n-fold sum. Neither exists yet. Lean certificates exist for Poisson,
  conservation, NLS and eigen at concrete d.
- **The Lean statement uses coordinate `deriv`.** The theorem's Laplacian is `Σᵢ deriv (deriv (y ↦ u(…, y, …))) xᵢ`, iterated
  one-dimensional derivatives along coordinate lines. For these everywhere-smooth closed forms this is the Laplacian, but the bridge
  to Mathlib's `InnerProductSpace.laplacian` on `EuclideanSpace ℝ (Fin d)` is not proved. Boundary, initial and terminal
  conditions are checked by Alkahest, not by Lean.
- **Families are inferred from one d.** The symbolic-d proof is for the family `finalize` infers (or is given), and it is reported.
  For every row of the table we compared it with the paper's printed family (`results/families.md`). At d = 5 and 17 of the
  reference-convention conservation law the inferred family differs, so the paper's family was proved explicitly. A reader should do the same for new problems, since a
  single d can be consistent with several families (FEX-PG eq. 33 needs `family=`).
- **Multi-scale / oscillatory problems are not solved** (see above). That paper's spectral-composition module and input layer have
  no Alkahest counterpart.
- **No closed form, no proof.** The quartic eigenproblem and the committor get numeric verdicts only, as they should.
  `finalize` withholds "exact" whenever a coefficient does not snap.
- **Timing caveats.** Work is conducted on a shared 32-core server at a 1-minute load of 6–37 from other users. Alkahest used 8 CPU threads; the FEX
  papers used one GPU. The "speed-up" against the reference code is an extrapolation from a few measured epochs (footnote [b]), not a
  measured full run. The FEX (JMLR) and committor papers report no wall times at all.

---

## Reproducing

```bash
# 1. Build alkahest at the commit above (features as used here)
git -C <alkahest> worktree add /tmp/ak 1979084e2099301ec58294e10c8d8107151d0188
maturin build --release -m /tmp/ak/alkahest-py/Cargo.toml \
  --features "parallel egraph cranelift groebner system-gmp" -o wheels
pip install --no-deps --target site wheels/*.whl          # private site dir; system-gmp only changes linking
export PYTHONPATH=$PWD/site RAYON_NUM_THREADS=8

# 2. The table (3 seeds; about an hour of compute here, run one problem at a time)
python run_benchmarks.py suite --problems poisson --seeds 3 --json runs/poisson.json --lean-dir lean_all
#    ... likewise for: eigen eigen_quartic nls pide4 pide4_tdnn pide5 pide5_tdnn committor committor_ritz
#                      conservation_text conservation pb1 osc2d
python scripts/merge_results.py runs/*.json results/suite.json
python run_benchmarks.py table results/suite.json > results/table.md
python run_benchmarks.py gpu --json results/gpu.json       # needs CUDA + torch

# 3. Lean (Lean 4.36 + Mathlib v4.36.0)
cd <alkahest>/lean && lake exe cache get && lake build Alkahest      # or any project with lean_lib Alkahest
LEANPROJ=<alkahest>/lean bash lean/check.sh lean/certs/*.lean

# 4. Independent erratum check (SymPy only) and the notebook
python scripts/erratum_check.py
python scripts/make_notebook.py && jupyter nbconvert --to notebook --execute --inplace d5_demo.ipynb
```

---

Files:

| path | what |
|---|---|
| `run_benchmarks.py` | the driver (problems, one run, environment record, table) |
| `scripts/bench_f4.py` | alkahest's `benchmarks/fex/bench_f4.py` at the commit above, vendored unchanged |
| `results/suite.json` | every run: per (problem, d, seed) times, rel. L², verdicts, inferred families, certificate status; plus `env` (commit, CPU, GPU, load) |
| `results/table.md` | per-(problem, d) summary generated from it |
| `results/gpu.json` | CPU vs `fex.TorchEvaluator` throughput and agreement |
| `results/reference_timing.json`, `results/reference_timing_raw/` | re-timing of the reference FEX code (`scripts/time_ref.sh`, `scripts/ref_timing.py`) |
| `results/erratum_check.txt` | output of `scripts/erratum_check.py` |
| `lean/certs/*.lean`, `lean/check.sh`, `lean/check_results.jsonl` | certificates, the checker command, check times and axioms |
| `d5_demo.ipynb` | executed notebook (NLS d = 12 end to end, then the tables); 49 s top to bottom here |
| `papers.md` | exactly which statements were taken from which paper |

---

## Many-body FEX ([`many-body/`](many-body/README.md))

Ground states of many-body Hamiltonians found by FEX at small particle number N and **proved for every N**: Calogero–Moser,
coupled oscillators (also proved for every dimension D), Hooke's atom; exact fermion antisymmetry and energies; fermion VMC
for He, Li and Be (statistical); and certified energy brackets for helium. See [`many-body/README.md`](many-body/README.md)
for the results, methods and the gaps (`many-body/GAPS.md`).

---

## Neural-symbolic learning with evidence ([`neural-symbolic/`](neural-symbolic/README.md))

A different method for functions where part of the answer may have no formula. It tests hypotheses about an unknown function of 100 inputs, names the
parts that have formulas and keeps the rest as small networks. On 150 unseen random functions it recovers the right structure in 496 of 540 runs (92%)
with queries or broad tables, and claims a wrong one in 6%. On i.i.d. tables it gets 123 of 180. See
[`neural-symbolic/README.md`](neural-symbolic/README.md) for the results, methods and limits, or open the
[interactive page](https://alkahest-cas.github.io/alkahest-fex/neural-symbolic/paper.html).
