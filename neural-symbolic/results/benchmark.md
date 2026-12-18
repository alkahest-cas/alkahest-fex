
# Final engine (v2), fresh targets (seeds 200 and up)

## Structure and facts

| Approach | noise | structure right (95% interval) | same span of inner functions | claimed but wrong | facts wrong / checked | controls: no false claim | runs that crashed |
|---|---|---|---|---|---|---|---|
| 1. query | 0.001 | 129/135 (91–98%) | 132/135 | 5 | 0/548 | 15/15 | 0 |
| 2. table, broad | 0.001 | 125/135 (87–96%) | 129/135 | 6 | 1/371 | 15/15 | 0 |
| 2. table, i.i.d. | 0.001 | 69/90 (67–84%) | 76/90 | 13 | 0/247 | 10/10 | 0 |
| 1. query | 0.01 | 124/135 (86–95%) | 130/135 | 11 | 2/557 | 15/15 | 0 |
| 2. table, broad | 0.01 | 118/135 (81–92%) | 123/135 | 10 | 0/372 | 15/15 | 0 |
| 2. table, i.i.d. | 0.01 | 54/90 (50–70%) | 66/90 | 0 | 0/36 | 10/10 | 0 |

## Structure right, by family

| Approach | noise | single | additive2 | additive3 | joint | weighted |
|---|---|---|---|---|---|---|
| 1. query | 0.001 | 30/30 | 42/45 | 14/15 | 29/30 | 14/15 |
| 2. table, broad | 0.001 | 30/30 | 42/45 | 14/15 | 30/30 | 9/15 |
| 2. table, i.i.d. | 0.001 | 20/20 | 24/30 | 6/10 | 16/20 | 3/10 |
| 1. query | 0.01 | 30/30 | 40/45 | 10/15 | 29/30 | 15/15 |
| 2. table, broad | 0.01 | 30/30 | 40/45 | 11/15 | 29/30 | 8/15 |
| 2. table, i.i.d. | 0.01 | 20/20 | 21/30 | 3/10 | 7/20 | 3/10 |

## Formulas for outer functions (components whose structure is right)

| Approach | noise | named / right, true form in library | named / right, other formula | named, no formula exists | left undecided |
|---|---|---|---|---|---|
| 1. query | 0.001 | 54 of 71 / 54 right | 0 of 43 / 0 right | 0 of 70 | 0 |
| 2. table, broad | 0.001 | 50 of 66 / 50 right | 0 of 41 / 0 right | 0 of 67 | 0 |
| 2. table, i.i.d. | 0.001 | 0 of 29 / 0 right | 0 of 22 / 0 right | 0 of 41 | 26 |
| 1. query | 0.01 | 48 of 63 / 48 right | 0 of 40 / 0 right | 0 of 67 | 0 |
| 2. table, broad | 0.01 | 43 of 59 / 43 right | 0 of 38 / 0 right | 0 of 62 | 4 |
| 2. table, i.i.d. | 0.01 | 0 of 26 / 0 right | 0 of 18 / 0 right | 0 of 33 | 39 |

# First frozen engine (v1), first test set (seeds 0 and up)

## Structure and facts

| Approach | noise | structure right (95% interval) | same span of inner functions | claimed but wrong | facts wrong / checked | controls: no false claim | runs that crashed |
|---|---|---|---|---|---|---|---|
| 1. query | 0.001 | 131/135 (93–99%) | 132/135 | 3 | 0/560 | 15/15 | 0 |
| 2. table, broad | 0.001 | 129/135 (91–98%) | 131/135 | 4 | 1/383 | 15/15 | 0 |
| 2. table, i.i.d. | 0.001 | 70/90 (68–85%) | 81/90 | 15 | 0/255 | 10/10 | 0 |
| 1. query | 0.01 | 124/135 (86–95%) | 130/135 | 11 | 0/570 | 15/15 | 0 |
| 2. table, broad | 0.01 | 121/135 (83–94%) | 127/135 | 12 | 1/395 | 15/15 | 0 |
| 2. table, i.i.d. | 0.01 | 49/90 (44–64%) | 68/90 | 2 | 0/48 | 10/10 | 0 |

