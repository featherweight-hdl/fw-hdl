
Unmapped combinations (design:missing -> cases): {}

### 2b_F2_solverx: evaluations to reach the band (median / p90 / success within ceil(20 % of space) / solver stops)

| design | space | cases | solver | solver_rs | solver_pr | solver_rs_pr |
|---|---|---|---|---|---|---|
| mulN | 144 | 14 | 37 / 86 / 34% / miss 19% | 38.5 / 88 / 30% / miss 14% | 37 / 84 / 33% / miss 17% | 39.5 / 105 / 30% / miss 14% |

### 2b_F2_solverx: cases with no feasible point: evaluations until the method stops (median / max)

| design | space | solver | solver_rs | solver_pr | solver_rs_pr |
|---|---|---|---|---|---|
| mulN | 144 | 144 / 144 | 144 / 144 | 144 / 144 | 144 / 144 |

Shortcut check: configs whose area is identical at every period of their group: 460; differing: 116

| algorithm | syntheses, each period alone | with shortcut | saved |
|---|---|---|---|
| solver | 1450.5 | 576 | 60% |
| solver_rs | 1493 | 576 | 61% |
| solver_pr | 1466 | 576 | 61% |
| solver_rs_pr | 1533.5 | 576 | 62% |
(4 groups; sum over groups of the median over seeds; runs stop at the band, or at the end of the space when nothing fits)

### per case: median evals to band (miss = no hit in budget)

| case | hits | solver | solver_rs | solver_pr | solver_rs_pr |
|---|---|---|---|---|---|
| asap7/315/area | 1 | 75 | 70 | 75 | 70 |
| asap7/315/lat<=2.5ns | 1 | 75 | 70 | 75 | 70 |
| asap7/500/area | 1 | 53 | 59 | 54 | 59 |
| asap7/500/lat<=2.5ns | 1 | 54 | 56 | 54 | 60 |
| asap7/800/area | 1 | 20 | 30 | 23 | 25 |
| asap7/800/lat<=2.5ns | 1 | 20 | 31 | 20 | 28 |
| asap7/1250/area | 1 | 14 | 29 | 22 | 29 |
| asap7/1250/lat<=2.5ns | 1 | 18 | 29 | 24 | 30 |
| sky130hd/2500/area | 1 | 69 | 77 | 63 | 63 |
| sky130hd/2500/lat<=16ns | 1 | 77 | 77 | 63 | 63 |
| sky130hd/4000/area | 1 | 56 | 62 | 54 | 62 |
| sky130hd/4000/lat<=16ns | 1 | 61 | 57 | 61 | 61 |
| sky130hd/6300/area | 2 | 21 | 22 | 21 | 30 |
| sky130hd/10000/area | 1 | 18 | 17 | 18 | 18 |
