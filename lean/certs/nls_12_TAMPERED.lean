-- TAMPERED (negative control): 1/9 -> 1/8 in the theorem statement. Must fail.
import Alkahest.Kernel

-- PDE: ((lap_u * -1) + u^3 + (0 * -1) + (u * (((0 + sin(x0)^2 + sin(x1)^2 + sin(x2)^2 + sin(x3)^2 + sin(x4)^2 + sin(x5)^2 + sin(x6)^2 + sin(x7)^2 + sin(x8)^2 + sin(x9)^2 + sin(x10)^2 + sin(x11)^2) * 144^-1) + ((cos(x0) + 0 + cos(x1) + cos(x2) + cos(x3) + cos(x4) + cos(x5) + cos(x6) + cos(x7) + cos(x8) + cos(x9) + cos(x10) + cos(x11)) * -1 * 12^-1) + (-1 * 9^-1 * exp(((cos(x0) + 0 + cos(x1) + cos(x2) + cos(x3) + cos(x4) + cos(x5) + cos(x6) + cos(x7) + cos(x8) + cos(x9) + cos(x10) + cos(x11)) * (1/6))))))) = 0 for u = (3^-1 * exp((0 + (cos(x0) * (1/12)) + (cos(x1) * (1/12)) + (cos(x2) * (1/12)) + (cos(x3) * (1/12)) + (cos(x4) * (1/12)) + (cos(x5) * (1/12)) + (cos(x6) * (1/12)) + (cos(x7) * (1/12)) + (cos(x8) * (1/12)) + (cos(x9) * (1/12)) + (cos(x10) * (1/12)) + (cos(x11) * (1/12))))) at every point of ℝ^12
-- Certified by the Alkahest reflective kernel: `pde_sound` (proved in
-- `Alkahest.Kernel.Pde`) turns `checkPde u op n w = true` into the
-- statement; the Lean kernel evaluates the checker (`decide +kernel`).
noncomputable def fexU (x0 x1 x2 x3 x4 x5 x6 x7 x8 x9 x10 x11 : ℝ) : ℝ :=
  (Real.exp ((((((((((((((0 : ℝ) + (Real.cos ((x0 : ℝ)) / (12 : ℝ))) + (Real.cos ((x1 : ℝ)) / (12 : ℝ))) + (Real.cos ((x2 : ℝ)) / (12 : ℝ))) + (Real.cos ((x3 : ℝ)) / (12 : ℝ))) + (Real.cos ((x4 : ℝ)) / (12 : ℝ))) + (Real.cos ((x5 : ℝ)) / (12 : ℝ))) + (Real.cos ((x6 : ℝ)) / (12 : ℝ))) + (Real.cos ((x7 : ℝ)) / (12 : ℝ))) + (Real.cos ((x8 : ℝ)) / (12 : ℝ))) + (Real.cos ((x9 : ℝ)) / (12 : ℝ))) + (Real.cos ((x10 : ℝ)) / (12 : ℝ))) + (Real.cos ((x11 : ℝ)) / (12 : ℝ)))) / (3 : ℝ))

