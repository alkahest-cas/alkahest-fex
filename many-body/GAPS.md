# D6: gaps, blockers and caveats

_2026-12-09 · Claude Code claude-opus-5-5 · alkahest `902692390ec2c23f3e3ba2867e9488fcaeee99fc` (main) + #649 `40deda2e`,
#650 `939e7be9`, #651 `9bc62eaf`, #653 `26182b2a` merged locally as `d7d3b746bba5028da97af9cef423fbbdb1d83adf`_

These are the things that blocked or weakened the demo. Nothing in the alkahest repo was changed, and nothing was pushed. The
reproducers assume `PYTHONPATH` points at the wheel built from the commit above.

## G1. FEX cannot express the Calogero–Sutherland Jastrow factor

A pooled pair leaf is `α Σ_{i<j} φ(r_ij) + β`, with φ a single entry of the unary table applied to the raw distance. The
Sutherland ground state needs `λ Σ_{i<j} log|sin(π r_ij / L)|`: a composition (log ∘ |sin| ∘ scale) inside the pooled sum.
`U(P)` applies the unary to the *pooled sum* (`log(α Σ sin r_ij + β)`), which is a different function. This is D5's gap A1
(no inner frequency) carried over to pair leaves. The multi-scale FEX design (arXiv:2510.22497, a scale-augmented unary set)
would cover it if applied inside the pooled leaf, as would a composite-unary pool such as `P[log∘|sin|]`.

The ∀N proof in the README therefore uses a hand-supplied closed form (`scripts/exp4_sutherland.py`).

## G2. Concrete-N cross-check of Calogero–Sutherland stops at N = 5 (symbolic λ) / N = 6 (λ = 2)

`verify_many_body_concrete` is the independent check, an expansion at fixed N. For the ring it returns `unknown`
(`method: none`) after about 5 s at N = 5 with a symbolic λ, and at N = 6 with λ = 2. It proves N = 5 at λ = 2 in 23 s. This
check only cross-checks the result. The ∀N proof is a different algorithm (body-form normal form + half-angle substitution)
and is unaffected (0.6 s).

```python
from exp4_sutherland import build            # scripts/
import alkahest as ak, alkahest.experimental as akx
p, x, N, lam, psi, V, E = build()
print(akx.verify_many_body_concrete(psi, V, E, x, N, 5)["status"])        # unknown
two = {lam: p.integer(2)}
print(akx.verify_many_body_concrete(*(ak.subs(e, two) for e in (psi, V, E)), x, N, 5)["status"])  # proved_zero (~23 s)
```

## G3. `lift_many_body` lifts in N, not in D

The ∀D proof of the coupled oscillators uses a symbolic-D form that the script writes by hand from the lifted N-form
(`exp2_oscillators_fex.py`, part B). An automatic lift in D would fit the D = 1, 2, 3 results (all present in
`results/exp2_oscillators.json`) to a polynomial family in D, as `lift_many_body` does for N, and call
`verify_many_body(dim=D)`. Symbolic-D mode only accepts ψ and V that see the particles through `|x_i|²`, `x_i·x_j` and
`|x_i − x_j|²`, with polynomial dependence on D (`E-MB-003` otherwise). So Calogero–Moser with `r⁻²` would need its
D-dimensional three-body term, which the test suite has (it is proved here as `calogero_type_D_dim`). Coulomb problems are out
of scope.

## G4. Default term cap in `finalize_many_body` makes correct large-N fits look unverified

`finalize_many_body(..., verify_max_terms=20000)` is the default. At N = 40 the Calogero check has 35 220 grouped pieces, so a
fit with exactly snapped parameters (`2, 0, −1/2, 0`, loss 10⁻²²) comes back `status: unverified,
method: "more than 20000 pieces"`. That is sound (nothing is claimed), but the status reads like a failed search. Passing
`verify_max_terms=3_000_000` proves it (README, scale table). Suggested fix: report `not_attempted (term cap)` as a distinct
status, and have the lift accept results checked only at small N (which is what it needs anyway).

