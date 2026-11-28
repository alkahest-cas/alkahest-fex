import Alkahest.Kernel

-- PDE: ((lap_u * -1) + (u * (x0^2 + 0 + x1^2 + x2^2 + x3^2 + x4^2 + x5^2 + x6^2 + x7^2 + x8^2 + x9^2)) + (u * -1 * 10)) = 0 for u = exp(((x0^2 * (-1/2)) + (x1^2 * (-1/2)) + (x2^2 * (-1/2)) + (x3^2 * (-1/2)) + (x4^2 * (-1/2)) + (x5^2 * (-1/2)) + (x6^2 * (-1/2)) + (x7^2 * (-1/2)) + (x8^2 * (-1/2)) + (x9^2 * (-1/2)))) at every point of ℝ^10
-- Certified by the Alkahest reflective kernel: `pde_sound` (proved in
-- `Alkahest.Kernel.Pde`) turns `checkPde u op n w = true` into the
-- statement; the Lean kernel evaluates the checker (`decide +kernel`).
noncomputable def fexU (x0 x1 x2 x3 x4 x5 x6 x7 x8 x9 : ℝ) : ℝ :=
  Real.exp (((((((((((-(((x0 : ℝ) ^ (2 : ℕ)) / (2 : ℝ))) - (((x1 : ℝ) ^ (2 : ℕ)) / (2 : ℝ))) - (((x2 : ℝ) ^ (2 : ℕ)) / (2 : ℝ))) - (((x3 : ℝ) ^ (2 : ℕ)) / (2 : ℝ))) - (((x4 : ℝ) ^ (2 : ℕ)) / (2 : ℝ))) - (((x5 : ℝ) ^ (2 : ℕ)) / (2 : ℝ))) - (((x6 : ℝ) ^ (2 : ℕ)) / (2 : ℝ))) - (((x7 : ℝ) ^ (2 : ℕ)) / (2 : ℝ))) - (((x8 : ℝ) ^ (2 : ℕ)) / (2 : ℝ))) - (((x9 : ℝ) ^ (2 : ℕ)) / (2 : ℝ))))

