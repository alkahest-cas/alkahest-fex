#!/bin/bash
# Check Alkahest-emitted FEX Lean certificates and audit their axioms.
#
#   LEANPROJ=<lake project with Alkahest.Kernel built> lean/check.sh lean/certs/*.lean
#
# LEANPROJ is a Lake project whose lakefile requires Mathlib v4.36.0 and has
# `lean_lib Alkahest`, with `lean/Alkahest*` of the alkahest commit in
# results/env.json copied in and `lake build Alkahest` run. In the alkahest
# repo that project is `lean/` itself:
#   cd <alkahest>/lean && lake exe cache get && lake build Alkahest
#
# For each certificate this script
#   1. runs `lake env lean -DwarningAsError=true <cert>` (the check itself, timed),
#   2. re-runs it with `#print axioms <theorem>` appended and records the
#      axioms the theorem depends on (there must be no `sorryAx`), and
# prints one JSON line per certificate.
set -u
export PATH=$HOME/.elan/bin:$PATH
: "${LEANPROJ:?set LEANPROJ to the lake project directory}"
for f in "$@"; do
  f=$(readlink -f "$f")
  thm=$(grep -oP '^theorem \K[A-Za-z_0-9]+' "$f" | head -1)
  s=$(date +%s.%N)
  out=$(cd "$LEANPROJ" && timeout 7200 nice lake env lean -DwarningAsError=true "$f" 2>&1)
  rc=$?
  e=$(date +%s.%N)
  tmp=$(mktemp --suffix=.lean)
  cat "$f" > "$tmp"; printf '\n#print axioms %s\n' "$thm" >> "$tmp"
  ax=$(cd "$LEANPROJ" && timeout 7200 nice lake env lean "$tmp" 2>&1 | tr '\n' ' ' | grep -oP "depends on axioms: \[\K[^\]]*" )
  rm -f "$tmp"
  st=OK; { [ $rc -ne 0 ] || echo "$out" | grep -q "error"; } && st=FAIL
  sorry=false; echo "$ax" | grep -q sorryAx && sorry=true
  printf '{"file": "%s", "theorem": "%s", "status": "%s", "check_s": %.1f, "axioms": "%s", "sorryAx": %s}\n' \
    "$(basename "$f")" "$thm" "$st" "$(echo "$e - $s" | bc)" "$ax" "$sorry"
  if [ "$st" = FAIL ]; then echo "$out" | head -20 >&2; fi
done
exit 0
