
Unmapped combinations (design:missing -> cases): {}

### 2b_F2: evaluations to reach the band (median / p90 / success within ceil(20 % of space) / solver stops)

| design | space | cases | random | descent | descent_h | local | tpe | solver |
|---|---|---|---|---|---|---|---|---|
| mulN | 144 | 14 | 68.5 / 122 / 22% | 34.5 / 106 / 43% | 40 / 110 / 40% | 29 / 68 / 52% | 27 / 79 / 53% | 37 / 86 / 34% / miss 19% |

### 2b_F2: cases with no feasible point: evaluations until the method stops (median / max)

| design | space | random | descent | descent_h | local | tpe | solver |
|---|---|---|---|---|---|---|---|
| mulN | 144 | 144 / 144 | 144 / 144 | 144 / 144 | 144 / 144 | 144 / 144 | 144 / 144 |

Shortcut check: configs whose area is identical at every period of their group: 460; differing: 116

| algorithm | syntheses, each period alone | with shortcut | saved |
|---|---|---|---|
| random | 1839.5 | 576 | 69% |
| descent | 1513 | 576 | 62% |
| descent_h | 1558.5 | 576 | 63% |
| local | 1350 | 576 | 57% |
| tpe | 1379.5 | 576 | 58% |
| solver | 1450.5 | 576 | 60% |
(4 groups; sum over groups of the median over seeds; runs stop at the band, or at the end of the space when nothing fits)

### per case: median evals to band (miss = no hit in budget)

| case | hits | random | descent | descent_h | local | tpe | solver |
|---|---|---|---|---|---|---|---|
| asap7/315/area | 1 | 67 | 17 | 17 | 29 | 22 | 75 |
| asap7/315/lat<=2.5ns | 1 | 67 | 17 | 17 | 29 | 22 | 75 |
| asap7/500/area | 1 | 59 | 33 | 30 | 17 | 16 | 53 |
| asap7/500/lat<=2.5ns | 1 | 59 | 36 | 41 | 28 | 22 | 54 |
| asap7/800/area | 1 | 70 | 46 | 46 | 26 | 39 | 20 |
| asap7/800/lat<=2.5ns | 1 | 70 | 69 | 79 | 20 | 53 | 20 |
| asap7/1250/area | 1 | 76 | 122 | 122 | 46 | 42 | 14 |
| asap7/1250/lat<=2.5ns | 1 | 76 | 48 | 94 | 44 | 63 | 18 |
| sky130hd/2500/area | 1 | 96 | 33 | 46 | 52 | 23 | 69 |
| sky130hd/2500/lat<=16ns | 1 | 96 | 47 | 41 | 66 | 23 | 77 |
| sky130hd/4000/area | 1 | 81 | 44 | 40 | 28 | 39 | 56 |
| sky130hd/4000/lat<=16ns | 1 | 81 | 61 | 67 | 28 | 42 | 61 |
| sky130hd/6300/area | 2 | 49 | 86 | 101 | 89 | 71 | 21 |
| sky130hd/10000/area | 1 | 91 | 43 | 43 | 25 | 29 | 18 |
