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
