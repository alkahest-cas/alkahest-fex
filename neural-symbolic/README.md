# Neural-symbolic learning with evidence

_Results found with Claude Code_ · 2026-12-18 · **Alkahest:** release 3.15.1, commit `7ef85c21af5af83db7ef2452f7cb86b74d1897f4` · working draft, not peer reviewed

A system that learns an unknown function of 100 inputs. It tests hypotheses about the function's structure, records each one as
*supported*, *rejected* or *undecided*, and builds a graph of small networks and formulas. A network is replaced by a formula only when the data
justify it. It builds on the idea of searching research states from [AutoSR](https://arxiv.org/abs/2608.16876).

This is a different method from the Finite Expression Method in the rest of this repository. It is for functions where part of the answer may have no formula.
Alkahest fits the formulas and proves the error bounds.

![What the system learned about one function](figures/overview.png)

**Project page:** [open it](https://alkahest-cas.github.io/alkahest-fex/neural-symbolic/paper.html). One page covers the method, a worked run, the 21 example runs, the benchmark, the FEX follow-up and a browser of all 1,280 runs. The earlier interactive draft is [`paper-v1.html`](https://alkahest-cas.github.io/alkahest-fex/neural-symbolic/paper-v1.html).

**Follow-up:** [Alkahest FEX as the formula search](https://alkahest-cas.github.io/alkahest-fex/neural-symbolic/paper.html#fex) names curves outside the 11-formula library. Code and runs are in [`fex-v4/`](fex-v4/).

## Main findings

- **It recovers the right structure in 496 of 540 runs (92%)** on random functions it had never seen, when it can choose its inputs or gets a table of broad
  inputs. On tables of i.i.d. inputs it manages 123 of 180.
- **All 195 formulas it named are right**, and it made no false claim on 80 control runs that have no such structure.
- **It still claims a wrong structure in 6% of the query and broad-table runs** (32 of 540). Those models are close to the truth and pass the system's own tests.
- **Detection limits keep the facts true.** Counting *undecided* as *supported* raises wrong facts from 0 to more than 20 per 40 functions at noise 0.1.
- **Choosing the inputs matters more than having many.** At d = 100 and noise 0.01, detecting a cubic term `0.3 w³` in an outer function takes about 100,000
  i.i.d. samples or 11 designed ones.
- **Accuracy is not the advantage.** A tuned DeepSets network is as accurate at low noise. What the system adds is a small, readable graph with evidence.
- **An LLM planner found no more structure than fixed rules.** It did find some formulas outside the rules' library.

## The problem

The targets depend on their inputs through a few averages:

```
f(x) = F( mean φ_1(x_i), ..., mean φ_r(x_i) ),   x in [-1, 1]^100
```

The number of averages, the inner functions φ and the outer function F are all unknown. The system sees noisy values of f in one of two ways:

1. **Query**: it chooses where to evaluate f, up to 8,000 times.
2. **Fixed table**: it gets 2,500 rows and nothing else. *Broad* tables draw each row from its own random distribution, so the averages vary. *I.i.d.* tables
   draw every input uniformly, so the averages barely move.

## How it works

| Step | What happens |
|---|---|
| Test the structure | Does order matter? Is f a plain sum? Are these averages enough? A test says *undecided* when an effect of 2% of f's spread could still be hidden |
| Learn the inner functions | Finds the space spanned by the φ's without a library, splits it into additive parts, then names a curve if a library function fits (`ansl/span.py`) |
| Name the outer functions | A formula must beat the network on BIC after a charge for the formulas tried, lead its closest rival by 10 points, and have data over at least half of the possible range |
| Choose the next step | Fixed rules, or an LLM that sees only the research state. Neither sees the target |
| Certify | Alkahest proves a bound on `abs(network − formula)` in ball arithmetic. An average of values in [−1, 1] stays there for any number of inputs, so the bound holds for every d |

## Results on random functions

The final system ran once on 150 random functions that nothing had used before. They have one to three inner functions (40% outside the library), additive or
interacting outer functions, and sometimes position weights. 15 of them are controls with no such structure.

| Data | noise | structure right | wrong structure claimed | named formulas right | facts wrong / checked | controls without a false claim |
|---|---|---|---|---|---|---|
| Query | 0.001 | 129/135 | 5 | 54 of 54 | 0/548 | 15/15 |
| Query | 0.01 | 124/135 | 11 | 48 of 48 | 2/557 | 15/15 |
| Table, broad | 0.001 | 125/135 | 6 | 50 of 50 | 1/371 | 15/15 |
| Table, broad | 0.01 | 118/135 | 10 | 43 of 43 | 0/372 | 15/15 |
| Table, i.i.d. | 0.001 | 69/90 | 13 | none named | 0/247 | 10/10 |
| Table, i.i.d. | 0.01 | 54/90 | 0 | none named | 0/36 | 10/10 |

The comparisons below used the previous version of the system (`frozen_v1/`) on its own 150 functions, where it got 505 of 540 right with queries and broad tables.
Full tables, with intervals and a split by family, are in [`results/benchmark.md`](results/benchmark.md).

| Comparison | Result |
|---|---|
| Tuned DeepSets, same tables, median error | 0.08% against our 0.10% at noise 0.001; 0.32% against our 0.19% at noise 0.01 |
| Number of inputs, 10 to 1,000 | 33 to 36 of 36 structures right at every size |
| Noise 0.1 | 15 of 36 structures found, 0 of 84 facts wrong |
| Planner: Claude Sonnet against fixed rules | 18/18 against 18/18 structures; right formula for 3 of 5 functions outside the library (two left undecided) against none |
| Planner: Qwen3.5-4B, Olmo-3-7B | 40/72 and 31/72, against 70/72 for the rules |

**Which parts matter**

| Part removed | Setting | Effect |
|---|---|---|
| Learning inner functions without a library | query, noise 0.01 | structures right: 42/45 → 18/45 |
| Detection limits | query, noise 0.1 | wrong facts: 0 of 70 → 21 of 134 |
| Detection limits | broad table, noise 0.1 | wrong facts: 0 of 14 → 23 of 133 |
| Range coverage and charge per formula | i.i.d. tables | named formulas that are wrong: none named → 8 of 17 |
| Querying where formulas disagree (random points instead) | query, noise 0.01 | no measurable effect |

**Samples needed.** If two outer functions agree up to order k−1, telling them apart takes about `λσ²(3d)^k / (k! β²)` i.i.d. samples, where β is the size of the
first term that differs. This is a derivation checked by simulation (`scaling.py`), not a proved theorem. For k = 3, β = 0.3 and noise 0.01:

| d | i.i.d., formula | i.i.d., simulated | designed, simulated |
|---|---|---|---|
| 10 | 105 | 211 | 11 |
| 30 | 2,822 | 3,249 | 11 |
| 100 | 104,519 | 99,010 | 11 |
| 1,000 | 104,519,500 | not run | 11 |

## An example

![A function whose inner part is outside the library](figures/example.png)

## Limits

- **One class of functions.** Every structured target is a function of averages, which is what the system is built for. The results say nothing about other classes.
- **I.i.d. tables are the hard case.** Averages of 100 independent inputs barely move, so most formulas stay undecided.
- **Position weights are weak on tables:** 17 of 30 right, against 29 of 30 with queries.
- **The fixed rules cannot name formulas outside their library** (0 of 162).
- **"Right" uses our tolerances:** 2% for an inner function and 5% for a formula over the whole possible range. On position-weighted averages the form is compared
  instead. That last rule was corrected after we saw the first test results, in `make_bench_report.py` only; the raw runs did not change.
- **An early version was overfitted** to the seven hand-picked functions in the demo: 24 of 24 right there, but 4 of 9 on random ones (`results/early/`). That is why the
  benchmark uses random functions.
- **A certificate compares a formula with a network**, not with the unknown function.
- **There is no comparison with AutoSR itself** on these targets yet.

## Run it

```bash
pip install alkahest==3.15.1 numpy scipy torch             # torch is for the baselines and the neural fallback
python run_demo.py mixed --approach query --out rerun      # the function in the first figure
python run_demo.py mixed --approach data --sampling iid --out rerun
mkdir -p rerun && python bench.py rerun/quick.jsonl --seeds 200:205 --arms query broad --procs 4
sh reproduce.sh                                            # every benchmark run
python make_bench_report.py                                # results/bench/ -> results/benchmark.md
```

## Files

| path | what |
|---|---|
| `ansl/` | the final system (v2): tests and fact ledger, models, span learning, search, planners, certificates |
| `frozen_v1/` | the previous version, exactly as it was tested |
| `run_demo.py`, `bench.py`, `reproduce.sh` | one study; the random-function benchmark; all benchmark runs |
| `baseline_bench.py`, `scaling.py` | tuned DeepSets; the sample-size law |
| `results/benchmark.md`, `results/bench/` | all tables, and every raw run behind them (local paths removed from error messages) |
| `results/runs/` | the demo runs at noise 0.001, seed 0, with rules and with an LLM planner |
| `paper.html`, `make_page.py`, `make_paper_lib.py` | the project page and how it is built (`python make_page.py`) |
| `paper-v1.html`, `paper.src.html`, `paper_data.py`, `make_paper.py` | the earlier interactive draft and how it is built |