## Structure right, by family

| Approach | noise | single | additive2 | additive3 | joint | weighted |
|---|---|---|---|---|---|---|
| 1. query | 0.001 | 30/30 | 45/45 | 14/15 | 29/30 | 13/15 |
| 2. table, broad | 0.001 | 30/30 | 45/45 | 13/15 | 29/30 | 12/15 |
| 2. table, i.i.d. | 0.001 | 18/20 | 26/30 | 6/10 | 13/20 | 7/10 |
| 1. query | 0.01 | 30/30 | 41/45 | 12/15 | 26/30 | 15/15 |
| 2. table, broad | 0.01 | 30/30 | 44/45 | 12/15 | 22/30 | 13/15 |
| 2. table, i.i.d. | 0.01 | 18/20 | 17/30 | 3/10 | 5/20 | 6/10 |

## Formulas for outer functions (components whose structure is right)

| Approach | noise | named / right, true form in library | named / right, other formula | named, no formula exists | left undecided |
|---|---|---|---|---|---|
| 1. query | 0.001 | 70 of 83 / 70 right | 0 of 28 / 0 right | 0 of 77 | 0 |
| 2. table, broad | 0.001 | 67 of 79 / 67 right | 0 of 28 / 0 right | 0 of 76 | 0 |
| 2. table, i.i.d. | 0.001 | 0 of 41 / 0 right | 0 of 17 / 0 right | 0 of 44 | 40 |
| 1. query | 0.01 | 65 of 79 / 64 right | 0 of 26 / 0 right | 0 of 73 | 1 |
| 2. table, broad | 0.01 | 58 of 79 / 58 right | 0 of 28 / 0 right | 0 of 73 | 9 |
| 2. table, i.i.d. | 0.01 | 0 of 28 / 0 right | 0 of 13 / 0 right | 0 of 32 | 33 |

# Everything below was run with the v1 engine on the first test set


## Error on noise-free test inputs against tuned DeepSets (same targets)

| noise | targets | ANSL, query | ANSL, same table | DeepSets, best of its configurations per target | ANSL better than DeepSets (same table) | DeepSets, position-weighted targets left out | ANSL, same |
|---|---|---|---|---|---|---|---|
| 0.001 | 90 | 0.08% | 0.10% | 0.08% | 52/90 | 0.07% | 0.10% |
| 0.01 | 90 | 0.20% | 0.19% | 0.32% | 66/90 | 0.30% | 0.18% |

## More noise (seeds 0–39)

| Approach | noise | structure right | claimed but wrong | facts wrong / checked | named formulas right | median error |
|---|---|---|---|---|---|---|
| 1. query | 0.001 | 35/36 | 0 | 0/154 | 18 of 18 | 0.06% |
| 1. query | 0.01 | 33/36 | 3 | 0/154 | 18 of 18 | 0.21% |
| 1. query | 0.03 | 28/36 | 1 | 0/100 | 13 of 13 | 0.50% |
| 1. query | 0.1 | 15/36 | 0 | 0/70 | 6 of 6 | 1.57% |
| 2. table, broad | 0.001 | 35/36 | 0 | 0/100 | 16 of 16 | 0.12% |
| 2. table, broad | 0.01 | 32/36 | 3 | 0/103 | 14 of 14 | 0.22% |
| 2. table, broad | 0.03 | 28/36 | 0 | 0/18 | 16 of 16 | 0.45% |
| 2. table, broad | 0.1 | 15/36 | 0 | 0/14 | 7 of 7 | 1.19% |

## Ablations (each row compares the same targets and data; full system / without the part)

