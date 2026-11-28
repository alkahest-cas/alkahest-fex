"""Merge per-problem run JSONs into one results/suite.json (rows concatenated; env of the
first run kept, with every run's env under env["runs"])."""
import json
import sys
from pathlib import Path

*ins, out = sys.argv[1:]
rows, envs = [], []
for p in ins:
    rec = json.loads(Path(p).read_text())
    if "rows" not in rec:  # e.g. gpu.json is merged separately
        continue
    if not rec["rows"] or "solve_s" not in rec["rows"][0]:
        continue
    rows += rec["rows"]
    envs.append({"file": Path(p).name, **rec["env"]})
env = dict(envs[0])
env["runs"] = envs
Path(out).write_text(json.dumps({"env": env, "rows": rows}, indent=1))
print(f"{len(rows)} rows from {len(envs)} runs -> {out}")