```python
import numpy as np
from alkahest import fex
n = 40
prob = fex.Problem.many_body(n, 1, one_body=lambda r: r**2 / 2, pair=lambda r: 2 / r**2)
tpl = fex.Template.many_body("B(P,R2)", n, 1); rng = np.random.default_rng(5040)
pts = fex.sample_particles(300, n, 1, scale=4.0, min_distance=0.02, rng=rng)
res = fex.solve_many_body(tpl, prob, pts, epochs=30, batch=32, rng=rng)
print(fex.finalize_many_body(res, prob, template=tpl, points=pts)["verification"]["method"])  # more than 20000 pieces
```

`fex.sample_particles(..., min_distance=0.05)` with the default `scale=1` also fails at N ≥ 40 ("min_distance is too large
to sample from N(0, scale²)"). The script passes `scale ≈ √N/1.5` and `min_distance=0.01`.

## G5. Search-time VMC error bars are underestimated

In the Hooke search (`loss="vmc"`, 128 walkers × 30 steps), 3 of 10 seeds end on a non-exact skeleton whose reported VMC
energy is *below* the exact ground-state energy 2: 1.99779 ± 0.00101, 1.99976 ± 0.00067 and 1.99728 ± 0.00055 (up to 5σ). A
variational estimate cannot be below E₀, so these error bars are too small, probably from autocorrelation in short chains.
They rank candidates and are never used as proofs; the 7 exact seeds are proved by `finalize_many_body`. The final VMC
benchmark (#650: 2000 walkers, 400 steps, thinning, blocked errors) did not show this (all atoms above exact).

## G6. No Lean certificates for many-body results

D5 emitted Lean 4 certificates for each concrete-d PDE solution. The reflective kernel (#613, #618) has no support yet for
symbolic-N pair sums or Jastrow products, nor for the exact-tier energy bounds (the docs list this as future work). Every
"proved" in D6 is Alkahest's own symbolic proof, with an independent concrete-N expansion as a cross-check. None is
Lean-checked.

## G7. Hooke's atom: only ω = 1/2, and only N = 2

Taut's other exact frequencies have relative parts `(1 + a r + b r² + …)`. `log` of a polynomial of degree ≥ 2 in r₁₂ needs
a sum of pooled leaves inside one `log`, which the depth-2 template `B(U(P),R2)` cannot express. Hooke's atom with N ≥ 3 is
not exactly solvable, so there is no ∀N statement to make.

## G8. Rigorous bounds: loose Temple, and no rigorous tier for Li/Be

- Temple's lower bound for helium is 0.054 below the exact energy with the best 3-parameter trial. The causes are the variance
  (about 0.04 Eh²) and the small gap ε₁ − ⟨H⟩ ≈ 0.74 (README §3). Not tried today: more Hylleraas terms, or a better ε₁.
- The exact Hylleraas tier is two-electron only. Cartesian Coulomb `⟨H²⟩` is refused (`E-MB-200`), and validated quadrature
  is limited to n ≤ 3 Cartesian or 1 radial dimension. Li and Be therefore have **VMC estimates only** (statistical), and no
  certified brackets.

## G9. "Ground state" is not proved by Alkahest

`verify_many_body` proves that ψ is an eigenfunction with energy E, plus coincidence and boundary conditions. That it is the
*lowest* eigenvalue (in the bosonic sector, or the lowest antisymmetric one for fermions) is the classical result, from
positivity of ψ on each sector and the cited literature. It is not part of Alkahest's output. The only exception here is
Hooke's relative motion, where Temple = Rayleigh = 5/4 certifies the lowest l = 0 level. Turning "eigenstate + ψ > 0 on the
connected configuration domain" into a ground-state certificate would be a natural addition.

## G10. Boundary condition for the oscillators is reported `assumed`

For the lifted coupled-oscillator ψ, the pair Gaussian `−(√(N+1) − 1)/(2N) Σ r_ij²` makes the decay check report `assumed`:
the verifier proves decay only for a one-body Gaussian plus Jastrow logarithms. Here both quadratic terms are negative
semi-definite and the one-body term is definite, so ψ is square-integrable, but Alkahest does not prove it. The README reports
it as `assumed`.

## G11. At large N, with the default tolerance, the search returns the *singular* Calogero solution, and `finalize_many_body` still says `exactly_verified`

The log-form equation `−½(Δv + |∇v|²) + V = E` is also solved exactly by non-normalisable functions. For Calogero–Moser,
`λ → 1 − λ` gives `ψ = ∏ r_ij^{−1} e^{∓Σx²/2}` at λ = 2, since g = λ(λ − 1) = 2 for λ = −1 as well. `solve_many_body` refits
the best skeleton from sign-flipped starts and keeps the exact solutions with loss ≤ `target_loss` (default **10⁻²⁰,
absolute**). It then picks the lowest-energy one that passes a decay/regularity check on sample points.

The loss of the physical solution grows with the energy scale (about N²). At N = 80 it is 4×10⁻¹⁹, so it is no longer
"exact" under the absolute tolerance. Meanwhile the singular solution, whose energies are smaller, passes (3×10⁻²⁰). With the
default tolerance, the N = 80 run therefore returned λ = −1 with E = −3120. (In an earlier run with a different sampling scale,
N = 120 also returned the singular branch, with E = −7080.) The reference ground state at N = 80 is 6360, and no normalisable
state has an energy below it.

Alkahest did flag this: the selection record (`res.attempts[0]["selection"]["physical"]`) is `False`, with only ±3120
among the exact solutions seen. But `finalize_many_body` then reports `exactly_verified` with E = −3120. That is a correct
statement: the function satisfies Hψ = Eψ away from coincidences. It is not a bound state, though, and the fixed-N result
carries **no coincidence or boundary conditions**, so a user reading only the finalize status is misled. Those conditions
are only checked by `verify_many_body` in the lift. With `target_loss` scaled as 10⁻²⁰·(N/20)⁴, the selection finds all
four branches (±3120, ±6360) and picks the physical one, E = 6360. N = 120 gives E = 14 340 the same way. Both runs are in
`results/exp1_calogero.json` (`fex_at_large_N_default_tol`, `fex_at_large_N`).

Suggested fixes:
- make the selection tolerance relative to the energy scale;
- attach `conditions` to `finalize_many_body`'s result at fixed N, as `verify_many_body` does for symbolic N;
- refuse to call a solution "physical" when its energy is below an available lower bound.

```python
import numpy as np
from alkahest import fex
from alkahest._fex_many_body import physical_check
n = 80
prob = fex.Problem.many_body(n, 1, one_body=lambda r: r**2 / 2, pair=lambda r: 2 / r**2)
tpl = fex.Template.many_body("B(P,R2)", n, 1); rng = np.random.default_rng(5080)
pts = fex.sample_particles(300, n, 1, scale=4.0, min_distance=0.005, rng=rng)
res = fex.solve_many_body(tpl, prob, pts, epochs=30, batch=32, rng=rng)
print(res.theta[:3])                              # [-1, ~0, ±0.5]: the singular branch
ev = fex.Evaluator(tpl, prob, pts); t = np.array(res.theta); t[0], t[2] = 2, 0.5
print(ev.loss(res.e, t), physical_check(ev, res.e, t))   # 4e-19 (> 1e-20), physical: True
```

## Caveats on the numbers

- Timings are wall time on a shared 32-thread machine (AMD Threadripper PRO 3955WX), `RAYON_NUM_THREADS=8`, with other users'
  load (the 1-minute load average is recorded in each `results/*.json` under `env`).
- FEX searches on these models are fast (well under a second) because the templates are small and the target lies in them.
  This shows that exact recovery + proof works, not that FEX scales to hard many-body problems. The interesting open
  question (next steps) is what happens when the closed form is *not* in the template.
- The float64 local-energy check at large N uses derivatives written by hand in the script. It is an independent sanity
  check of the lifted formula, not a proof. Its loss of accuracy at N = 1000 is a property of float64, not of the closed
  form.