-- The statement unfolds `d` nested sums and list lookups: give the
-- elaborator room proportional to `d`.
set_option maxRecDepth 5312 in
set_option maxHeartbeats 4800000 in
open Alkahest.Kernel in
theorem fex_pde (x0 x1 x2 x3 x4 x5 x6 x7 x8 x9 x10 x11 : ℝ) :
    ((((-((((((((((((((0 : ℝ) + deriv (deriv (fun (y : ℝ) => fexU y x1 x2 x3 x4 x5 x6 x7 x8 x9 x10 x11)) x0) + deriv (deriv (fun (y : ℝ) => fexU x0 y x2 x3 x4 x5 x6 x7 x8 x9 x10 x11)) x1) + deriv (deriv (fun (y : ℝ) => fexU x0 x1 y x3 x4 x5 x6 x7 x8 x9 x10 x11)) x2) + deriv (deriv (fun (y : ℝ) => fexU x0 x1 x2 y x4 x5 x6 x7 x8 x9 x10 x11)) x3) + deriv (deriv (fun (y : ℝ) => fexU x0 x1 x2 x3 y x5 x6 x7 x8 x9 x10 x11)) x4) + deriv (deriv (fun (y : ℝ) => fexU x0 x1 x2 x3 x4 y x6 x7 x8 x9 x10 x11)) x5) + deriv (deriv (fun (y : ℝ) => fexU x0 x1 x2 x3 x4 x5 y x7 x8 x9 x10 x11)) x6) + deriv (deriv (fun (y : ℝ) => fexU x0 x1 x2 x3 x4 x5 x6 y x8 x9 x10 x11)) x7) + deriv (deriv (fun (y : ℝ) => fexU x0 x1 x2 x3 x4 x5 x6 x7 y x9 x10 x11)) x8) + deriv (deriv (fun (y : ℝ) => fexU x0 x1 x2 x3 x4 x5 x6 x7 x8 y x10 x11)) x9) + deriv (deriv (fun (y : ℝ) => fexU x0 x1 x2 x3 x4 x5 x6 x7 x8 x9 y x11)) x10) + deriv (deriv (fun (y : ℝ) => fexU x0 x1 x2 x3 x4 x5 x6 x7 x8 x9 x10 y)) x11) : ℝ)) + ((fexU x0 x1 x2 x3 x4 x5 x6 x7 x8 x9 x10 x11 : ℝ) ^ (3 : ℕ))) + (0 : ℝ)) + ((fexU x0 x1 x2 x3 x4 x5 x6 x7 x8 x9 x10 x11 : ℝ) * ((((((((((((((((0 : ℝ) + (Real.sin ((x0 : ℝ)) ^ (2 : ℕ))) + (Real.sin ((x1 : ℝ)) ^ (2 : ℕ))) + (Real.sin ((x2 : ℝ)) ^ (2 : ℕ))) + (Real.sin ((x3 : ℝ)) ^ (2 : ℕ))) + (Real.sin ((x4 : ℝ)) ^ (2 : ℕ))) + (Real.sin ((x5 : ℝ)) ^ (2 : ℕ))) + (Real.sin ((x6 : ℝ)) ^ (2 : ℕ))) + (Real.sin ((x7 : ℝ)) ^ (2 : ℕ))) + (Real.sin ((x8 : ℝ)) ^ (2 : ℕ))) + (Real.sin ((x9 : ℝ)) ^ (2 : ℕ))) + (Real.sin ((x10 : ℝ)) ^ (2 : ℕ))) + (Real.sin ((x11 : ℝ)) ^ (2 : ℕ))) / (144 : ℝ)) - (((((((((((((Real.cos ((x0 : ℝ)) + (0 : ℝ)) + Real.cos ((x1 : ℝ))) + Real.cos ((x2 : ℝ))) + Real.cos ((x3 : ℝ))) + Real.cos ((x4 : ℝ))) + Real.cos ((x5 : ℝ))) + Real.cos ((x6 : ℝ))) + Real.cos ((x7 : ℝ))) + Real.cos ((x8 : ℝ))) + Real.cos ((x9 : ℝ))) + Real.cos ((x10 : ℝ))) + Real.cos ((x11 : ℝ))) / (12 : ℝ))) - (Real.exp ((((((((((((((Real.cos ((x0 : ℝ)) + (0 : ℝ)) + Real.cos ((x1 : ℝ))) + Real.cos ((x2 : ℝ))) + Real.cos ((x3 : ℝ))) + Real.cos ((x4 : ℝ))) + Real.cos ((x5 : ℝ))) + Real.cos ((x6 : ℝ))) + Real.cos ((x7 : ℝ))) + Real.cos ((x8 : ℝ))) + Real.cos ((x9 : ℝ))) + Real.cos ((x10 : ℝ))) + Real.cos ((x11 : ℝ))) / (6 : ℝ))) / (8 : ℝ))))) = 0 :=
  pde_sound (u := (.div (.app .exp (.add (.add (.add (.add (.add (.add (.add (.add (.add (.add (.add (.add .zero (.div (.app .cos (.var (nat_lit 0))) (.lit (nat_lit 12)))) (.div (.app .cos (.var (nat_lit 1))) (.lit (nat_lit 12)))) (.div (.app .cos (.var (nat_lit 2))) (.lit (nat_lit 12)))) (.div (.app .cos (.var (nat_lit 3))) (.lit (nat_lit 12)))) (.div (.app .cos (.var (nat_lit 4))) (.lit (nat_lit 12)))) (.div (.app .cos (.var (nat_lit 5))) (.lit (nat_lit 12)))) (.div (.app .cos (.var (nat_lit 6))) (.lit (nat_lit 12)))) (.div (.app .cos (.var (nat_lit 7))) (.lit (nat_lit 12)))) (.div (.app .cos (.var (nat_lit 8))) (.lit (nat_lit 12)))) (.div (.app .cos (.var (nat_lit 9))) (.lit (nat_lit 12)))) (.div (.app .cos (.var (nat_lit 10))) (.lit (nat_lit 12)))) (.div (.app .cos (.var (nat_lit 11))) (.lit (nat_lit 12))))) (.lit (nat_lit 3))))
    (op := (.add (.add (.add (.neg (.var (nat_lit 13))) (.pow (.var (nat_lit 12)) (nat_lit 3))) .zero) (.mul (.var (nat_lit 12)) (.sub (.sub (.div (.add (.add (.add (.add (.add (.add (.add (.add (.add (.add (.add (.add .zero (.pow (.app .sin (.var (nat_lit 0))) (nat_lit 2))) (.pow (.app .sin (.var (nat_lit 1))) (nat_lit 2))) (.pow (.app .sin (.var (nat_lit 2))) (nat_lit 2))) (.pow (.app .sin (.var (nat_lit 3))) (nat_lit 2))) (.pow (.app .sin (.var (nat_lit 4))) (nat_lit 2))) (.pow (.app .sin (.var (nat_lit 5))) (nat_lit 2))) (.pow (.app .sin (.var (nat_lit 6))) (nat_lit 2))) (.pow (.app .sin (.var (nat_lit 7))) (nat_lit 2))) (.pow (.app .sin (.var (nat_lit 8))) (nat_lit 2))) (.pow (.app .sin (.var (nat_lit 9))) (nat_lit 2))) (.pow (.app .sin (.var (nat_lit 10))) (nat_lit 2))) (.pow (.app .sin (.var (nat_lit 11))) (nat_lit 2))) (.lit (nat_lit 144))) (.div (.add (.add (.add (.add (.add (.add (.add (.add (.add (.add (.add (.add (.app .cos (.var (nat_lit 0))) .zero) (.app .cos (.var (nat_lit 1)))) (.app .cos (.var (nat_lit 2)))) (.app .cos (.var (nat_lit 3)))) (.app .cos (.var (nat_lit 4)))) (.app .cos (.var (nat_lit 5)))) (.app .cos (.var (nat_lit 6)))) (.app .cos (.var (nat_lit 7)))) (.app .cos (.var (nat_lit 8)))) (.app .cos (.var (nat_lit 9)))) (.app .cos (.var (nat_lit 10)))) (.app .cos (.var (nat_lit 11)))) (.lit (nat_lit 12)))) (.div (.app .exp (.div (.add (.add (.add (.add (.add (.add (.add (.add (.add (.add (.add (.add (.app .cos (.var (nat_lit 0))) .zero) (.app .cos (.var (nat_lit 1)))) (.app .cos (.var (nat_lit 2)))) (.app .cos (.var (nat_lit 3)))) (.app .cos (.var (nat_lit 4)))) (.app .cos (.var (nat_lit 5)))) (.app .cos (.var (nat_lit 6)))) (.app .cos (.var (nat_lit 7)))) (.app .cos (.var (nat_lit 8)))) (.app .cos (.var (nat_lit 9)))) (.app .cos (.var (nat_lit 10)))) (.app .cos (.var (nat_lit 11)))) (.lit (nat_lit 6)))) (.lit (nat_lit 9)))))))
    (n := 12)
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
      ⟨(.var (nat_lit 6)), .zero⟩,
      ⟨(.fn .cos), (.var (nat_lit 6))⟩,
      ⟨(.var (nat_lit 7)), .zero⟩,
      ⟨(.fn .cos), (.var (nat_lit 7))⟩,
      ⟨(.var (nat_lit 8)), .zero⟩,
      ⟨(.fn .cos), (.var (nat_lit 8))⟩,
      ⟨(.var (nat_lit 9)), .zero⟩,
      ⟨(.fn .cos), (.var (nat_lit 9))⟩,
      ⟨(.var (nat_lit 10)), .zero⟩,
      ⟨(.fn .cos), (.var (nat_lit 10))⟩,
      ⟨(.var (nat_lit 11)), .zero⟩,
      ⟨(.fn .cos), (.var (nat_lit 11))⟩,
      ⟨(.fn .exp), (.add (.add (.add (.add (.add (.add (.add (.add (.add (.add (.add (.add .zero (.div (.app .cos (.var (nat_lit 0))) (.lit (nat_lit 12)))) (.div (.app .cos (.var (nat_lit 1))) (.lit (nat_lit 12)))) (.div (.app .cos (.var (nat_lit 2))) (.lit (nat_lit 12)))) (.div (.app .cos (.var (nat_lit 3))) (.lit (nat_lit 12)))) (.div (.app .cos (.var (nat_lit 4))) (.lit (nat_lit 12)))) (.div (.app .cos (.var (nat_lit 5))) (.lit (nat_lit 12)))) (.div (.app .cos (.var (nat_lit 6))) (.lit (nat_lit 12)))) (.div (.app .cos (.var (nat_lit 7))) (.lit (nat_lit 12)))) (.div (.app .cos (.var (nat_lit 8))) (.lit (nat_lit 12)))) (.div (.app .cos (.var (nat_lit 9))) (.lit (nat_lit 12)))) (.div (.app .cos (.var (nat_lit 10))) (.lit (nat_lit 12)))) (.div (.app .cos (.var (nat_lit 11))) (.lit (nat_lit 12))))⟩,
      ⟨(.fn .sin), (.var (nat_lit 0))⟩,
      ⟨(.fn .sin), (.var (nat_lit 1))⟩,
      ⟨(.fn .sin), (.var (nat_lit 2))⟩,
      ⟨(.fn .sin), (.var (nat_lit 3))⟩,
      ⟨(.fn .sin), (.var (nat_lit 4))⟩,
      ⟨(.fn .sin), (.var (nat_lit 5))⟩,
      ⟨(.fn .sin), (.var (nat_lit 6))⟩,
      ⟨(.fn .sin), (.var (nat_lit 7))⟩,
      ⟨(.fn .sin), (.var (nat_lit 8))⟩,
      ⟨(.fn .sin), (.var (nat_lit 9))⟩,
      ⟨(.fn .sin), (.var (nat_lit 10))⟩,
      ⟨(.fn .sin), (.var (nat_lit 11))⟩,
      ⟨(.fn .exp), (.div (.add (.add (.add (.add (.add (.add (.add (.add (.add (.add (.add (.add (.app .cos (.var (nat_lit 0))) .zero) (.app .cos (.var (nat_lit 1)))) (.app .cos (.var (nat_lit 2)))) (.app .cos (.var (nat_lit 3)))) (.app .cos (.var (nat_lit 4)))) (.app .cos (.var (nat_lit 5)))) (.app .cos (.var (nat_lit 6)))) (.app .cos (.var (nat_lit 7)))) (.app .cos (.var (nat_lit 8)))) (.app .cos (.var (nat_lit 9)))) (.app .cos (.var (nat_lit 10)))) (.app .cos (.var (nat_lit 11)))) (.lit (nat_lit 6)))⟩],
      [(.expAdd (.add (.add (.add (.add (.add (.add (.add (.add (.add (.add (.add (.mul (.div .one (.lit (nat_lit 12))) (.app .cos (.var (nat_lit 0)))) (.mul (.div .one (.lit (nat_lit 12))) (.app .cos (.var (nat_lit 1))))) (.mul (.div .one (.lit (nat_lit 12))) (.app .cos (.var (nat_lit 2))))) (.mul (.div .one (.lit (nat_lit 12))) (.app .cos (.var (nat_lit 3))))) (.mul (.div .one (.lit (nat_lit 12))) (.app .cos (.var (nat_lit 4))))) (.mul (.div .one (.lit (nat_lit 12))) (.app .cos (.var (nat_lit 5))))) (.mul (.div .one (.lit (nat_lit 12))) (.app .cos (.var (nat_lit 6))))) (.mul (.div .one (.lit (nat_lit 12))) (.app .cos (.var (nat_lit 7))))) (.mul (.div .one (.lit (nat_lit 12))) (.app .cos (.var (nat_lit 8))))) (.mul (.div .one (.lit (nat_lit 12))) (.app .cos (.var (nat_lit 9))))) (.mul (.div .one (.lit (nat_lit 12))) (.app .cos (.var (nat_lit 10))))) (.mul (.div .one (.lit (nat_lit 12))) (.app .cos (.var (nat_lit 11))))) (.add (.add (.add (.add (.add (.add (.add (.add (.add (.add (.add (.mul (.div .one (.lit (nat_lit 12))) (.app .cos (.var (nat_lit 0)))) (.mul (.div .one (.lit (nat_lit 12))) (.app .cos (.var (nat_lit 1))))) (.mul (.div .one (.lit (nat_lit 12))) (.app .cos (.var (nat_lit 2))))) (.mul (.div .one (.lit (nat_lit 12))) (.app .cos (.var (nat_lit 3))))) (.mul (.div .one (.lit (nat_lit 12))) (.app .cos (.var (nat_lit 4))))) (.mul (.div .one (.lit (nat_lit 12))) (.app .cos (.var (nat_lit 5))))) (.mul (.div .one (.lit (nat_lit 12))) (.app .cos (.var (nat_lit 6))))) (.mul (.div .one (.lit (nat_lit 12))) (.app .cos (.var (nat_lit 7))))) (.mul (.div .one (.lit (nat_lit 12))) (.app .cos (.var (nat_lit 8))))) (.mul (.div .one (.lit (nat_lit 12))) (.app .cos (.var (nat_lit 9))))) (.mul (.div .one (.lit (nat_lit 12))) (.app .cos (.var (nat_lit 10))))) (.mul (.div .one (.lit (nat_lit 12))) (.app .cos (.var (nat_lit 11))))))],
      [[([(nat_lit 24, nat_lit 1)], Int.negSucc (nat_lit 0), nat_lit 27)]]⟩)
    (by decide +kernel) [x0, x1, x2, x3, x4, x5, x6, x7, x8, x9, x10, x11] rfl
