#!/bin/sh
# Everything behind results/benchmark.md. Finished runs are skipped, so this can be restarted.
# Needs: alkahest 3.15.1, numpy, scipy; torch for the DeepSets and MLP baselines.
# Usage: PROCS=20 sh reproduce.sh      (writes to rerun/, the published results stay as they are)
set -e
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
P="--procs ${PROCS:-8}"; O=$(pwd)/rerun; mkdir -p "$O"

# 1. Final system (v2) on 150 fresh random functions
python3 bench.py "$O/test2.jsonl" --seeds 200:350 --arms query broad $P
python3 bench.py "$O/test2.jsonl" --seeds 200:300 --arms iid $P

# 2. Previous system (v1): first test set, ablations, number of inputs, table size, noise
cd frozen_v1
B="python3 bench.py"
$B "$O/test.jsonl" --seeds 0:150 --arms query broad $P
$B "$O/test_iid.jsonl" --seeds 0:100 --arms iid $P
for a in learned power coverage; do $B "$O/abl_$a.jsonl" --seeds 0:50 --arms query broad --sigma 1e-2 --ablate $a $P; done
$B "$O/abl_active.jsonl" --seeds 0:50 --arms query --sigma 1e-2 --ablate active $P
for a in power coverage; do
  $B "$O/abl_$a.jsonl" --seeds 0:40 --arms iid --sigma 1e-3 1e-2 --ablate $a $P
  $B "$O/abl_$a.jsonl" --seeds 0:40 --arms query broad --sigma 3e-2 1e-1 --ablate $a $P
done
$B "$O/noisy.jsonl" --seeds 0:40 --arms query broad --sigma 3e-2 1e-1 $P
for d in 10 30 300 1000; do $B "$O/dim.jsonl" --seeds 0:40 --arms query broad --sigma 1e-3 --d $d $P; done
for n in 300 600 1200 5000; do $B "$O/rows.jsonl" --seeds 0:40 --arms broad --sigma 1e-2 --n $n $P; done
echo "Done. Compare rerun/ with results/bench/."