| Removed | Approach | noise | targets | structure right | wrong facts / facts asserted | named formulas that are wrong | structure claimed but wrong |
|---|---|---|---|---|---|---|---|
| learning the span of inner functions | 1. query | 0.01 | 50 | 42/45 → 18/45 | 0/195 → 0/184 | 0 of 22 → 0 of 10 | 3 → 6 |
| learning the span of inner functions | 2. table, broad | 0.01 | 50 | 40/45 → 16/45 | 0/129 → 3/116 | 0 of 18 → 0 of 9 | 4 → 6 |
| detection limits (undecided counts as supported) | 1. query | 0.03 | 40 | 28/36 → 28/36 | 0/100 → 4/143 | 0 of 13 → 0 of 13 | 1 → 3 |
| detection limits (undecided counts as supported) | 1. query | 0.1 | 40 | 15/36 → 15/36 | 0/70 → 21/134 | 0 of 6 → 0 of 6 | 0 → 8 |
| detection limits (undecided counts as supported) | 2. table, broad | 0.03 | 40 | 28/36 → 28/36 | 0/18 → 9/119 | 0 of 16 → 0 of 16 | 0 → 7 |
| detection limits (undecided counts as supported) | 2. table, broad | 0.1 | 40 | 15/36 → 15/36 | 0/14 → 23/133 | 0 of 7 → 0 of 7 | 0 → 0 |
| detection limits (undecided counts as supported) | 2. table, i.i.d. | 0.001 | 40 | 30/36 → 30/36 | 0/99 → 5/109 | 0 of 0 → 0 of 0 | 4 → 5 |
| detection limits (undecided counts as supported) | 2. table, i.i.d. | 0.01 | 40 | 20/36 → 20/36 | 0/14 → 11/118 | 0 of 0 → 0 of 0 | 0 → 8 |
| range coverage and price for tried formulas | 1. query | 0.01 | 50 | 42/45 → 42/45 | 0/195 → 0/195 | 0 of 22 → 0 of 22 | 3 → 3 |
| range coverage and price for tried formulas | 1. query | 0.03 | 40 | 28/36 → 28/36 | 0/100 → 0/100 | 0 of 13 → 0 of 13 | 1 → 1 |
| range coverage and price for tried formulas | 1. query | 0.1 | 40 | 15/36 → 15/36 | 0/70 → 0/70 | 0 of 6 → 0 of 6 | 0 → 0 |
| range coverage and price for tried formulas | 2. table, broad | 0.01 | 50 | 40/45 → 40/45 | 0/129 → 0/129 | 0 of 18 → 0 of 18 | 4 → 4 |
| range coverage and price for tried formulas | 2. table, broad | 0.03 | 40 | 28/36 → 28/36 | 0/18 → 0/18 | 0 of 16 → 0 of 16 | 0 → 0 |
| range coverage and price for tried formulas | 2. table, broad | 0.1 | 40 | 15/36 → 15/36 | 0/14 → 0/14 | 0 of 7 → 0 of 7 | 0 → 0 |
| range coverage and price for tried formulas | 2. table, i.i.d. | 0.001 | 40 | 30/36 → 30/36 | 0/99 → 0/99 | 0 of 0 → 3 of 9 | 4 → 4 |
| range coverage and price for tried formulas | 2. table, i.i.d. | 0.01 | 40 | 20/36 → 20/36 | 0/14 → 0/14 | 0 of 0 → 5 of 8 | 0 → 0 |
| max-disagreement queries (random instead) | 1. query | 0.01 | 50 | 42/45 → 42/45 | 0/195 → 0/195 | 0 of 22 → 0 of 21 | 3 → 3 |

## Number of inputs d (noise 0.001)

