"""Head-to-head table for README.md, from results/suite.json + lean/check_results.jsonl.

Paper columns are typed in from the papers' arXiv sources (see papers.md); every
Alkahest column is computed here from the recorded runs.
Usage: python scripts/headline_table.py results/suite.json lean/check_results.jsonl > results/headline.md
"""

import json
import re
import sys
from pathlib import Path

rows = json.loads(Path(sys.argv[1]).read_text())["rows"]
for r in rows:  # FEX-PG's d = 500 remark is separate from its d = 2..100 table
    if r["problem"] == "pide4" and r["d"] == 500:
        r["problem"] = "pide4_d500"
checks = [json.loads(line) for line in Path(sys.argv[2]).read_text().splitlines() if line.strip()]
checked = {}
for c in checks:
    m = re.match(r"([a-z_]+?)_(\d+)\.lean$", c["file"])
    if m and c["status"] == "OK" and not c["sorryAx"]:
        checked.setdefault(m.group(1), []).append(int(m.group(2)))

# (key, label, paper, d-range note, paper error, paper time)
SPEC = [
    ("poisson", "Poisson −Δu = −d, u = ½‖x‖²", "2206.10121",
     "“order 10⁻⁷” (float32)&nbsp;[a]", "not reported&nbsp;[b]"),
    ("conservation", "Linear conservation law (reference-code convention&nbsp;[c])", "2206.10121",
     "“order 10⁻⁷” (float32)&nbsp;[a]", "not reported&nbsp;[b]"),
    ("conservation_text", "Linear conservation law (paper's printed convention&nbsp;[c])", "2206.10121",
     "“order 10⁻⁷” (float32)&nbsp;[a]", "not reported"),
    ("nls", "Cubic NLS −Δu + u³ + Vu = 0 (found via u = e^v)", "2206.10121",
     "“order 10⁻⁵”&nbsp;[a]", "not reported"),
    ("eigen", "Eigenproblem V = ‖x‖² (λ = d)", "2206.10121",
     "λ error “close to zero” (figure, d = 2–10)", "not reported"),
    ("eigen_quartic", "Eigenproblem V = ‖x‖² + 0.1Σxᵢ⁴ (no closed form)", "2206.10121",
     "figure only (d = 10–18)", "not reported"),
    ("committor", "Committor, double well, β⁻¹ = 0.2 (strong form)", "2306.12268",
     "3.51×10⁻³", "not reported"),
    ("committor_ritz", "Committor, same, paper's variational loss", "2306.12268",
     "3.51×10⁻³", "not reported"),
    ("pide4", "FEX-PG eq. (32), PIDE with Gaussian jumps", "2410.00835",
     "2.05×10⁻⁷ – 9.05×10⁻⁷", "752–958 (s&nbsp;[d], A100)"),
    ("pide4_d500", "FEX-PG eq. (32) at d = 500", "2410.00835",
     "1.46×10⁻⁶", "not reported"),
    ("pide4_tdnn", "eq. (32) with TD-NN's μ = 0.1&nbsp;[e]", "2410.00835",
     "—", "—"),
    ("pide5", "FEX-PG eq. (33), radial drift + bidiagonal σ (consistent RHS&nbsp;[f])", "2410.00835",
     "6.97×10⁻⁸ – 1.67×10⁻⁷", "“roughly the same” as eq. (32)"),
    ("pide5_tdnn", "eq. (33) with TD-NN's μ = 0.1, σ₀² = 10⁻⁴&nbsp;[e]", "2410.00835",
     "—", "—"),
]


def med(xs):
    xs = sorted(x for x in xs if x is not None)
    return xs[len(xs) // 2] if xs else None


def fmt_s(x):
    return f"{x:.1f}" if x >= 1 else f"{x:.2f}"


print("| problem | paper | d | paper: rel. error | paper: time | Alkahest: time per solve (median over seeds; range over d) "
      "| Alkahest: rel. L² (worst median) | solved | verdict |")
print("|---|---|---|---|---|---|---|---|---|")
for key, label, arx, perr, ptime in SPEC:
    rs = [r for r in rows if r["problem"] == key]
    if not rs:
        continue
    dims = sorted({r["d"] for r in rs})
    by_d = {d: [r for r in rs if r["d"] == d] for d in dims}
    t = [med([r["total_s"] for r in v]) for v in by_d.values()]
    err = max(med([r["rel_l2"] for r in v]) for v in by_d.values())
    n = len(rs)
    solved = sum(r["rel_l2"] <= 1e-6 for r in rs)
    sym = sum(bool(r.get("symbolic_d_interior")) for r in rs)
    pf = sum(bool(r.get("paper_family_interior")) for r in rs)
    conc = sum(bool(r.get("concrete_interior")) for r in rs)
    cert = sum(r.get("certificate") == "emitted" for r in rs)
    if key in ("committor", "committor_ritz", "eigen_quartic"):
        verdict = "numeric (no closed form exists)"
        if key == "eigen_quartic":
            lam = max(med([r["eigenvalue_rel_err"] for r in v]) for v in by_d.values())
            verdict += f"; λ within {lam:.1%} of a 1-D FD reference"
        solved_s = "—"
    else:
        parts = []
        if pf:
            parts.append(f"**proved ∀d** (paper's family) {pf}/{n}")
            if sym != pf:
                parts.append(f"(inferred family {sym}/{n})")
        else:
            parts.append(f"**proved ∀d** {sym}/{n}")
        if conc != sym:
            parts.append(f"exact at fitted d {conc}/{n}")
        if cert:
            ck = sorted(set(checked.get(key, [])))
            parts.append(f"Lean cert {cert}/{n}" + (f", **Lean-checked** d = {', '.join(map(str, ck))}" if ck else ""))
        else:
            parts.append("no Lean cert (PIDE)")
        verdict = "; ".join(parts)
        solved_s = f"{solved}/{n}"
    drange = f"{dims[0]}–{dims[-1]}" if len(dims) > 1 else f"{dims[0]}"
    print(f"| {label} | {arx} | {drange} | {perr} | {ptime} | {fmt_s(min(t))}–{fmt_s(max(t))} s "
          f"| {err:.1e} | {solved_s} | {verdict} |".replace(f"{fmt_s(min(t))}–{fmt_s(min(t))} s", f"{fmt_s(min(t))} s"))
