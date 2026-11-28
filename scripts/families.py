"""List the distinct symbolic-d families finalize proved, per problem (results/families.md).
A family is the PDE data written with a symbolic d; it should match the paper's printed family."""
import json
import sys
from collections import Counter
from pathlib import Path

rows = json.loads(Path(sys.argv[1]).read_text())["rows"]
by = {}
for r in rows:
    if r.get("symbolic_d_interior"):
        by.setdefault(r["problem"], Counter())[(r.get("symbolic_d_family"), r.get("symbolic_d_family_inferred"))] += 1
    if r.get("paper_family_interior"):
        by.setdefault(r["problem"] + " (paper family given)", Counter())[(r.get("paper_family"), False)] += 1
print("| problem | proved family (symbolic d) | inferred? | runs |")
print("|---|---|---|---|")
for k, c in by.items():
    for (fam, inf), n in c.most_common():
        print(f"| {k} | `{fam}` | {'inferred' if inf else 'given'} | {n} |")