| d | approach | structure right | claimed but wrong | median error | crashed |
|---|---|---|---|---|---|
| 10 | 2. table, broad | 35/36 | 0 | 0.06% | 0 |
| 10 | 1. query | 36/36 | 0 | 0.11% | 0 |
| 30 | 2. table, broad | 34/36 | 0 | 0.16% | 0 |
| 30 | 1. query | 35/36 | 0 | 0.10% | 0 |
| 100 | 2. table, broad | 35/36 | 0 | 0.12% | 0 |
| 100 | 1. query | 35/36 | 0 | 0.06% | 0 |
| 300 | 2. table, broad | 34/36 | 1 | 0.08% | 0 |
| 300 | 1. query | 34/36 | 2 | 0.11% | 0 |
| 1000 | 2. table, broad | 33/36 | 3 | 0.02% | 0 |
| 1000 | 1. query | 34/36 | 0 | 0.04% | 0 |

## Rows in the table (noise 0.01, broad)

| n | approach | structure right | claimed but wrong | median error | crashed |
|---|---|---|---|---|---|
| 300 | 2. table, broad | 25/36 | 7 | 0.80% | 0 |
| 600 | 2. table, broad | 27/36 | 6 | 0.49% | 0 |
| 1200 | 2. table, broad | 30/36 | 5 | 0.27% | 0 |
| 2500 | 2. table, broad | 32/36 | 3 | 0.22% | 0 |
| 5000 | 2. table, broad | 35/36 | 1 | 0.11% | 0 |

## Planners (noise 0.001)

| Planner | approach | runs | structure right | claimed but wrong | named formulas that are right | outside-library formulas: named and right / right but undecided | calls per run |
|---|---|---|---|---|---|---|---|
| sonnet | 2. table, broad | 20 (0 built no model) | 18/18 | 0 | 15 of 15 | 1 / 2 of 5 | 10.9 |
| fixed rules, same targets | 2. table, broad | 20 | 18/18 | 0 | 13 of 13 | 0 / 0 of 5 | 0 |
| qwen3.5-4b | 1. query | 40 (1 built no model) | 17/36 | 0 | 2 of 2 | 0 / 0 of 6 | 16.5 |
| fixed rules, same targets | 1. query | 40 | 35/36 | 0 | 18 of 18 | 0 / 0 of 10 | 0 |
| qwen3.5-4b | 2. table, broad | 40 (0 built no model) | 23/36 | 0 | 2 of 2 | 0 / 0 of 7 | 10.1 |
| fixed rules, same targets | 2. table, broad | 40 | 35/36 | 0 | 16 of 16 | 0 / 0 of 10 | 0 |
| olmo3-7b | 1. query | 40 (13 built no model) | 19/36 | 0 | 0 of 0 | 0 / 0 of 4 | 22.6 |
| fixed rules, same targets | 1. query | 40 | 35/36 | 0 | 18 of 18 | 0 / 0 of 10 | 0 |
| olmo3-7b | 2. table, broad | 40 (14 built no model) | 12/36 | 0 | 0 of 0 | 0 / 0 of 2 | 11.0 |
| fixed rules, same targets | 2. table, broad | 40 | 35/36 | 0 | 16 of 16 | 0 / 0 of 10 | 0 |

## Samples needed to separate two outer functions that agree up to order k−1 (noise 0.01, power 90%)

| k | d | i.i.d., formula | i.i.d., simulated | designed, simulated |
|---|---|---|---|---|
| 2 | 3 | 1 | – | 7 |
| 2 | 10 | 10 | 29 | 7 |
| 2 | 30 | 94 | 123 | 7 |
| 2 | 100 | 1,045 | 1,080 | 7 |
| 2 | 300 | 9,407 | 9,106 | 7 |
| 2 | 1000 | 104,519 | 99,010 | 7 |
| 3 | 3 | 3 | – | 11 |
| 3 | 10 | 105 | 211 | 11 |
| 3 | 30 | 2,822 | 3,249 | 11 |
| 3 | 100 | 104,519 | 99,010 | 11 |
| 3 | 300 | 2,822,026 | – | 11 |
| 3 | 1000 | 104,519,500 | – | 11 |
