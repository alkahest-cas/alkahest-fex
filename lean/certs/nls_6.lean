import Alkahest.Kernel

-- PDE: ((lap_u * -1) + u^3 + (0 * -1) + (u * (((0 + sin(x0)^2 + sin(x1)^2 + sin(x2)^2 + sin(x3)^2 + sin(x4)^2 + sin(x5)^2) * 36^-1) + ((cos(x0) + 0 + cos(x1) + cos(x2) + cos(x3) + cos(x4) + cos(x5)) * -1 * 6^-1) + (-1 * 9^-1 * exp(((cos(x0) + 0 + cos(x1) + cos(x2) + cos(x3) + cos(x4) + cos(x5)) * (1/3))))))) = 0 for u = (1/3 * exp(((cos(x0) * (1/6)) + (cos(x1) * (1/6)) + (cos(x2) * (1/6)) + (cos(x3) * (1/6)) + (cos(x4) * (1/6)) + (cos(x5) * (1/6))))) at every point of ℝ^6
-- Certified by the Alkahest reflective kernel: `pde_sound` (proved in
-- `Alkahest.Kernel.Pde`) turns `checkPde u op n w = true` into the
-- statement; the Lean kernel evaluates the checker (`decide +kernel`).
noncomputable def fexU (x0 x1 x2 x3 x4 x5 : ℝ) : ℝ :=
  (Real.exp (((((((Real.cos ((x0 : ℝ)) / (6 : ℝ)) + (Real.cos ((x1 : ℝ)) / (6 : ℝ))) + (Real.cos ((x2 : ℝ)) / (6 : ℝ))) + (Real.cos ((x3 : ℝ)) / (6 : ℝ))) + (Real.cos ((x4 : ℝ)) / (6 : ℝ))) + (Real.cos ((x5 : ℝ)) / (6 : ℝ)))) / (3 : ℝ))

