# Alkahest FEX as the formula search in ANSL

**Page:** https://alkahest-cas.github.io/alkahest-fex/neural-symbolic/paper.html#fex (the section of the project page)

ANSL first finds the averages a function depends on. It then tries to name each one-variable outer curve. Before this
experiment, ANSL named curves only from a fixed list of 11 formulas. Here, Alkahest's FEX also searches expression trees on
each curve's data. Every tree it scores is charged in the multiple-testing toll, in two tiers: half of the prior goes to the
library and half to FEX's trees.

Main result: fresh seeds 570–689, noise 1e-3, arms query and broad. Out-of-library curves named right went from 0/31 to
14/31 in each arm, with 0 wrong. Wrong ledger facts stayed at 0. One of 118 no-formula curves got a name.

| file | what |
|---|---|
| `ansl/` | the engine (v4). `ansl/fexfit.py` is the FEX regression wrapper |
| `bench.py` | one run per (seed, arm). `--fex` turns FEX on |
| `analyze_v4.py` | summary tables: `python analyze_v4.py b_` |
| `examples_v4.py`, `make_html_v4.py` | example curves and the page |
| `results/v4/b_{base,fex}.jsonl` | raw runs, main comparison (seeds 570–689) |
| `results/v4/{base,fex}.jsonl` | pilot (seeds 450–569, single-tier toll, older scorer) |
| `bench_wide.py`, `results/v3/wide_test.jsonl` | the PW-MCTS study: 30 targets from a wider space, four planner arms (run with the v3 engine; v4 differs only in the formula step) |
| `research_state.py`, `results/research_state.json` | the research state shown on the page (worked example, before step 9) |

Reproduce. This needs an Alkahest build with `alkahest.fex` (3.15.1 or later):

```bash
OMP_NUM_THREADS=1 RAYON_NUM_THREADS=1 python bench.py results/v4/b_base.jsonl --seeds 570:690 --arms query broad --sigma 1e-3
OMP_NUM_THREADS=1 RAYON_NUM_THREADS=1 python bench.py results/v4/b_fex.jsonl  --seeds 570:690 --arms query broad --sigma 1e-3 --fex
python analyze_v4.py b_
```
