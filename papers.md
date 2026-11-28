# What was taken from which paper

Every paper claim in this demo was read in the paper's **arXiv LaTeX source** (downloaded 2026-11-26 from
`arxiv.org/e-print/<id>`), not from an abstract or summary. Labels refer to that source.

| paper | arXiv | what we use | where in the source |
|---|---|---|---|
| Liang & Yang, *Finite Expression Method for Solving High-Dimensional PDEs* (JMLR style file) | 2206.10121 | problem statements (Poisson, conservation law, cubic NLS, eigen incl. quartic δ = 0.1); "errors of order 10⁻⁷ … single-float precision" (Poisson, conservation) and "errors of order 10⁻⁵" (NLS); training schedule (controller 1000 iterations × batch 10; pool K = 10; T₃ = 20 000 Adam fine-tune iterations); **no wall times** (checked v1, v2, v3 and the current source) | §5 "Estimated Solution Error"; §5.1 settings; eigen sections |
| Song, Cameron & Yang, *A Finite Expression Method for Solving High-Dimensional Committor Problems* | 2306.12268 | double well, d = 10, β⁻¹ = 0.2: FEX **E = 3.51×10⁻³** (NN 5.40×10⁻³), relative L²(μ); variational loss with x₁ uniform + Gaussian sampling; no wall times | `tab:doublewell_T_0.2`, eq. `eqn:modified_interior_loss` |
| Hardwick, Liang & Yang, *Solving High-Dimensional PIDEs: The Finite Expression Method* (FEX-PG) | 2410.00835 | eq. (32) = `eqn:3.9`, eq. (33) = `eqn:3.10` as printed; relative errors (`tab:err1`: 2.05e-7–9.05e-7 for eq. 32; `tab:3.10`: 6.97e-8–1.67e-7 for eq. 33); times `tab:time1` (752–958, no unit, A100 80G; TD-NN row equals Lu et al.'s seconds); "1.46×10⁻⁶ at 500 dimensions"; constants "as in [lu]" with μ = 1 | §4.3 |
| Lu, Guo, Yang & Zhu, *Temporal Difference Learning for High-Dimensional PIDEs with Jumps* (TD-NN) | 2307.02766 | source of both FEX-PG examples: the same `(2d−2)/d θ²`; μ = 0.1, σ₀² = 10⁻⁴; drift RHS `(ε/d)|x|²`; times in seconds on a V100; errors are relative errors of `Y₀` | §"High dimensional problems", `tab.highdim` |
| (multi-scale FEX) *Multi-Scale Finite Expression Method for PDEs with Oscillatory Solutions on Complex Domains* | 2510.22497 | Poisson–Boltzmann ex. 1 (Δu − u = f, u = Σcos 2xᵢ, unit ball, d = 100, "absolute relative error … order 10⁻⁶"); 2-D Poisson μ = 7π on a square with 3 holes (rel. L² 4.9×10⁻⁷) | §4.1, §4.2 |
| Liu & Yang, *Finite Expression Approximation of High-Dimensional PDEs Without the Curse of Dimensionality* (25 Sept 2026) | 2609.32229 | dictionary 𝒟₀, unit-cost model, the four existence theorems (semilinear heat via MLP; semilinear Kolmogorov, zero drift, Laplacian diffusion; diagonal Black–Scholes; half-space Laplace–Dirichlet), cost ≤ C d^a ε^(−b); conclusion's "constructive algorithms" direction | abstract, §2, §3, §4, §6, §7, conclusion |

Not used: venue/year claims beyond what the sources themselves show; anything read off a figure.
The reference implementation is github.com/LeungSamWai/Finite-expression-method (linked from 2206.10121's README), as
checked out by alkahest PR #582.
