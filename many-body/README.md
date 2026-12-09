# D6: many-body FEX — ground states found at small N, proved for every N

_Results found with Claude Opus 5.5_ · 2026-12-09 ·
**Alkahest:** `main` at `902692390ec2c23f3e3ba2867e9488fcaeee99fc` (after #638) with four approved, not-yet-merged
branches merged locally (no conflicts) into the local commit `d7d3b746bba5028da97af9cef423fbbdb1d83adf`:

| PR | branch | head |
|---|---|---|
| #649 `finalize_many_body` proves Hooke's atom | `feat-mb/fex-hooke` | `40deda2ef8579544c5f043ddcacb047f16c35cd8` |
| #650 fermion VMC benchmark (He/Li/Be, 1-D trap) | `feat-mb/fermion-vmc` | `939e7be95290c618a44ae4e6b88f5051f1a69757` |
| #651 exact ⟨H²⟩ for Eckart helium, Bazley ε₁, Boys functions | `feat-mb/bounds` | `9bc62eaf7cfe2349b4d55be48daae47006ea94fc` |
| #653 `verify_many_body` with symbolic dimension D, coincidence/boundary conditions | `feat-mb/symbolic-dim` | `26182b2a974f2da7b1ff6d8e432fbb1797012590` |

Already on `main` and used here: #612 (pair sums, Hψ = Eψ over symbolic N), #614 (antisymmetry, Slater determinants,
Slater–Jastrow evaluator), #615 (FEX many-body leaves R, R2, P, P2), #616 (`lift_many_body`), #617 (energy bounds), #619 (VMC).

*A follow-up to the verified-FEX benchmark suite at the root of this repository (FEX in symbolic d).*

**Vocabulary.** **Proved** means Alkahest returned `exactly_verified` / `proved` / `proved_zero` (a symbolic identity, or an
exact rational/closed-form computation enclosed in Arb for the energy bounds). **Numeric** means a float64 evaluation.
**Statistical** means a Monte Carlo estimate with a one-sigma blocked error bar; it is never a bound. Nothing below is called
proved unless Alkahest reported it so.

---

## Headline

