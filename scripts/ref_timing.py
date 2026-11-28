"""Summarise the reference-code timing runs (refrun/*.timing) into results/reference_timing.json.

The reference implementation (github.com/LeungSamWai/Finite-expression-method, the repo the
FEX paper links) was run unmodified except for timer prints and two env overrides
(FEX_FINETUNE=200 fine-tune iterations instead of 20 000, FEX_L2LOOPS=1), for 6 search
epochs, with the repo's own launch flags (scripts.py: --bs 10 --tree depth2_sub ...), on one
RTX 3090. Per-epoch and per-fine-tune-iteration costs are measured; the full-schedule time is
an *extrapolation* to the paper's stated schedule (controller 1000 iterations of batch 10;
pool K = 10 candidates x T3 = 20 000 Adam fine-tune iterations), not a measured run.
Usage: python scripts/ref_timing.py <dir with *.timing> results/reference_timing.json
"""

import json
import re
import sys
from pathlib import Path

src, dst = Path(sys.argv[1]), Path(sys.argv[2])
out = []
for f in sorted(src.glob("*.timing")):
    steps, search_done, fin = [], None, None
    for line in f.read_text().splitlines():
        m = re.match(r"TIMING step (\d+) ([\d.]+)", line)
        if m:
            steps.append(float(m.group(2)))
        elif line.startswith("TIMING search_done"):
            search_done = float(line.split()[2])
        elif line.startswith("TIMING finetune_done") and fin is None:
            fin = float(line.split()[2])
    if len(steps) < 2 or search_done is None or fin is None:
        out.append({"run": f.stem, "status": "incomplete"})
        continue
    per_epoch = (steps[-1] - steps[0]) / (len(steps) - 1)
    per_iter = (fin - search_done) / 200
    epochs = 1000  # the paper's controller iterations (scripts.py uses 2000 for the conservation law)
    total = epochs * per_epoch + 10 * 20000 * per_iter
    out.append({
        "run": f.stem, "epochs_measured": len(steps), "s_per_epoch": round(per_epoch, 2),
        "ms_per_finetune_iter": round(1000 * per_iter, 2),
        "extrapolated_paper_schedule_h": round(total / 3600, 2),
        "schedule": "1000 epochs x 10 candidates + 10 x 20000 fine-tune iterations",
    })
dst.write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
