#!/bin/bash
# Experiment 6: fermion VMC (statistical estimates, not bounds) — the #650 benchmark,
# unmodified: 1-D trap N = 2,3,4,6,8 (exact determinant) and He, Li, Be
# (single-zeta Slater determinant × cusp-fixed Padé–Jastrow, b optimised by SR).
# Usage: exp6_fermion_vmc.sh <alkahest worktree> [--quick]
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
WT=${1:?worktree}; shift || true
python3 "$WT/benchmarks/fex/bench_fermion_vmc.py" --json "$HERE/../results/exp6_fermion_vmc.json" "$@" 2>&1 | tee "$HERE/../results/exp6_fermion_vmc.log"
