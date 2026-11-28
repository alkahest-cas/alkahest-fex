#!/bin/bash
# Copy representative emitted certificates (seed 0) into lean/certs/, make one
# tampered copy (negative control: must FAIL), and check them all with lean/check.sh.
# Output: lean/check_results.jsonl
set -u
DEMO=$(cd "$(dirname "$0")/.." && pwd)
ALL=${1:?dir with all emitted certificates}
: "${LEANPROJ:?}"
mkdir -p "$DEMO/lean/certs"
for spec in poisson_10 poisson_50 conservation_5 conservation_53 conservation_text_29 nls_6 nls_12 nls_24 nls_48 eigen_10 eigen_18; do
  f=$(ls "$ALL"/${spec}_0_*.lean 2>/dev/null | head -1)
  [ -n "$f" ] && cp "$f" "$DEMO/lean/certs/${spec}.lean"
done
# Negative control: change the 1/9 in the NLS potential of the *statement* to 1/8.
# The checker's certified expression no longer matches the statement, so `rfl` must fail.
if [ -f "$DEMO/lean/certs/nls_12.lean" ]; then
  python3 - "$DEMO/lean/certs/nls_12.lean" "$DEMO/lean/certs/nls_12_TAMPERED.lean" <<'EOF'
import sys
src = open(sys.argv[1]).read()
k = src.index("\ntheorem ")
pre, rest = src[:k], src[k:]
head, sep, tail = rest.partition(":=\n")
assert "(9 : ℝ)" in head, "statement has no (9 : ℝ)"
open(sys.argv[2], "w").write("-- TAMPERED (negative control): 1/9 -> 1/8 in the theorem statement. Must fail.\n"
                             + pre + head.replace("(9 : ℝ)", "(8 : ℝ)", 1) + sep + tail)
EOF
fi
cd "$DEMO"
: > lean/check_results.jsonl
for f in lean/import_baseline.lean lean/certs/*.lean; do
  bash lean/check.sh "$f" 2>>lean/check_stderr.log | tee -a lean/check_results.jsonl
done