-- The statement unfolds `d` nested sums and list lookups: give the
-- elaborator room proportional to `d`.
set_option maxRecDepth 2912 in
set_option maxHeartbeats 2400000 in
open Alkahest.Kernel in
theorem fex_pde (x0 x1 x2 x3 x4 x5 : ℝ) :
    ((((-((((((((0 : ℝ) + deriv (deriv (fun (y : ℝ) => fexU y x1 x2 x3 x4 x5)) x0) + deriv (deriv (fun (y : ℝ) => fexU x0 y x2 x3 x4 x5)) x1) + deriv (deriv (fun (y : ℝ) => fexU x0 x1 y x3 x4 x5)) x2) + deriv (deriv (fun (y : ℝ) => fexU x0 x1 x2 y x4 x5)) x3) + deriv (deriv (fun (y : ℝ) => fexU x0 x1 x2 x3 y x5)) x4) + deriv (deriv (fun (y : ℝ) => fexU x0 x1 x2 x3 x4 y)) x5) : ℝ)) + ((fexU x0 x1 x2 x3 x4 x5 : ℝ) ^ (3 : ℕ))) + (0 : ℝ)) + ((fexU x0 x1 x2 x3 x4 x5 : ℝ) * ((((((((((0 : ℝ) + (Real.sin ((x0 : ℝ)) ^ (2 : ℕ))) + (Real.sin ((x1 : ℝ)) ^ (2 : ℕ))) + (Real.sin ((x2 : ℝ)) ^ (2 : ℕ))) + (Real.sin ((x3 : ℝ)) ^ (2 : ℕ))) + (Real.sin ((x4 : ℝ)) ^ (2 : ℕ))) + (Real.sin ((x5 : ℝ)) ^ (2 : ℕ))) / (36 : ℝ)) - (((((((Real.cos ((x0 : ℝ)) + (0 : ℝ)) + Real.cos ((x1 : ℝ))) + Real.cos ((x2 : ℝ))) + Real.cos ((x3 : ℝ))) + Real.cos ((x4 : ℝ))) + Real.cos ((x5 : ℝ))) / (6 : ℝ))) - (Real.exp ((((((((Real.cos ((x0 : ℝ)) + (0 : ℝ)) + Real.cos ((x1 : ℝ))) + Real.cos ((x2 : ℝ))) + Real.cos ((x3 : ℝ))) + Real.cos ((x4 : ℝ))) + Real.cos ((x5 : ℝ))) / (3 : ℝ))) / (9 : ℝ))))) = 0 :=
  pde_sound (u := (.div (.app .exp (.add (.add (.add (.add (.add (.div (.app .cos (.var (nat_lit 0))) (.lit (nat_lit 6))) (.div (.app .cos (.var (nat_lit 1))) (.lit (nat_lit 6)))) (.div (.app .cos (.var (nat_lit 2))) (.lit (nat_lit 6)))) (.div (.app .cos (.var (nat_lit 3))) (.lit (nat_lit 6)))) (.div (.app .cos (.var (nat_lit 4))) (.lit (nat_lit 6)))) (.div (.app .cos (.var (nat_lit 5))) (.lit (nat_lit 6))))) (.lit (nat_lit 3))))
    (op := (.add (.add (.add (.neg (.var (nat_lit 7))) (.pow (.var (nat_lit 6)) (nat_lit 3))) .zero) (.mul (.var (nat_lit 6)) (.sub (.sub (.div (.add (.add (.add (.add (.add (.add .zero (.pow (.app .sin (.var (nat_lit 0))) (nat_lit 2))) (.pow (.app .sin (.var (nat_lit 1))) (nat_lit 2))) (.pow (.app .sin (.var (nat_lit 2))) (nat_lit 2))) (.pow (.app .sin (.var (nat_lit 3))) (nat_lit 2))) (.pow (.app .sin (.var (nat_lit 4))) (nat_lit 2))) (.pow (.app .sin (.var (nat_lit 5))) (nat_lit 2))) (.lit (nat_lit 36))) (.div (.add (.add (.add (.add (.add (.add (.app .cos (.var (nat_lit 0))) .zero) (.app .cos (.var (nat_lit 1)))) (.app .cos (.var (nat_lit 2)))) (.app .cos (.var (nat_lit 3)))) (.app .cos (.var (nat_lit 4)))) (.app .cos (.var (nat_lit 5)))) (.lit (nat_lit 6)))) (.div (.app .exp (.div (.add (.add (.add (.add (.add (.add (.app .cos (.var (nat_lit 0))) .zero) (.app .cos (.var (nat_lit 1)))) (.app .cos (.var (nat_lit 2)))) (.app .cos (.var (nat_lit 3)))) (.app .cos (.var (nat_lit 4)))) (.app .cos (.var (nat_lit 5)))) (.lit (nat_lit 3)))) (.lit (nat_lit 9)))))))
    (n := 6)
    (w := ⟨[⟨(.var (nat_lit 0)), .zero⟩,
      ⟨(.fn .cos), (.var (nat_lit 0))⟩,
      ⟨(.var (nat_lit 1)), .zero⟩,
      ⟨(.fn .cos), (.var (nat_lit 1))⟩,
      ⟨(.var (nat_lit 2)), .zero⟩,
      ⟨(.fn .cos), (.var (nat_lit 2))⟩,
      ⟨(.var (nat_lit 3)), .zero⟩,
      ⟨(.fn .cos), (.var (nat_lit 3))⟩,
      ⟨(.var (nat_lit 4)), .zero⟩,
      ⟨(.fn .cos), (.var (nat_lit 4))⟩,
      ⟨(.var (nat_lit 5)), .zero⟩,
      ⟨(.fn .cos), (.var (nat_lit 5))⟩,
      ⟨(.fn .exp), (.add (.add (.add (.add (.add (.div (.app .cos (.var (nat_lit 0))) (.lit (nat_lit 6))) (.div (.app .cos (.var (nat_lit 1))) (.lit (nat_lit 6)))) (.div (.app .cos (.var (nat_lit 2))) (.lit (nat_lit 6)))) (.div (.app .cos (.var (nat_lit 3))) (.lit (nat_lit 6)))) (.div (.app .cos (.var (nat_lit 4))) (.lit (nat_lit 6)))) (.div (.app .cos (.var (nat_lit 5))) (.lit (nat_lit 6))))⟩,
      ⟨(.fn .sin), (.var (nat_lit 0))⟩,
      ⟨(.fn .sin), (.var (nat_lit 1))⟩,
      ⟨(.fn .sin), (.var (nat_lit 2))⟩,
      ⟨(.fn .sin), (.var (nat_lit 3))⟩,
      ⟨(.fn .sin), (.var (nat_lit 4))⟩,
      ⟨(.fn .sin), (.var (nat_lit 5))⟩,
      ⟨(.fn .exp), (.div (.add (.add (.add (.add (.add (.add (.app .cos (.var (nat_lit 0))) .zero) (.app .cos (.var (nat_lit 1)))) (.app .cos (.var (nat_lit 2)))) (.app .cos (.var (nat_lit 3)))) (.app .cos (.var (nat_lit 4)))) (.app .cos (.var (nat_lit 5)))) (.lit (nat_lit 3)))⟩],
      [(.expAdd (.add (.add (.add (.add (.add (.mul (.div .one (.lit (nat_lit 6))) (.app .cos (.var (nat_lit 0)))) (.mul (.div .one (.lit (nat_lit 6))) (.app .cos (.var (nat_lit 1))))) (.mul (.div .one (.lit (nat_lit 6))) (.app .cos (.var (nat_lit 2))))) (.mul (.div .one (.lit (nat_lit 6))) (.app .cos (.var (nat_lit 3))))) (.mul (.div .one (.lit (nat_lit 6))) (.app .cos (.var (nat_lit 4))))) (.mul (.div .one (.lit (nat_lit 6))) (.app .cos (.var (nat_lit 5))))) (.add (.add (.add (.add (.add (.mul (.div .one (.lit (nat_lit 6))) (.app .cos (.var (nat_lit 0)))) (.mul (.div .one (.lit (nat_lit 6))) (.app .cos (.var (nat_lit 1))))) (.mul (.div .one (.lit (nat_lit 6))) (.app .cos (.var (nat_lit 2))))) (.mul (.div .one (.lit (nat_lit 6))) (.app .cos (.var (nat_lit 3))))) (.mul (.div .one (.lit (nat_lit 6))) (.app .cos (.var (nat_lit 4))))) (.mul (.div .one (.lit (nat_lit 6))) (.app .cos (.var (nat_lit 5))))))],
      [[([(nat_lit 12, nat_lit 1)], Int.negSucc (nat_lit 0), nat_lit 27)]]⟩)
    (by decide +kernel) [x0, x1, x2, x3, x4, x5] rfl
