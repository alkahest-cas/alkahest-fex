import Alkahest.Kernel

-- PDE: ((0 * -1) + (u_x0 * 1 * pi^1) + (u_x1 * -1) + (u_x2 * -1) + (u_x3 * -1) + (u_x4 * -1)) = 0 for u = (-1 * sin(((x0 * -1) + (x1 * (-1/4) * pi) + (x2 * (-1/4) * pi) + (x3 * (-1/4) * pi) + (x4 * (-1/4) * pi)))) at every point of ℝ^5
-- Certified by the Alkahest reflective kernel: `pde_sound` (proved in
-- `Alkahest.Kernel.Pde`) turns `checkPde u op n w = true` into the
-- statement; the Lean kernel evaluates the checker (`decide +kernel`).
noncomputable def fexU (x0 x1 x2 x3 x4 : ℝ) : ℝ :=
  (-Real.sin ((((((-(x0 : ℝ)) - (((x1 : ℝ) * Real.pi) / (4 : ℝ))) - (((x2 : ℝ) * Real.pi) / (4 : ℝ))) - (((x3 : ℝ) * Real.pi) / (4 : ℝ))) - (((x4 : ℝ) * Real.pi) / (4 : ℝ)))))

-- The statement unfolds `d` nested sums and list lookups: give the
-- elaborator room proportional to `d`.
set_option maxRecDepth 2512 in
set_option maxHeartbeats 2000000 in
open Alkahest.Kernel in
theorem fex_pde (x0 x1 x2 x3 x4 : ℝ) :
    ((((((0 : ℝ) + ((deriv (fun (y : ℝ) => fexU y x1 x2 x3 x4) x0 : ℝ) * Real.pi)) - (deriv (fun (y : ℝ) => fexU x0 y x2 x3 x4) x1 : ℝ)) - (deriv (fun (y : ℝ) => fexU x0 x1 y x3 x4) x2 : ℝ)) - (deriv (fun (y : ℝ) => fexU x0 x1 x2 y x4) x3 : ℝ)) - (deriv (fun (y : ℝ) => fexU x0 x1 x2 x3 y) x4 : ℝ)) = 0 :=
  pde_sound (u := (.neg (.app .sin (.sub (.sub (.sub (.sub (.neg (.var (nat_lit 0))) (.div (.mul (.var (nat_lit 1)) .pi) (.lit (nat_lit 4)))) (.div (.mul (.var (nat_lit 2)) .pi) (.lit (nat_lit 4)))) (.div (.mul (.var (nat_lit 3)) .pi) (.lit (nat_lit 4)))) (.div (.mul (.var (nat_lit 4)) .pi) (.lit (nat_lit 4)))))))
    (op := (.sub (.sub (.sub (.sub (.add .zero (.mul (.var (nat_lit 7)) .pi)) (.var (nat_lit 8))) (.var (nat_lit 9))) (.var (nat_lit 10))) (.var (nat_lit 11))))
    (n := 5)
    (w := ⟨[⟨(.var (nat_lit 0)), .zero⟩,
      ⟨(.var (nat_lit 1)), .zero⟩,
      ⟨.pi, .zero⟩,
      ⟨(.var (nat_lit 2)), .zero⟩,
      ⟨(.var (nat_lit 3)), .zero⟩,
      ⟨(.var (nat_lit 4)), .zero⟩,
      ⟨(.fn .cos), (.sub (.sub (.sub (.sub (.neg (.var (nat_lit 0))) (.div (.mul (.var (nat_lit 1)) .pi) (.lit (nat_lit 4)))) (.div (.mul (.var (nat_lit 2)) .pi) (.lit (nat_lit 4)))) (.div (.mul (.var (nat_lit 3)) .pi) (.lit (nat_lit 4)))) (.div (.mul (.var (nat_lit 4)) .pi) (.lit (nat_lit 4))))⟩],
      [],
      []⟩)
    (by decide +kernel) [x0, x1, x2, x3, x4] rfl