-- The statement unfolds `d` nested sums and list lookups: give the
-- elaborator room proportional to `d`.
set_option maxRecDepth 4512 in
set_option maxHeartbeats 4000000 in
open Alkahest.Kernel in
theorem fex_pde (x0 x1 x2 x3 x4 x5 x6 x7 x8 x9 : ℝ) :
    (((-((((((((((((0 : ℝ) + deriv (deriv (fun (y : ℝ) => fexU y x1 x2 x3 x4 x5 x6 x7 x8 x9)) x0) + deriv (deriv (fun (y : ℝ) => fexU x0 y x2 x3 x4 x5 x6 x7 x8 x9)) x1) + deriv (deriv (fun (y : ℝ) => fexU x0 x1 y x3 x4 x5 x6 x7 x8 x9)) x2) + deriv (deriv (fun (y : ℝ) => fexU x0 x1 x2 y x4 x5 x6 x7 x8 x9)) x3) + deriv (deriv (fun (y : ℝ) => fexU x0 x1 x2 x3 y x5 x6 x7 x8 x9)) x4) + deriv (deriv (fun (y : ℝ) => fexU x0 x1 x2 x3 x4 y x6 x7 x8 x9)) x5) + deriv (deriv (fun (y : ℝ) => fexU x0 x1 x2 x3 x4 x5 y x7 x8 x9)) x6) + deriv (deriv (fun (y : ℝ) => fexU x0 x1 x2 x3 x4 x5 x6 y x8 x9)) x7) + deriv (deriv (fun (y : ℝ) => fexU x0 x1 x2 x3 x4 x5 x6 x7 y x9)) x8) + deriv (deriv (fun (y : ℝ) => fexU x0 x1 x2 x3 x4 x5 x6 x7 x8 y)) x9) : ℝ)) + ((fexU x0 x1 x2 x3 x4 x5 x6 x7 x8 x9 : ℝ) * ((((((((((((x0 : ℝ) ^ (2 : ℕ)) + (0 : ℝ)) + ((x1 : ℝ) ^ (2 : ℕ))) + ((x2 : ℝ) ^ (2 : ℕ))) + ((x3 : ℝ) ^ (2 : ℕ))) + ((x4 : ℝ) ^ (2 : ℕ))) + ((x5 : ℝ) ^ (2 : ℕ))) + ((x6 : ℝ) ^ (2 : ℕ))) + ((x7 : ℝ) ^ (2 : ℕ))) + ((x8 : ℝ) ^ (2 : ℕ))) + ((x9 : ℝ) ^ (2 : ℕ))))) - ((10 : ℝ) * (fexU x0 x1 x2 x3 x4 x5 x6 x7 x8 x9 : ℝ))) = 0 :=
  pde_sound (u := (.app .exp (.sub (.sub (.sub (.sub (.sub (.sub (.sub (.sub (.sub (.neg (.div (.pow (.var (nat_lit 0)) (nat_lit 2)) (.lit (nat_lit 2)))) (.div (.pow (.var (nat_lit 1)) (nat_lit 2)) (.lit (nat_lit 2)))) (.div (.pow (.var (nat_lit 2)) (nat_lit 2)) (.lit (nat_lit 2)))) (.div (.pow (.var (nat_lit 3)) (nat_lit 2)) (.lit (nat_lit 2)))) (.div (.pow (.var (nat_lit 4)) (nat_lit 2)) (.lit (nat_lit 2)))) (.div (.pow (.var (nat_lit 5)) (nat_lit 2)) (.lit (nat_lit 2)))) (.div (.pow (.var (nat_lit 6)) (nat_lit 2)) (.lit (nat_lit 2)))) (.div (.pow (.var (nat_lit 7)) (nat_lit 2)) (.lit (nat_lit 2)))) (.div (.pow (.var (nat_lit 8)) (nat_lit 2)) (.lit (nat_lit 2)))) (.div (.pow (.var (nat_lit 9)) (nat_lit 2)) (.lit (nat_lit 2))))))
    (op := (.sub (.add (.neg (.var (nat_lit 11))) (.mul (.var (nat_lit 10)) (.add (.add (.add (.add (.add (.add (.add (.add (.add (.add (.pow (.var (nat_lit 0)) (nat_lit 2)) .zero) (.pow (.var (nat_lit 1)) (nat_lit 2))) (.pow (.var (nat_lit 2)) (nat_lit 2))) (.pow (.var (nat_lit 3)) (nat_lit 2))) (.pow (.var (nat_lit 4)) (nat_lit 2))) (.pow (.var (nat_lit 5)) (nat_lit 2))) (.pow (.var (nat_lit 6)) (nat_lit 2))) (.pow (.var (nat_lit 7)) (nat_lit 2))) (.pow (.var (nat_lit 8)) (nat_lit 2))) (.pow (.var (nat_lit 9)) (nat_lit 2))))) (.mul (.lit (nat_lit 10)) (.var (nat_lit 10)))))
    (n := 10)
    (w := ⟨[⟨(.var (nat_lit 0)), .zero⟩,
      ⟨(.var (nat_lit 1)), .zero⟩,
      ⟨(.var (nat_lit 2)), .zero⟩,
      ⟨(.var (nat_lit 3)), .zero⟩,
      ⟨(.var (nat_lit 4)), .zero⟩,
      ⟨(.var (nat_lit 5)), .zero⟩,
      ⟨(.var (nat_lit 6)), .zero⟩,
      ⟨(.var (nat_lit 7)), .zero⟩,
      ⟨(.var (nat_lit 8)), .zero⟩,
      ⟨(.var (nat_lit 9)), .zero⟩,
      ⟨(.fn .exp), (.sub (.sub (.sub (.sub (.sub (.sub (.sub (.sub (.sub (.neg (.div (.pow (.var (nat_lit 0)) (nat_lit 2)) (.lit (nat_lit 2)))) (.div (.pow (.var (nat_lit 1)) (nat_lit 2)) (.lit (nat_lit 2)))) (.div (.pow (.var (nat_lit 2)) (nat_lit 2)) (.lit (nat_lit 2)))) (.div (.pow (.var (nat_lit 3)) (nat_lit 2)) (.lit (nat_lit 2)))) (.div (.pow (.var (nat_lit 4)) (nat_lit 2)) (.lit (nat_lit 2)))) (.div (.pow (.var (nat_lit 5)) (nat_lit 2)) (.lit (nat_lit 2)))) (.div (.pow (.var (nat_lit 6)) (nat_lit 2)) (.lit (nat_lit 2)))) (.div (.pow (.var (nat_lit 7)) (nat_lit 2)) (.lit (nat_lit 2)))) (.div (.pow (.var (nat_lit 8)) (nat_lit 2)) (.lit (nat_lit 2)))) (.div (.pow (.var (nat_lit 9)) (nat_lit 2)) (.lit (nat_lit 2))))⟩],
      [],
      []⟩)
    (by decide +kernel) [x0, x1, x2, x3, x4, x5, x6, x7, x8, x9] rfl