**FEX, run on 2–8 particles, recovers the exact ground-state wave functions of classic solvable many-body models
(Calogero–Moser, coupled oscillators, Hooke's atom). For the first two, Alkahest then proves Hψ = Eψ for every particle
number N, and for the coupled oscillators also for every spatial dimension D.** The energies come out as exact closed forms
in N, such as `E(N) = N² − N/2` or `E(N) = D/2 (1 + (N − 1)√(N + 1))`. A fourth model, Calogero–Sutherland, is proved for
every N from a hand-supplied closed form, since FEX cannot express it yet.

- **Calogero–Moser** (1-D harmonic trap + g/r², g = λ(λ−1); cold atoms): couplings λ = 3/2, 2, 3 × 3 seeds × N = 3…7.
  **45/45** searches end in the exact closed form, proved at that N. **9/9** lifts are **proved for every N**, with
  `E(N) = N/2 + λN(N−1)/2`. Each search + finalize takes 0.06–0.6 s, and each lift + symbolic-N proof under 0.1 s.
  Alkahest also proves the coincidence condition (ψ ~ |x_i − x_j|^λ with λ > 1, so Hψ = Eψ holds as a distributional identity
  on all of ℝᴺ) and the boundary condition (ψ is square-integrable).
- **N coupled oscillators** (Moshinsky model, generalised): D = 1, 2, 3 × 3 seeds × N = 2…8. **63/63** exact and proved at
  their N, including the quadratic-surd pair weights `(1 − √(N+1))/(2N)`. **9/9** lifts are **proved for every N**. The lifted
  closed form, rewritten with component sums Σ_{c=1}^{D}, is **proved for every N and every D** in 0.02 s, and so is the
  general (ω, Ω) family. A wrong D-dependence is refuted.
- **Hooke's atom** (two electrons, Coulomb repulsion, harmonic trap, ω = 1/2): FEX with a VMC loss recovers
  `ψ = (1 + r₁₂/2) e^{−(r₁²+r₂²)/4}`. Exactly that form comes back in **7/10** seeds, and for each of those `finalize_many_body`
  **proves E = 2** exactly, in about 2.7 s per seed. The other 3 seeds return smooth approximations, which are not proved. The
  energy-bounds module independently certifies the relative-motion level: Rayleigh = Temple = 5/4, so the variance is zero.
- **Calogero–Sutherland** (ring, 1/sin²): **proved for every N**, with symbolic λ and L. Periodicity is proved; the
  coincidence condition is proved for λ = 2 and assumed (stated) for symbolic λ. **This one is not found by FEX**: the
  closed form is supplied by hand, because the leaves cannot express ∏|sin(πr/L)|^λ (gap G1).
- **Fermions.** The trapped free-fermion state `∏_{i<j}(x_i − x_j) e^{−Σx²/2}` is **proved antisymmetric, and proved to have
  E = N²/2, for every N** (0.04 s). At concrete N = 2…8 the Slater determinant of Hermite orbitals is proved antisymmetric
  with E = N²/2, and E − ½ is refuted. The concrete-N cost grows from 1 ms to 3.5 s at N = 8, which is the point of the
  symbolic-N route.
- **Fermion VMC** (statistical): with a single-zeta Slater determinant × Padé–Jastrow factor, the VMC estimates for He, Li
  and Be land between the Hartree–Fock limit and the exact energy, recovering 34%, 36% and 28% of the correlation energy. Each
  atom takes 5–13 s.
- **Helium** (realistic, no closed form): a **certified bracket [−2.95745, −2.90202]** around the exact −2.903724…, from a
  3-parameter Hylleraas trial (Temple with Bazley's ε₁, exact tier). The best certified upper bound is **−2.902273**, which is
  **below** the VMC estimate −2.8759 ± 0.0013 of the single-zeta Slater–Jastrow ansatz above. The lower bound is loose (by
  0.054), and we explain why below.
- **Large N.** The proved energy is a closed form in N: E(1000) = 999 500 (λ = 2) needs no computation. FEX + exact
  finalize also run directly at N = 10, 20, 40, 80 and 120 (λ = 2): the exact constants (λ = 2, Gaussian ½) and E = 14 340 are
  proved at N = 120 in 230 s. The exact check of the fitted closed form grows like N³ (893 k grouped pieces at N = 120).
  **Caveat (G11):** with the default absolute search tolerance, N = 80 lands on the singular λ → 1 − λ branch (E = −3120).
  The search flags this as not physical, but finalize still proves Hψ = Eψ for it. A tolerance scaled with N fixes it.
  In float64, the local energy of the closed form at N = 1000 loses accuracy: its relative deviation reaches 3.7×10⁻⁵ at
  λ = 3, from cancellation near close pairs. The symbolic proof has no such issue.

**What is *not* claimed.** Alkahest proves that these ψ are **eigenfunctions** with the stated E, plus the stated
coincidence and boundary conditions. That each is the **ground state** is the classical literature result. It follows from
the standard positivity argument (ψ > 0 on each sector or, for fermions, the lowest antisymmetric state). **Alkahest does not
prove that ground-state property**, except where a Temple lower bound certifies it (the Hooke relative motion, l = 0 sector).
There are no Lean certificates for any many-body result yet (G6).

---

## Results

### 1. Exact many-body ground states found by FEX and lifted to every N

| model | H | FEX template | runs (exact + proved at N) | lifts proved ∀N | E(N), proved | time per solve (median range) | lift + ∀N proof |
|---|---|---|---|---|---|---|---|
| Calogero–Moser, λ = 3/2 | −½Σ∂ᵢ² + ½Σxᵢ² + ¾Σ r_ij⁻² | `B(P,R2)` | 15/15 (N = 3…7) | 3/3 | `3/4 N² − N/4` | 0.11–0.43 s | 0.08 s |
| Calogero–Moser, λ = 2 | … + 2Σ r_ij⁻² | `B(P,R2)` | 15/15 | 3/3 | `N² − N/2` | 0.09–0.36 s | 0.08 s |
| Calogero–Moser, λ = 3 | … + 6Σ r_ij⁻² | `B(P,R2)` | 15/15 | 3/3 | `3/2 N² − N` | 0.10–0.37 s | 0.07 s |
| coupled oscillators, D = 1 | Σ(−½Δ + ½x²) + ½Σ r_ij² | `B(P2,R2)` | 21/21 (N = 2…8) | 3/3 | `1/2 + 1/2 (N−1)√(N+1)` | 0.09–0.22 s | 0.04 s |
| coupled oscillators, D = 2 | same | `B(P2,R2)` | 21/21 | 3/3 | `1 + (N−1)√(N+1)` | 0.08–0.38 s | 0.05 s |
| coupled oscillators, D = 3 | same | `B(P2,R2)` | 21/21 | 3/3 | `3/2 + 3/2 (N−1)√(N+1)` | 0.10–0.51 s | 0.06 s |
| coupled oscillators, **every D** | same, Σ_{c=1}^{D} | (lifted form, rewritten) | — | proved ∀N ∀D | `D/2 (1 + (N−1)√(N+1))` | — | 0.02 s |
| Hooke's atom, ω = 1/2 | −½(Δ₁+Δ₂) + (r₁²+r₂²)/8 + 1/r₁₂ | `B(U(P),R2)`, VMC loss | 7/10 (N = 2) | n/a (N = 2 only) | `2` | 2.6–2.8 s | — |

The time per solve is FEX search + selection of the bound state + `finalize_many_body` (snap to exact constants, then the exact
residual check at the fitted N), as wall time with `RAYON_NUM_THREADS=8`, on an AMD Threadripper PRO 3955WX shared with other
users (1-minute load 7–10 during the final run, `scripts/run_all.sh`, 9.5 min in total). "Lifts proved ∀N" means that `lift_many_body` returned `exactly_verified`: the
weights and the energy were fitted to exact families in N (checked on more N than unknowns). The symbolic-N pair-sum verifier
then proved `Hψ/ψ − E ≡ 0` as an identity in N, and an independent concrete-N expansion proved it at N = 2, 3, 4.

**Conditions reported by the verifier** (#653), per lift:

| model | coincidence | boundary |
|---|---|---|
| Calogero–Moser λ = 3/2, 2, 3 | **proved**: ψ ~ \|x_i − x_j\|^λ with λ > 1, so ψ ∈ C¹ and Hψ = Eψ holds distributionally on ℝᴺ | **proved**: decay, ψ square-integrable |
| coupled oscillators (D = 1, 2, 3) | — (no singular pair factor) | **assumed**: the verifier does not prove negative-definiteness of a pair Gaussian for every N (true here, since both quadratic terms decay, but not proved) |
| Calogero–Sutherland, symbolic λ | assumed (stated: needs λ > 1) | **proved**: periodic with period L |
| Calogero–Sutherland, λ = 2 | **proved** | **proved** |

**Large N.**

| quantity | N = 10 | N = 100 | N = 1000 |
|---|---|---|---|
| Calogero–Moser λ = 2, proved E(N) = N² − N/2 | 95 | 9 950 | 999 500 |
| Calogero–Moser λ = 3, proved E(N) = 3/2 N² − N | 140 | 14 900 | 1 499 000 |
| coupled oscillators D = 3, proved E(N) | 3/2 + 27/2·√11 | 3/2 + 297/2·√101 | 3/2 + 2997/2·√1001 |
| float64 local energy of the λ = 2 closed form, max rel. deviation over 5 random configurations (numeric) | 1.5e-12 | 3.7e-13 | 7.8e-09 |
| same, λ = 3 (numeric) | 1.3e-13 | 2.0e-12 | 3.7e-05 |

FEX + exact finalize **directly at larger N** (λ = 2, seed 0, no lift). The default term cap of the exact check is 20 000
pieces (pieces = N³/2 + 2N² + N/2, so N ≤ 32). Above that it returns `unverified` (G4), so the cap is raised to 3×10⁶ here:

*Default target_loss = 10⁻²⁰:*

| N | target loss | skeleton | snapped constants (P weight, P offset, R2 weight, R2 offset; the skeleton sign applies to R2) | selected as physical | E proved at N | reference E₀ | pieces | exact check (s) | total (s) |
|---|---|---|---|---|---|---|---|---|---|
| 40 | 1e-20 | `(P[log] + R2[id])` | 2, 0, -1/2, 0 | True | 1580 | 1580.0 | 35220 | 3.9 | 10.232 |
| 80 | 1e-20 | `(P[log] + R2[id])` | -1, 0, -1/2, 0 | False | −3120 (**singular branch, not a bound state**) | 6360.0 | 268840 | 28.7 | 62.166 |

*target_loss scaled as 10⁻²⁰·(N/20)⁴:*

| N | target loss | skeleton | snapped constants (P weight, P offset, R2 weight, R2 offset; the skeleton sign applies to R2) | selected as physical | E proved at N | reference E₀ | pieces | exact check (s) | total (s) |
|---|---|---|---|---|---|---|---|---|---|
| 10 | 1e-20 | `(P[log] - R2[id])` | 2, 0, 1/2, 0 | True | 95 | 95.0 | 705 | 0.1 | 0.591 |
| 20 | 1e-20 | `(P[log] + R2[id])` | 2, 0, -1/2, 0 | True | 390 | 390.0 | 4810 | 0.5 | 1.982 |
| 40 | 2e-19 | `(P[log] + R2[id])` | 2, 0, -1/2, 0 | True | 1580 | 1580.0 | 35220 | 3.8 | 10.078 |
| 80 | 3e-18 | `(P[log] + R2[id])` | 2, 0, -1/2, 0 | True | 6360 | 6360.0 | 268840 | 30.0 | 73.166 |
| 120 | 1e-17 | `(P[log] - R2[id])` | 2, 0, 1/2, 0 | True | 14340 | 14340.0 | 892860 | 101.2 | 230.338 |

At N = 80 with the default tolerance, the singular branch λ = −1 (E = −3120, below the true E₀ = 6360) is returned, and finalize proves the eigen-equation for that non-normalisable function (G11). With the tolerance scaled with N, the selection sees all four exact branches (±3120, ±6360) and keeps the physical one.

For contrast, a tensor-grid method with 20 points per coordinate needs 20ᴺ grid values (10¹³⁰¹ at N = 1000). The VMC
estimates below have error bars of about 10⁻³ at N ≤ 4 with 8×10⁵ samples. The lifted result is an exact statement for all N.

### 2. Fermions

| claim | N | result | time |
|---|---|---|---|
| `∏_{i<j}(x_i − x_j) e^{−Σx²/2}` is antisymmetric | every N | **proved** (pair-product lemma) | < 0.01 s |
| same, Hψ = (N²/2)ψ for V = ½Σx² | every N | **proved** (`exactly_verified`; concrete N = 2, 3, 4 `proved_zero`) | 0.04 s |
| same with E = N²/2 + 1 (control) | every N | **refuted** (exact counterexamples at N = 2, 3, 4) | 0.04 s |
| Calogero Jastrow `∏|x_i − x_j|^λ` is symmetric | every N | **proved** | < 0.01 s |
| Slater det. of N lowest Hermite orbitals: closed form, antisymmetric, E = N²/2 | 2, 3, 4, 5, 6, 7, 8 | Vandermonde; **proved**; **proved** (E − ½ **refuted**) | verify 0.0, 0.0, 0.001, 0.003, 0.025, 0.26, 3.5 s |
| e₂(x)·Gaussian claimed antisymmetric (control) | 3 | **refuted**, with an exact rational witness point and swap (0, 1) | — |

**Fermion VMC** (#650 benchmark, unmodified, 2000 walkers; **statistical estimates, ± one-sigma blocked error; not bounds**):

| system | ansatz | VMC E | determinant alone | HF limit | exact | correlation recovered | time |
|---|---|---|---|---|---|---|---|
| 1-D trap N = 2, 3, 4, 6, 8 | Slater det. (exact eigenstate) | 2, 4.5, 8, 18, 32; Var E_L ≤ 3.1×10⁻²⁹ | — | — | N²/2 | — | 0.3–1.2 s |
| He | single-zeta 1s² (ζ = 27/16) × Padé–Jastrow | −2.87589 ± 0.00134 | −2.84830 ± 0.00213 | −2.86168 | −2.903724 | 34% | 5.3 s |
| Li | 1s²2s (Clementi–Raimondi ζ) × Padé–Jastrow | −7.44890 ± 0.00184 | −7.41273 ± 0.00509 | −7.432727 | −7.47806 | 36% | 8.4 s |
| Be | 1s²2s² × Padé–Jastrow | −14.59960 ± 0.00175 | −14.55436 ± 0.00236 | −14.573023 | −14.667356 | 28% | 12.5 s |

All three atoms are above the exact energy, as a variational estimate must be, and below the HF limit. Here
"correlation recovered" is `1 − (E − E_exact)/(E_HF − E_exact)`. The determinant alone is above the HF limit because the
orbitals are single-zeta. The evaluator costs 0.08–0.18 µs per point. The Padé parameter b is optimised by stochastic
reconfiguration (40 iterations).

### 3. Certified energy brackets for helium (exact reference −2.903724377, Pekeris 1959)

All rows are in the **exact tier** (closed-form integrals enclosed in Arb) with `rigorous = True`. Temple uses
ε₁ = −2.1653857 ≤ E₁, derived by Bazley's intermediate problem and certified by an exact rational inertia count (the true
2¹S level is −2.145974).

| trial | Temple lower | Rayleigh upper | width | contains −2.903724 |
|---|---|---|---|---|
| e^{−2(r₁+r₂)} | −4.63871 | −2.75 (= −11/4) | 1.89 | yes |
| e^{−27/16 (r₁+r₂)} | −4.16284 | −2.84765625 (= −729/256) | 1.32 | yes |
| Eckart open shell (109/50, 119/100) | −3.58194 | −2.87566 | 0.71 | yes |
| (1 + 3r₁₂/10) e^{−37/20 (r₁+r₂)} | −3.10034 | −2.88990 | 0.21 | yes |
| (1 + 7/25 r₁₂ + 3/25 (r₁−r₂)²) e^{−91/50 (r₁+r₂)} (best of a 240-point rational grid, by Rayleigh) | −2.97356 | **−2.902273** | 0.071 | yes |
| (1 + 31/100 r₁₂ + 3/25 (r₁−r₂)²) e^{−46/25 (r₁+r₂)} (best of a 343-point local grid, by Temple) | **−2.95745** | −2.90202 | **0.055** | yes |
| Cartesian Gaussian e^{−3/5 (r₁²+r₂²)} (Boys functions; Rayleigh only) | — | −2.27027 | — | yes |

Each row takes about 0.02 s. The two grid scans take 0.5 s and 7.6 s.

**Why the lower bound is loose.** Temple gives `E₀ ≥ ⟨H⟩ − σ²/(ε₁ − ⟨H⟩)`, with σ² = ⟨H²⟩ − ⟨H⟩². Two things make the
correction large for helium:

- The variance σ² of a 3-parameter trial is still about 0.04 Eh². The Kato cusps are not satisfied: the exponent is 46/25
  instead of Z = 2, and the r₁₂ coefficient is 0.31 instead of ½.
- The gap ε₁ − ⟨H⟩ ≈ 0.74 is small.

The upper bound is quadratic in the wave-function error, while Temple's correction is linear in the variance. The upper bound
is therefore already within 1.5×10⁻³ of the exact value while the lower bound is 0.054 below it. Tightening it needs
lower-variance trials (more Hylleraas terms, which the exact tier supports) or a better ε₁, which Bazley's method improves
with more projection functions. We did not try either today.

### 4. Hooke's atom, per seed

| seed | FEX skeleton | VMC energy during search (statistical) | finalize | exact E |
|---|---|---|---|---|
| 9, 0, 1, 2, 5, 7, 8 | `log(P[id]) + R2[id]` → `log(1 + r₁₂/2) − (r₁²+r₂²)/4` | 2.0 (zero variance) | **exactly_verified** | **2** |
| 3 | `sq(P[id]) + R2[id]` | 1.99779 ± 0.00101 | unverified | — |
| 4 | `exp(P[log]) + R2[id]` | 1.99976 ± 0.00067 | not attempted | — |
| 6 | `log(P[sq]) + R2[id]` | 1.99728 ± 0.00055 | not attempted | — |

The three failed seeds report short-run VMC energies **below** the exact ground-state energy 2, by up to 5σ. A variational
energy cannot be below E₀, so these error bars, from the short search-time runs (128 walkers × 30 steps), are underestimated.
They are useful for ranking candidates, not as estimates (G5). The rigorous module certifies the exact relative motion
independently: Rayleigh and Temple agree at 5/4 (zero variance; ε₁ from a harmonic comparison operator). The c.m. energy is
3/4, for a total of 2.

---

## Not shown / gaps

Details and reproducers are in [`GAPS.md`](GAPS.md).

- **G1. FEX cannot find Calogero–Sutherland.** The pooled pair leaf is `α Σ_{i<j} φ(r_ij) + β`, with one unary φ and no
  inner scale. So `λ Σ log|sin(π r_ij / L)|` is outside the search space (the D5 gap A1, now for pair leaves). The ∀N proof
  above uses a hand-supplied closed form.
- **G2. The independent concrete-N check of Sutherland gives up at N = 5 with a symbolic λ, and at N = 6 with λ = 2.** It
  returns `unknown` after about 5 s. It proves N = 5 at λ = 2 (23 s). The symbolic-N proof, which covers every N, is
  unaffected: it is a separate algorithm and runs in 0.6 s.
- **G3. `lift_many_body` lifts in N only.** The ∀D statement for the oscillators re-writes the lifted form with Σ_{c=1}^{D}
  by hand, in `exp2_oscillators_fex.py`. Calogero–Moser and Hooke are not lifted in D: Coulomb and r⁻² terms are not
  polynomial in the Gram invariants, which the symbolic-D mode requires.
- **G4. `finalize_many_body`'s exact check has a default cap of 20 000 grouped pieces** (N ≤ 32 for Calogero–Moser: N³/2 + 2N² + N/2 pieces).
  Above it, a correct fit is reported `unverified`, not proved, and not refuted. This is sound but easy to mistake for a
  failure. Raising `verify_max_terms` works (scale table), at a cost that grows like N³.
- **G5. Search-time VMC error bars are too small.** See the Hooke table: 3/10 seeds report energies 0.4–5σ below the exact
  ground state.
- **G6. No Lean certificates for many-body results.** The reflective kernel (#613/#618) does not cover symbolic-N pair sums
  or the energy-bound tiers yet.
- **G7. Hooke's atom only at ω = 1/2.** The other exactly solvable frequencies (Taut 1993) have polynomial relative parts of
  higher degree. These need `log(a + b r + c r²)`, which no depth-2 tree of single pooled leaves expresses. Hooke's atom is
  not exactly solvable for N ≥ 3, so there is nothing to lift.
- **G8. Temple bounds are loose** for realistic atoms (above). The validated-quadrature tier covers at most 3 Cartesian or 1
  radial dimension(s), and Coulomb `⟨H²⟩` in Cartesian coordinates is refused (`E-MB-200`). So the Li and Be results here are
  VMC only (statistical). There are no rigorous brackets for them.
- **G9. Ground-state property not proved** (see "What is not claimed").
- **G10. Normalisability of the oscillator ψ is reported `assumed`, not proved.** The decay check does not cover pair
  Gaussians.
- **G11. At N = 80 with the default `target_loss` (10⁻²⁰, absolute), FEX returns the singular λ → 1 − λ branch.** That gives
  E = −3120, below the true E₀ = 6360. The selection record flags it as not physical, but `finalize_many_body` still proves
  Hψ = Eψ for it (true off coincidences) and attaches no coincidence or boundary conditions at fixed N. A tolerance scaled
  with N fixes the run (scale table). Fixed-N results should carry the same conditions as the lift.
- **Not attempted today:** interaction-kernel learning, committors, XC functionals (see next steps), GPU runs, and
  comparisons against other neural many-body solvers.

---

## Methods

```mermaid
flowchart LR
  P["Problem.many_body(N, D,<br/>one_body=V₁(r), pair=V₂(r))<br/>log form: −½(Δv+|∇v|²)+V = E"] --> S
  S["FEX search over pooled leaves<br/>R, R2 (Σ_m φ(|x_m|)), P, P2 (Σ_{i<j} φ(r_ij))<br/>tabulated jets: O(N·D) per candidate"] --> B
  B["bound-state selection<br/>(sign-flipped refits; decay and<br/>non-singularity on samples: heuristic)"] --> F
  F["finalize_many_body<br/>snap (rationals, surds by LLL);<br/>exact residual at fitted N,<br/>grouped by particle support"] --> L
  L["lift_many_body<br/>exact families in N for weights and E<br/>→ Jastrow / pair-sum ψ(N)"] --> V
  V["verify_many_body<br/>body-form normal form over symbolic N<br/>(+ concrete N = 2,3,4; + conditions;<br/>+ symbolic D via Gram invariants)"]
```

- **Pooled leaves** (#615): one weight per leaf, shared by all particles or pairs, so every candidate is permutation
  invariant (and rotation invariant in D > 1) by construction.
- **Symbolic-N proofs** (#612, #653): every expression is reduced to sums over tuples of distinct particle labels
  ("body forms"). Differentiation and products are exact on body forms. Trigonometric summands go through `t = tan(κy/2)`.
  `exactly_verified` means every symmetrised summand is identically zero. A non-zero normal form is reported `unknown`, never
  as a refutation. Refutations come only from exact concrete-N counterexamples. For symbolic D, the residual is a polynomial
  in D of bounded degree, proved at enough concrete D (≥ the body count) to vanish identically.
- **Antisymmetry** (#614): structural lemmas for every N; exact identities or rigorous-ball witnesses at concrete N.
- **VMC** (#619, #650): Metropolis sampling of |ψ|², blocked error bars, SR optimisation. The Slater–Jastrow evaluator is
  compiled from exact orbital derivatives.
- **Bounds** (#617, #651): the Rayleigh quotient via the quadratic form (valid for cusped trials); Temple with a proved ε₁.
  Exact tier: closed-form Hylleraas integrals (ln 2, π², Li₂ for open shells), Boys functions for Gaussian × Coulomb, enclosed
  in Arb.

References: F. Calogero, J. Math. Phys. 12, 419 (1971); B. Sutherland, Phys. Rev. A 4, 2019 (1971); M. Moshinsky, Am. J.
Phys. 36, 52 (1968); S. Kais, D. Herschbach & R. Levine, J. Chem. Phys. 91, 7791 (1989); M. Taut, Phys. Rev. A 48, 3561
(1993); C. L. Pekeris, Phys. Rev. 115, 1216 (1959); N. W. Bazley, Phys. Rev. 120, 144 (1960); E. Clementi & D. L. Raimondi,
J. Chem. Phys. 38, 2686 (1963); Chakravorty et al., Phys. Rev. A 47, 3649 (1993). The energy formulas are re-derived by
Alkahest's proofs above. The literature values for He/Li/Be and the HF limits are taken from #650's benchmark, which cites
them.

---

## Future work (proposals; nothing here is done)

A natural progression: solvable models with symbolic-N proofs → interaction kernels → committors → VMC → XC functionals.

1. **Learn interaction kernels with proofs.** Given trajectories or energies of an N-body system with an unknown pair
   potential V₂(r), FEX can search V₂ over the same pooled leaves (the operator is linear in V₂). Alkahest then proves the
   identified Hamiltonian–eigenstate pair for every N, where one exists. A first target is to recover g/r² and g/sin² from
   synthetic data. This needs inner-scale pair leaves (G1), which is the same request as the multi-scale leaves noted in the root benchmark suite.
2. **Committors for small clusters** (LJ₇ in 2-D, then alanine dipeptide in collective variables). This builds on
   committor-FEX (SISC 2025): permutation-invariant pooled leaves give a committor ansatz invariant by construction. The
   variational committor and the boundary conditions run through the same exact-residual machinery. It is numeric (no closed
   form exists), so the deliverable is an accuracy/cost comparison, not proofs.
3. **VMC with symbolic structure at larger N.** Use FEX to propose Jastrow factors (pair leaves, Kato cusps enforced exactly)
   for electron gases or trapped fermions at N = 10–100, using the compiled Slater–Jastrow evaluator (57 k points/s at N = 70
   on 32 threads, per the #614 benchmark). Certify each closed-form ingredient symbolically and report the energies as
   statistical.
4. **Exchange–correlation functionals.** Use FEX over density invariants (ρ, |∇ρ|, τ) with exact constraints (uniform
   scaling, Lieb–Oxford, the correlation-energy sign) proved symbolically for every density in a class, fitted to the
   Hooke's-atom and helium data above. This is research-level; the verification side (proving constraints for symbolic
   parameters) is what Alkahest adds.
5. **Tighter certified lower bounds for realistic atoms.** Bring multi-term Hylleraas trials and better ε₁ (more Bazley
   projections) to bring the helium Temple bound within 10⁻³. Export exact-tier certificates to Lean (G6).

---

## Reproducing

```bash
# 1. Alkahest at the commits above
git -C <alkahest> fetch origin
git -C <alkahest> worktree add --detach /tmp/ak 902692390ec2c23f3e3ba2867e9488fcaeee99fc
for h in 40deda2ef8579544c5f043ddcacb047f16c35cd8 939e7be95290c618a44ae4e6b88f5051f1a69757 \
         9bc62eaf7cfe2349b4d55be48daae47006ea94fc 26182b2a974f2da7b1ff6d8e432fbb1797012590; do
  git -C /tmp/ak merge --no-edit $h        # one at a time, in this order (#649, #650, #651, #653); no conflicts
done
maturin build --release -m /tmp/ak/alkahest-py/Cargo.toml \
  --features "groebner egraph cranelift parallel system-gmp" -o wheels
pip install --no-deps --target site wheels/*.whl            # needs numpy installed for alkahest.fex
export PYTHONPATH=$PWD/site RAYON_NUM_THREADS=8

# 2. All experiments (each with a time limit; 9.5 minutes in total here, 7 of them the large-N Calogero runs), then the tables
scripts/run_all.sh /tmp/ak               # writes results/*.json, results/*.log, results/table.md

```

Files:

| path | what |
|---|---|
| `scripts/exp1_calogero_fex.py` | Calogero–Moser: FEX at N = 3…7 (λ = 3/2, 2, 3; 3 seeds), finalize, lift; float64 large-N check; FEX directly at N = 10…120 |
| `scripts/exp2_oscillators_fex.py` | coupled oscillators: FEX at N = 2…8 (D = 1, 2, 3; 3 seeds), lift; symbolic-D proofs (+ negative control, + D-dim Calogero-type model) |
| `scripts/exp3_hooke_fex.py` | Hooke's atom: FEX with the VMC loss (10 seeds), finalize; Rayleigh/Temple on the closed form |
| `scripts/exp4_sutherland.py` | Calogero–Sutherland: symbolic-N proof (symbolic λ, and λ = 2), control, concrete N = 5, 6 checks |
| `scripts/exp5_fermions_exact.py` | free fermions: ∀N antisymmetry + energy, concrete N = 2…8, refutation witness |
| `scripts/exp6_fermion_vmc.sh` | runs `benchmarks/fex/bench_fermion_vmc.py` (#650) unmodified |
| `scripts/exp7_helium_bounds.py` | helium Rayleigh/Temple brackets, Bazley ε₁, Hylleraas grid scans, Cartesian Boys-function bound |
| `scripts/run_all.sh`, `scripts/headline_table.py`, `scripts/common.py` | driver, table generator, helpers |
| `results/exp*.json`, `results/exp*.log` | every run (inputs, outputs, statuses, times, environment incl. load average) |
| `results/table.md` | all tables, generated from the JSON |
| `GAPS.md` | gaps and caveats with reproducers |
