#!/bin/bash
# Run every D6 experiment with a time limit each; logs go to results/*.log.
# Usage: PYTHONPATH=<alkahest site> scripts/run_all.sh <alkahest worktree>
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
WT=${1:?alkahest worktree (for benchmarks/fex/bench_fermion_vmc.py)}
export RAYON_NUM_THREADS=${RAYON_NUM_THREADS:-8}
cd "$HERE"
run() { local name=$1 limit=$2; shift 2
  echo "== $name (limit ${limit}s)"
  /usr/bin/time -f "$name wall %e s, maxrss %M kB" timeout "$limit" "$@" > "../results/$name.log" 2>&1
  echo "   exit $?"; tail -1 "../results/$name.log"; }
run exp1_calogero      1800 python3 exp1_calogero_fex.py
run exp2_oscillators   1800 python3 exp2_oscillators_fex.py
run exp3_hooke         1200 python3 exp3_hooke_fex.py
run exp4_sutherland     900 python3 exp4_sutherland.py
run exp5_fermions_exact 900 python3 exp5_fermions_exact.py
run exp7_helium_bounds  900 python3 exp7_helium_bounds.py
echo "== exp6_fermion_vmc (limit 1800s)"; timeout 1800 ./exp6_fermion_vmc.sh "$WT"
python3 headline_table.py > ../results/table.md
