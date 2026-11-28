#!/bin/bash
# Re-time the unmodified-logic reference FEX code (LeungSamWai/Finite-expression-method,
# instrumented with timers only) on one RTX 3090: 6 search epochs + 200 fine-tune iterations.
D="${REFRUN_DIR:-$(pwd)/refrun}"
export FEX_FINETUNE=200 FEX_L2LOOPS=1 CUDA_VISIBLE_DEVICES=0
cd $D/Poisson
for dim in 10 50; do
  timeout 900 python3 controller_poisson.py --epoch 6 --bs 10 --greedy 0.1 --gpu 0 --ckpt Dim$dim --tree depth2_sub --random_step 3 --lr 0.002 --dim $dim --base 200000 --left -1 --right 1 --domainbs 5000 --bdbs 1000 2>&1 | grep -a TIMING > $D/poisson_d$dim.timing
done
cd $D/Conservationlaw
for dim in 5; do
  timeout 900 python3 controller_conservative.py --epoch 6 --bs 10 --greedy 0.1 --gpu 0 --ckpt Dim$dim --tree depth2_sub --random_step 3 --lr 0.002 --dim $dim --base 200000 --left -1 --right 1 --domainbs 20000 --bdbs 4000 2>&1 | grep -a TIMING > $D/conservation_d$dim.timing
done
nvidia-smi --query-gpu=index,name,driver_version --format=csv > $D/gpu.txt
echo REF-DONE > $D/done
