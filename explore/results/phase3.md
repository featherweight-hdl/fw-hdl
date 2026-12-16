# Phase 3: operator estimates for pipelining and folding

Plan: `exploration.md` §7 "Phase 3 steps" (revised 2026-12-15: single-cycle
operator architecture search dropped; per-operator, per-width estimates
through the F2 flow drive pipelining/folding and cut placement).

## 3.1 F1 on all 144 mulN W16 configs

**What ran.** F1 = generic yosys + `orfs.YosysQoR` (AIG cells `$_AND_`/`$_NOT_`,
`$_DFF_P_`, logic depth; no liberty, node-independent) on all 144 mulN W16
configs x k = 3 replicates (base, `__p1`, `__p2`) = 432 runs, stored in the
explore DB at fidelity F1 (platform `generic`, key period 1500).
Script `explore/results/phase3/f1_all.py` -> `f1_mulN.json`, log `f1_all.log`.

**Cost.** 870 s tool time for 432 runs: **2.0 s mean per F1 run** (max 8.6 s),
vs F2 2.9 s (sky130hd) / 4.2 s (asap7) mean per run in the 2b.3 sweeps.
F1 is only **1.4-2.1x cheaper than F2** on this design. A screen at F1 that
evaluates every config costs ~50-70 % of evaluating every config at F2 once
(the one-synthesis shortcut); F1 cannot pay for itself as an exhaustive screen
here. It only helps if it is cheaper than the F2 evals it saves, or is
replaced by a model (F0, step 3.2).

**F1 noise.** Replicates change cell count in 43/144 configs (max 1.8 %),
depth in 4/144 (max 3 levels).

**Correlation vs F2.** F2 from the 2b.3 sweeps at the loosest period of each
node (sky130hd 10000 ps, asap7 1250 ps; shortcut: min period = Pref - WNS,
area at Pref), median of 3 seeds; F1 median of 3 replicates. "Pairs > 1 %":
concordance over config pairs whose F2 values differ by more than the 1 %
noise floor (~10 100 of the 10 296 pairs per metric), F1 ties = half.
Script `explore/results/phase3/corr.py` -> `corr.json`, `corr.out`.

| node | F1 metric | F2 metric | Spearman (144) | Spearman within STAGES = 0..5 | pairs > 1 % concordant |
|---|---|---|---|---|---|
| sky130hd | depth | min period | **0.93** | 0.93 0.73 0.79 0.55 0.78 0.90 | 0.90 |
| asap7 | depth | min period | **0.94** | 0.94 0.60 0.92 0.51 0.77 0.87 | 0.92 |
| sky130hd | cells (all) | area | 0.27 | 0.41 0.22 -0.48 -0.35 -0.38 -0.25 | 0.59 |
| asap7 | cells (all) | area | 0.29 | 0.85 0.30 -0.41 -0.38 -0.35 -0.19 | 0.60 |
| sky130hd | logic cells (cells - FF) | area | -0.62 | 0.41 .. -0.62 | 0.28 |
| asap7 | logic cells | area | -0.61 | 0.85 .. -0.60 | 0.28 |
| sky130hd | FF count | area | 0.99 | (const at STAGES 0) 0.58..0.97 | 0.96 |
| asap7 | FF count | area | 0.99 | (const at STAGES 0) 0.71..0.96 | 0.96 |
| sky130hd | **c0 + a·logic + b·FF** (fit) | area | **0.99** | 0.41 0.62 0.71 0.93 0.97 0.98 | 0.97 |
| asap7 | **c0 + a·logic + b·FF** (fit) | area | **0.995** | 0.85 0.79 0.84 0.95 0.99 0.99 | 0.98 |

Fit (least squares per node, in-sample, 3 parameters): sky130hd
area = -2800 + 1.95·logic + 22.4·FF um2 (median abs error 2.4 %); asap7
area = -136 + 0.045·logic + 0.42·FF um2 (2.6 %). One FF costs ~11.5 (sky130)
/ ~9.3 (asap7) AIG logic cells.

Reading:
- **Depth ranks min period well** (rho 0.93-0.94 across the space), because
  STAGES dominates. Within one stage count it is weaker (0.51-0.94; worst at
  STAGES 3). Linear fit period ~ depth: sky130hd -195 + 102 ps/level, asap7
  46 + 9.0 ps/level; median error 9-11 %, max 74-100 % (outliers not yet
  examined).
- **Raw F1 cell count does not rank area** (0.27-0.29; logic cells alone
  anti-correlate, -0.6): area is dominated by FFs, and pipelined configs
  have *fewer* AIG logic cells (each stage's logic is smaller after yosys,
  guess: register boundaries stop sharing/duplication). With FFs weighted
  (3-parameter fit) F1 ranks area at 0.99. Within STAGES 0-2, where FF
  counts are equal or close, it is 0.41-0.85: F1 does not separate
  single-cycle PPG/RED/FINAL choices well, consistent with the 2b finding
  that those choices are 2-10 % and get rearranged by ABC.
- X1 criterion (rho >= 0.8 vs F2): met for period (raw depth) and for area
  only after a per-node fit from F2 data (feedback); not met within a fixed
  stage count.

**Screen check (indicative, in-sample).** If F2 evaluated configs in order
of fitted F1 area, among those whose fitted F1 period <= P x (1 + margin),
F2 evals until the ground-truth 1 % band is reached (`screen.py`,
`screen.out`). Assumes the search knows when it hit the band, so it is a
lower bound on cost; calibration uses the same data it is scored on.

| case | feasible pick | margin 0 % | 10 % | 25 % |
|---|---|---|---|---|
| asap7 200 | none | 3 configs predicted feasible | 4 | 11 |
| asap7 315 | yes | 2 | 4 | 6 |
| asap7 500 | yes | miss (59 screened) | 2 | 2 |
| asap7 800 | yes | miss (103) | 2 | 7 |
| asap7 1250 | yes | 3 | 4 | 4 |
| sky130hd 1600 | none | 3 | 4 | 11 |
| sky130hd 2500 | yes | miss (19) | 8 | 12 |
| sky130hd 4000 | yes | 2 | 2 | 2 |
| sky130hd 6300 | yes | miss (78) | 1 | 1 |
| sky130hd 10000 | yes | 2 | 7 | 11 |

With a 10 % margin every band is reached in <= 8 F2 evals (2b default
`local` + shortcut: ~21 per case), and both empty cases screen down to 4
candidates; at 0 % margin 4/8 cases miss. But reaching that order costs 144
F1 runs (~290 s, about 70 % of 144 F2 runs at sky130hd), so **the F1 screen
does not save tool time on mulN**; the saving needs the ranking from a
model that costs no tool run (3.2 operator estimates, F0), with F1/F2 only
for calibration.

**Verdict 3.1.** F1 depth is a good period ranker (0.93-0.94) and F1
logic + FF a good area ranker after a 3-parameter per-node fit (0.99), but
neither separates single-cycle operator choices within a stage count, and
F1 costs 1.4-2.1x less than F2 only. Implications for 3.2-3.5: the
estimator must be tool-free (operator model on Zuspec IR) to cut F2 evals
>= 3x; FF count must be in the area model with a per-node weight; the
period model needs a margin (~10 %) or a calibrated error bound before it
can prune or declare a case empty.

Open: period-fit outliers (74-100 % error) not examined; the screen check
is in-sample (no held-out calibration).

Status: 3.1 done 2026-12-15. **Stopped for owner review before 3.2** (owner
note 2026-12-15). The old 3.3 replay (successive halving on the 144-config
space) is dropped.

## 3.2 Operators re-characterised through the F2 flow (part 1: existing grid)

**How.** New `charact` target `orfs` (`packages/zuspec-synth/src/zuspec/synth/charact/targets/orfs.py`,
branch `gpform-sync`, uncommitted). It writes each operator design into
`examples/explore/rungs/designs/zc_<op>_<x>/` and runs the rung flow's `synth`
task (`dfm run synth`), i.e. the same liborfs `synth.tcl`, `extract_fa` + adder
map, `abc_speed.script` with `-D <period>`. It then times the netlist with
OpenSTA, zero wire, like F2. Synthesis is serialised by a lock because the
rundir is shared. ORFS flattens the design, so op area = combinational
area - the XOR fold after `y_q`; the fold is measured once per result width
on a design that only copies its operands into `y_q`. Techlibs:
`explore/results/phase3/techlibs/{sky130hd,asap7}-f2.yaml` (flow `orfs`,
ABC `-D 1000`). Command (repo root):

    direnv exec . python -m zuspec.synth.charact run --techlib explore/results/phase3/techlibs/sky130hd-f2.yaml -j 4 -w explore/results/phase3/charact/work_sky130hd -o explore/results/phase3/charact/sky130hd

Tool time: 93 s (sky130hd) and 169 s (asap7) for the 66 designs each.
Models: `proc/models/sky130hd-tt-f2.json`, `asap7-tt-f2.json` (copies in
`explore/results/phase3/charact/<node>/` with `measure-tt.json`). Register
bit (per-node FF weight, `reg.area`): sky130hd 5.33 and asap7 5.0 NAND2
equivalents. clk-to-q/setup: sky130hd 292/121 ps, asap7 66/13 ps. Every critical path
ends at `y_q`. This needed a fix in `report._yq`: ORFS names the flops
`y_q[0]$_DFF_P_`, which OpenSTA prints in braces.

**Compared with the old models** (`proc/models/<node>-tt.json`, liberty flow,
placement tier: `charact/compare_<node>.txt`), F2 carry chains are much slower.
F2's `extract_fa` maps adds and subtracts to ripple `fa` cells: sky130hd
add:64 takes 8.3 ns, against about 3.4 ns in the old model. Areas are within
about ±15 % for most ops; add:8 is the exception at 0.5x. These are the
netlists F2 actually builds, so the new models are the ones to use for F2.

**Spot-check of period sensitivity** (6 ops: add:32, sub:16, mul:16, mux:8,
eq:32, xor:16; `charact/spot_*`):
- asap7 at `-D 250` against 1000: identical netlists (same md5) and delays.
- sky130hd at `-D 5000` against 1000: identical except mux:8 (1740 against
  1105 ps; ABC uses a slower, 10 % smaller mux at the loose target) and add:32
  (+3.6 %).
- So a single ABC target per op is enough, as long as it is not loose. Keep
  `-D 1000`.

Op delay (ps, excluding clk-to-q/setup) and area (NAND2 eq., fold and
registers excluded), ABC `-D 1000`:

| op:x | sky130hd ps | sky130hd area | asap7 ps | asap7 area |
|---|---:|---:|---:|---:|
| add:8 | 2589 | 40 | 303 | 38.5 |
| add:16 | 3302 | 188 | 428 | 168.5 |
| add:32 | 5831 | 449 | 817 | 402 |
| add:64 | 8338 | 1030.67 | 1345 | 906.25 |
| and:2 | 136 | 13.333 | 19 | 12 |
| and:4 | 177 | 18.667 | 30 | 14 |
| and:8 | 173 | 34.667 | 70 | 30 |
| ashr:8 | 858 | 70.333 | 136 | 74 |
| ashr:16 | 1028 | 221.667 | 196 | 237.5 |
| ashr:32 | 1292 | 509 | 242 | 559.25 |
| eq:8 | 325 | 23 | 93 | 25.75 |
| eq:16 | 471 | 45.667 | 117 | 52.75 |
| eq:32 | 607 | 92.333 | 127 | 105.75 |
| lshr:8 | 848 | 57.667 | 142 | 69.5 |
| lshr:16 | 973 | 164.333 | 204 | 188.5 |
| lshr:32 | 1196 | 407 | 230 | 450.25 |
| mul:8 | 3372 | 202 | 496 | 205.5 |
| mul:16 | 6877 | 921.333 | 869 | 883 |
| mul:32 | 8881 | 3931.33 | 1382 | 3708.25 |
| mux:2 | 729 | 101 | 71 | 104.25 |
| mux:4 | 961 | 200.333 | 165 | 337.75 |
| mux:8 | 1105 | 552.333 | 186 | 682 |
| mux:16 | 1109 | 1001 | 199 | 1424.75 |
| mux:32 | 1269 | 2160.67 | 303 | 2963.25 |
| mux1:2 | 313 | 3 | 33 | 3.75 |
| mux1:4 | 480 | 6 | 71 | 10.5 |
| mux1:8 | 751 | 15 | 91 | 22.75 |
| mux1:16 | 885 | 32.667 | 170 | 49.25 |
| mux1:32 | 905 | 81.667 | 252 | 93.25 |
| or:2 | 274 | 13.333 | 18 | 12 |
| or:4 | 493 | 16 | 36 | 14 |
| or:8 | 315 | 34.667 | 82 | 30 |
| redand:8 | 170 | 4.333 | 70 | 3.75 |
| redand:16 | 316 | 8.333 | 94 | 8.75 |
| redand:32 | 678 | 18.333 | 100 | 16.75 |
| redand:64 | 515 | 35.667 | 128 | 34.75 |
| redor:8 | 315 | 4.333 | 81 | 3.75 |
| redor:16 | 353 | 8.333 | 110 | 8.75 |
| redor:32 | 641 | 18.333 | 120 | 16.75 |
| redor:64 | 855 | 35.333 | 155 | 34.75 |
| redxor:8 | 417 | 16.333 | 95 | 19.25 |
| redxor:16 | 606 | 35 | 127 | 41.25 |
| redxor:32 | 713 | 72.333 | 159 | 85.25 |
| redxor:64 | 861 | 147 | 191 | 173.25 |
| shl:8 | 771 | 57.333 | 144 | 67 |
| shl:16 | 929 | 173 | 210 | 187.75 |
| shl:32 | 1175 | 401.333 | 241 | 442.5 |
| slt:8 | 985 | 30.667 | 144 | 28.75 |
| slt:16 | 1137 | 89.333 | 168 | 82.5 |
| slt:32 | 1157 | 217 | 216 | 190.25 |
| sub:8 | 2615 | 54 | 279 | 38.5 |
| sub:16 | 2657 | 213.667 | 397 | 187.5 |
| sub:32 | 5709 | 477.333 | 922 | 396.75 |
| sub:64 | 8444 | 1020 | 1475 | 903 |
| table:3 | 470 | 23.667 | 85 | 26.5 |
| table:4 | 761 | 54.333 | 174 | 53 |
| table:5 | 1138 | 131 | 206 | 139.75 |
| table:6 | 1397 | 222 | 265 | 227.25 |
| ult:8 | 1156 | 34.667 | 153 | 29.5 |
| ult:16 | 992 | 96.667 | 208 | 84.5 |
| ult:32 | 1192 | 198.667 | 204 | 186.5 |
| xor:2 | 145 | 18.667 | 32 | 22 |
| xor:4 | 274 | 56 | 62 | 66 |
| xor:8 | 418 | 130.667 | 96 | 154 |
| xor:16 | 606 | 280 | 127 | 330 |
| xor:32 | 713 | 578.667 | 159 | 682 |

Still to do in 3.2: asymmetric mul, add/sub with carry-in, accumulator widths, fused chains (MAC, add->cmp).

## 3.2b Operator grid extended (asymmetric mul, carry-in, accumulator widths, fused chains)

New `charact` extra ops, measured only by the `orfs` target
(`charact/ops.py` `EXTRA_OPS`, `OrfsTarget.extra_ops = ORFS_EXTRA`):
`mul4/mul8/mul16` (x bits times n bits, full x+n product), `addc/subc`
(carry/borrow-in bit), `addw` (add at 20/24/40/48; the fit merges these into
`add`, `ops.MERGE`), `mac` (a*b+c, all x bits), `addult` ((a+b) < c, sum in x
bits), `pp4/pp8` (x-bit acc + x-bit a * n-bit slice, the folded-multiplier
step). 27 new designs; `--reuse` reran only those: sky130hd 53 s, asap7 99 s.
Models `proc/models/{sky130hd,asap7}-tt-f2.json` now carry ops `addc subc mac
addult mul4 mul8 mul16 pp4 pp8` (by width = x, linear) and an 8-point `add`.

Op delay, ps (after the monotonic clamp), sky130hd / asap7:

| op | x=8 | x=16 | x=32 | x=64 |
|---|---|---|---|---|
| add | 2589 / 303 | 3302 / 428 | 5847 / 820 | 8338 / 1346 |
| add 20/24/40/48 | sky130 3816, 5086, 6783, 6783* | asap7 531, 682, 951, 1066 | | |
| addc | 2960 / 314 | 3202 / 420 | 6334 / 881 | 9401 / 1469 |
| subc | 2356 / 314 | 3539 / 474 | 5083 / 879 | 7929 / 1354 |
| mul | 3372 / 496 | 6967 / 869 | 8912 / 1385 | |
| mac | 3442 / 516 | 7719 / 926 | 9268 / 1196 | |
| addult | 2770 / 327 | 4244 / 552 | 5434 / 906 | |
| mul4 (x by 4) | | 5280 / 666 | 7176 / 1088 | |
| mul8 (x by 8) | | 5675 / 746 | 8613 / 1192 | |
| mul16 (x by 16) | | | 8222 / 1267 | |
| pp4 (acc + x*4) | | 5807 / 689 | 7269 / 933 | |
| pp8 (acc + x*8) | | 5847 / 811 | 8342 / 1041 | |

\* sky130 add:48 measured 4868 ps (faster than add:40, 6767); the clamp lifts it.

Fused chains are much faster than the sum of their parts (ratio fused / sum):

| node | mac vs mul+add (8/16/32) | addult vs add+ult (8/16/32) |
|---|---|---|
| sky130hd | 0.57 / 0.75 / 0.63 | 0.74 / 0.95 / 0.77 |
| asap7 | 0.65 / 0.71 / 0.54 | 0.72 / 0.87 / 0.88 |

mac area is 0.94-1.04x mul+add (no area penalty or saving to speak of).

Findings:
- Summing op delays along a chain overstates it by 1.1-1.9x; the final add of
  a MAC is nearly free (it merges into the multiplier's adder tree). 3.3
  needs a chain correction, or fused ops looked up directly.
- Carry-in costs nothing measurable (addc within noise of add).
- An asymmetric x*n multiply is close to a square mul of x when n >= 8
  (mul8:32 0.86-0.97x of mul:32) and only somewhat cheaper for n=4 (0.76-0.81x); area
  scales with n as expected (mul4:32 ~ 1/4 of mul:32).
- pp4/pp8 (one folded step) are 0.86-1.10x mul4/mul8: the accumulate is absorbed.
- Add noise: sky130 single-seed points are non-monotone by up to ~1.9 ns
  (add:48 < add:40; sub:16 ~ sub:8). The asap7 curve is smooth.

## 3.3 Model checked against real stages (part 1: phase-0 designs)

Fresh F2 truth (the stored phase-0 F2 rows predate the ABC `-D` fix): noise
driver, k=3, sky130hd from 1500 ps, asap7 from 300 ps ->
`explore/results/phase3/stage/fixed_{sky130,asap7}_k3.json` (~2.6 min per node).
Model path = the hand-written critical chain of 0.7
(`explore/results/noise/delay_models.py`; crc fan-in 14), costed as
clk_to_q + sum(wire + op) + wire + setup. Script
`explore/results/phase3/stage_check.py` -> `stage/fixed_check.{out,json}`.
Old = the built-in liberty-flow models; F2 = the 3.2 models.

### sky130

| design | F2 ps | sky130hd-tt ps | err | sky130hd-tt-f2 ps | err |
|---|---|---|---|---|---|
| add32_ripple | 14925 | 10639 | -29 % | 6260 | -58 % |
| add32_ks | 5982 | 10639 | +78 % | 6260 | +5 % |
| mul16 | 8307 | 7837 | -6 % | 7380 | -11 % |
| crc32_8 | 2214 | 2556 | +15 % | 1847 | -17 % |
| skid32 | 3664 | 1911 | -48 % | 1574 | -57 % |
| gcd | 4302 | 7184 | +67 % | 3866 | -10 % |

sky130hd-tt: mean |err| 40 %, max 78 %

sky130hd-tt-f2: mean |err| 26 %, max 58 %

### asap7

| design | F2 ps | asap7-tt ps | err | asap7-tt-f2 ps | err |
|---|---|---|---|---|---|
| add32_ripple | 1105 | 1377 | +25 % | 899 | -19 % |
| add32_ks | 803 | 1377 | +71 % | 899 | +12 % |
| mul16 | 789 | 984 | +25 % | 948 | +20 % |
| crc32_8 | 227 | 531 | +134 % | 326 | +44 % |
| skid32 | 176 | 413 | +135 % | 196 | +11 % |
| gcd | 617 | 1048 | +70 % | 588 | -5 % |

asap7-tt: mean |err| 77 %, max 135 %

asap7-tt-f2: mean |err| 18 %, max 44 %

Findings:
- The F2 models cut the mean error from 40 % to 26 % (sky130) and from 77 %
  to 18 % (asap7). The old models were 1.7-2.4x high on asap7 throughout.
- add32_ripple is explicit gate-level ripple RTL: synthesis keeps the chain
  (sky130 14.9 ns), while the `add` op is what yosys makes of `+` (5.8-6.3 ns,
  close to add32_ks). The op model is right for `+`, not for hand-built
  arithmetic; the same holds for mulN, whose RTL is all bitwise gates.
- skid32 (an input-to-register path with `set_input_delay`) reads 57 % low on
  sky130; a guess, not checked: the input buffer and the fan-out to 32 select
  bits, which no op carries, dominate the path.
- crc32_8 (xor fan-in 14, then a select) is the largest asap7 error (+44 %);
  a guess, not checked: ABC merges the xor tree and the select.
- Too few designs (6 per node) for a Spearman to mean much; part 2 uses the
  144 mulN configs per node and pipelined stages.

## 3.3 part 2: gate-level stage model of the 144 mulN configs

mulN.v is bitwise gates, so `explore/results/phase3/mulN_model.py` rebuilds
its structure instead of using `mul`/`add`: PPG (and: 1 and2; booth: xor2,
and2, or2, xor2), NL carry-save levels (xor3 each), the final adder's G0/P0
plus AL prefix levels (and2+or2 each; ripple = 31 levels), output xor2.
Registers go where the RTL's `cut()` puts them (same weights: PPG 2, CSA 2,
prefix 1). Each stage costs clk_to_q + gate ops + setup from a DelayModel;
model period = max stage. Truth: per config, the lowest (target − median
WNS) over the five 2b.3 F2 targets per node. Fits: stage = c0 + a·gates
(+ b·Σlog2 fanout), critical stage re-picked each round, least squares
weighted by 1/truth (relative error). Fanout per level: PPG and 16, Booth 32,
CSA 2, Sklansky level l 2^l+1, others 2. Output:
`explore/results/phase3/mulN_model.json`.


| node | model | Spearman | mean abs err | concordant pairs (>1 %) |
|---|---|---|---|---|
| sky130hd | sky130hd-tt raw | 0.805 | 34.8 % | 0.807 of 10164 |
| sky130hd | sky130hd-tt-f2 raw | 0.778 | 31.3 % | 0.795 of 10164 |
| sky130hd | F2 scale fit (in-sample) | 0.778 | 28.4 % | 0.795 of 10164 |
| sky130hd | F2 scale fit (leave-one-PPG-out) | 0.724 | 32.5 % | 0.762 of 10164 |
| sky130hd | F2 scale fit (leave-one-RED-out) | 0.774 | 29.0 % | 0.793 of 10164 |
| sky130hd | F2 scale fit (leave-one-FINAL-out) | 0.674 | 48.2 % | 0.749 of 10164 |
| sky130hd | F2 scale+fanout fit (in-sample) | 0.844 | 26.6 % | 0.828 of 10164 |
| sky130hd | F2 scale+fanout fit (leave-one-PPG-out) | 0.791 | 29.9 % | 0.793 of 10164 |
| sky130hd | F2 scale+fanout fit (leave-one-RED-out) | 0.833 | 27.1 % | 0.821 of 10164 |
| sky130hd | F2 scale+fanout fit (leave-one-FINAL-out) | 0.707 | 47.2 % | 0.758 of 10164 |

sky130hd coef (c0 ps, a, b ps per fanout doubling): scale 1114.86, 1.00; scale+fanout 780.28, 0.62, 171.47; per-STAGES rho (scale+fanout) 0.45..0.83

| asap7 | asap7-tt raw | 0.83 | 25.7 % | 0.829 of 10111 |
| asap7 | asap7-tt-f2 raw | 0.833 | 25.9 % | 0.831 of 10111 |
| asap7 | F2 scale fit (in-sample) | 0.833 | 22.8 % | 0.831 of 10111 |
| asap7 | F2 scale fit (leave-one-PPG-out) | 0.754 | 27.2 % | 0.779 of 10111 |
| asap7 | F2 scale fit (leave-one-RED-out) | 0.832 | 23.2 % | 0.829 of 10111 |
| asap7 | F2 scale fit (leave-one-FINAL-out) | 0.749 | 35.5 % | 0.789 of 10111 |

Coefficients (scale+fanout): sky130 c0 780 ps, a 0.62, b 171 ps per fanout
doubling; asap7 c0 146 ps, a 0.72, b 7 ps. Per-STAGES Spearman (fit):
sky130 0.45..0.83, asap7 −0.06..0.91. Median fitted/F2 by final adder:
ripple 1.14/1.15, sklansky 0.65/0.74, ks 0.73/0.78, bk 0.85/0.92
(sky130/asap7).

Findings:
- Raw gate model, no fit: Spearman 0.78-0.83, mean error 26-35 %. Old and F2
  models rank alike: at gate level they differ little.
- The raw model's main error is fanout. Before the fanout term, raw/F2 was
  1.0-1.1 for ripple but 0.35-0.4 for unpipelined Sklansky on sky130 and
  ~0.5 for STAGES 0-2 overall: wide fanout (PPG 16-32, Sklansky up to 17)
  costs a lot on sky130, little on asap7 (b 171 vs 7 ps per doubling).
- With a 3-parameter fanout fit the target is met in-sample (0.84 sky130,
  0.86 asap7) and holds leaving out a reduction tree (0.83/0.85), but
  not leaving out an adder family (0.71/0.46): the adder families still
  differ by 1.6x in residual (Sklansky low, ripple high).
- Within one STAGES value, ranking is weak (down to 0.45 / −0.06): what the
  model ranks is mostly the stage count, which anything gets right.
- F1 logic depth (3.1) ranks the same configs better: 0.93/0.94. For choosing
  among single-cycle structures, run F1; the gate-level model is good enough
  to place cuts (balance stages), which is what 3.4 uses it for, not
  to pick an adder.

## 3.4a Model-chosen pipeline cuts for mulN W16

`mulN.v` takes an explicit cut list: `CUTA`/`CUTB` (bit bb of CUTA for global
boundary bb < 31, bit bb-31 of CUTB above; boundary 0 = after PPG, 1..NL after
each 3:2 level, NL+m after prefix level m). `CUTA = -1` (default) keeps the
fixed weighted-depth rule, so all earlier variants are unchanged; the
popcount must equal STAGES or elaboration fails on purpose (checked).

`explore/results/phase3/mulN_cuts.py` places the STAGES cuts per config and
node by min-max partition (DP over the T+2 segments) under the 3.3b fitted
stage model (`coef['scale+fanout']` in `mulN_model.json`). Output
`mulN_cuts.json` (`cuts`, `CUTA`, `CUTB`, `pred_ps`, `fixed_cuts`,
`fixed_pred_ps`, plus `tb` results).

| node | configs with cuts different from the fixed rule | predicted period gain (mean / max over those) |
|---|---|---|
| sky130hd | 115 of 144 (all 120 pipelined but 5) | 18.0 % / 43.5 % |
| asap7 | 104 of 144 | 7.7 % / 22.6 % |

Cuts are the same on both nodes for only 33 configs (24 of those are
STAGES = 0): the sky130 fit weights fanout more (b), so it moves cuts away
from wide-fanout levels (PPG, early Sklansky levels). Example: and/wallace/
sklansky STAGES 3: fixed [3, 5, 7], model [2, 6, 9], predicted 3797 -> 2621 ps
on sky130. The gains are model predictions only; 3.5 measures them in F2.

Testbench (`--tb`, iverilog, 20000 random + corners): 255 of 255 distinct
model-cut variants (both nodes) PASS; the default mulN still passes.

## 3.4b Folded 32-bit MAC (RTL variants; IR folding: plan only)

**Can `proc` lowering fold today?** Partly, not end to end. What exists in
`packages/zuspec-synth/src/zuspec/synth/proc/sched/sdc.py`: a kept loop
(`Loop.trip`) can stay rolled (`sdc:keep=1`), and `pick_unroll` chooses the
largest unroll `k` whose body fits one period, so a loop written as "for each
chunk of b: acc += a * chunk << shift" would come out as one pass per cycle,
which is folding. What is missing: (1) a transform that turns `acc += a * b`
into that chunk loop (the scheduler treats a multiply as one atomic op: "an op
alone over [the period] can't be scheduled"); (2) a requested fold factor
(`pick_unroll` picks `k` from the period; FOLD 1/2/4 needs `unroll_by` forced);
(3) cuts *inside* an operator (the SDC graph places edges between ops, never
inside a multiply's tree); (4) rolled-loop refusals: "rolled loop: body has a
nonblocking write or I/O", so the operand registers and acc must be written
as process variables. Estimate: (1)+(2) about 2 days, (3) another 2-3 (a
mul-expansion pass into PPG/CSA/prefix ops, then `sdc` costs each), plus the
front end to rung flow plumbing. Over the ~2 day limit, so **plan only**:

- P1 `mul_expand(op, ppg, red, final)`: a proc-IR pass that writes a multiply
  as its PPG rows, 3:2 levels and prefix levels (mirrors `mulN_core`), so the
  SDC engine and the delay model see the levels and can cut between them.
- P2 `fold(op, F)`: rewrite `acc += a*b` into a `Loop(trip=F)` over b chunks,
  operands latched before the loop; `sdc:keep=1,unroll=1` forced.
- P3 the cut DP of `mulN_cuts.py` becomes the SDC objective for these ops
  (min-max stage delay at a stage count, rather than min register bits).

**What 3.5 runs instead:** `examples/explore/rungs/designs/macN/` (hand RTL).
`macN.v`: acc (2W bits, wraps) += a*b, W=32; FOLD in 1/2/4 splits b into
FOLD chunks of 32/FOLD bits and reuses one `mulN_core` (32 wide, b
zero-extended from the chunk, so synthesis trims the unused rows) once per
cycle; the accumulator adds the product shifted by the chunk index (a shift
by a pipelined chunk tag). STAGES 0..5 registers inside the multiplier;
PPG/RED/FINAL and CUTA/CUTB pass through to `mulN_core` (copied into
`macN/mulN_core.v`; keep in sync with `mulN/mulN.v`). Operand registers are
the input registers (loaded every FOLD edges); acc is the output register.
Throughput 1/FOLD per cycle; latency FOLD + STAGES + 1 edges from load to sum.

Testbench (`macN/tb/`): one vector every FOLD edges, checks acc against the
running sum at the edge it is due, corner cases + 4000 random, mid-run reset.
`direnv exec . bash explore/results/phase3/macN_tb.sh`: all 18 FOLD x STAGES
(1,2,4 x 0..5) PASS 4008 checks. It fails on a latency off by one (FOLD 2,
STAGES 2 run with the tb's STAGES 1) and on a corrupted sum. yosys `synth`
elaborates (FOLD 4, STAGES 2) without warnings from the RTL.

**Cuts for macN:** the fixed weighted-depth rule. The 3.3b model
(`mulN_model.structure`) is for the square W16 tree; for macN the zero rows
of a folded core make the 3:2 levels half-adders or wires, which the model
does not track. Model cuts for macN need `structure()` to carry W and the
number of live rows per level (row-level zero tracking); not done. So the
cut comparison in 3.5 is on mulN W16 only; macN contributes the fold axis.

## 3.4c Variant spaces for the 3.5 sweep

Two designs, each with a space.json whose `derived` gives latency and
throughput per point (carried into every copy's `variant.json`):

- **macN** (3.4b): FOLD {1,2,4} x STAGES {0..5}, WIDTH 32; PPG/RED/FINAL
  fixed at the defaults (and, wallace, ks: "single-cycle operator choices
  fixed"). Derived `latency_cycles = FOLD + STAGES + 1`, `throughput = 1/FOLD`,
  `bits_per_cycle = 2*WIDTH/FOLD`. 18 points; two emitted copies (FOLD 4
  STAGES 2, FOLD 2 STAGES 5) pass their copied tb.
- **mulNc** (cut comparison): `designs/mulNc/` = mulN.v with the top renamed,
  made by `python3 explore/results/phase3/mulNc_make.py` (rerun after any
  mulN.v edit). Params as mulN (WIDTH fixed 16) plus CUTA/CUTB; `legal` is a
  set of tuples: the fixed rule (CUTA -1) for all 144 configs plus the model
  cuts of `mulN_cuts.json` (either node) where they differ: 359 points (215
  model). Derived `cut_rule` 'fixed' | 'model'. A separate design so mulN's
  space hash and its DB rows stay valid. Emitted pair booth4/dadda/ks
  STAGES 3: model cuts [0,4,7] (CUTA 145) vs fixed [2,4,6]: both PASS.
  The space does not know the node: 3.5 takes the model point for a node
  from `mulN_cuts.json[node][cfg]` (`CUTA`/`CUTB`) and its fixed twin.

## 3.5 Full-synthesis (F2) sweep of the phase-3 variants

Driver `explore/results/sweep/run3_5.sh` (resumable; status `run3_5.status`), F2 at-period,
k2=1 (F2 is deterministic), ~3.5 s/run, whole batch 55 min. Every legal point, no subset:
mulNc 359 pts at sky130hd 2500 / asap7 315; macN 18 pts at sky130hd 4000/6300/10000 and
asap7 500/800/1250. Outputs `explore/results/sweep/{mulNc,macN}3_<pdk>_at<P>.json`.
Analysis `python3 explore/results/phase3/cuts_cmp.py` -> `cuts_cmp.json`, `cuts_cmp.out`.
Achieved period = target - wns.

### Model cuts vs fixed rule (mulNc; pairs where the cuts differ)

| node | pairs | median gain | model better / worse / within 1% | predicted median gain | sign agrees | area |
|---|---|---|---|---|---|---|
| sky130hd @2500 | 115 | 6.7% (mean 10.4, -58..+66) | 68 / 43 / 4 | 16.5% | 72/115 | +2.2% |
| asap7 @315 | 104 | 6.2% (mean 12.2, -17..+61) | 68 / 25 / 11 | 7.9% | 79/104 | +0.7% |

By STAGES, median gain: sky130hd S1 14.3, S2 33.9, S3 -1.0, S4 -3.8, S5 -3.0;
asap7 S1 4.3, S2 5.0, S3 14.4, S4 2.6, S5 14.1. On sky130hd the model wins clearly for
shallow pipelines and loses slightly for deep ones (few pairs meet 2500, so not saturation).

Fronts on (achieved period, area), all configs: model cuts move the fastest point from
1914 to 1526 ps (sky130hd, -20%) and 223 to 180 ps (asap7, -19%), both and/wallace-or-dadda/
ks-or-sklansky S5 with CUTA=682 (every other boundary). Model-cut points: 15 of 33 front points
(sky130hd), 17 of 27 (asap7); fixed-front points dominated: 5/23 and 10/21. Caveat: mulNc
holds both nodes' model cuts, so a "model-cut" point at one node may be the other node's cut.

### macN (W32 MAC, FOLD x STAGES)

Achieved period does not depend on the target (same within 2% at all three targets).
sky130hd (ps): FOLD1 S0..5 13674 10338 12484 10807 10938 11047; FOLD2 16149 9452 13932 7816 7477
7670; FOLD4 15797 10228 14452 6821 7081 10275. asap7: FOLD1 1819 1448 1471 1353 1352 1282;
FOLD2 2016 1460 1796 1118 1073 1148; FOLD4 2102 1418 1415 1087 870 1135. Area falls with FOLD
(sky130hd S0: 39.5k / 25.6k / 18.1k um2). Open, for 3.6: STAGES=2 is worse than STAGES=1 for
every FOLD; FOLD=1 gains little past S1 (critical path likely outside the multiplier core:
the accumulate add or the fixed-rule cut placement); FOLD4 S5 regresses. Needs a
critical-path look before any verdict on folding.

### Evals to the front, early stop (replay; `python3 explore/results/phase3/evals_front.py` -> `evals_front.json/.out`)

Candidates per node = 144 fixed-rule pts + that node's own model cuts (sky130hd 259, asap7 248).
Ranking by the model's predicted period alone:
- Full (period, area) front: needs ~all evals (sky130hd 259/259, asap7 241/248; random order
  ~250/239). A period-only model cannot rank the slow/small end of the front; an area estimate
  per config (charact area of the operator mix) is needed for that.
- Fastest point: asap7 true best (180 ps) at model rank 5, a point within 5% at rank 1.
  sky130hd true best among own candidates (1914 ps, a fixed-rule point) at rank 69; within 5% at rank 13.
- Early stop ("nothing meets P" if min predicted * (1 - margin) > P): sky130hd model is
  optimistic, no false empty at any margin; asap7 gives false empties at margin 0 and 20%,
  safe from 30% (the model's mean abs error in 3.3b was ~30%).
- sky130hd's own model cuts lose at STAGES 3-5; its fastest overall point (1526 ps) uses the
  asap7 model's cut (CUTA=682, every other boundary) — the sky130hd stage model misplaces deep cuts.
- Noise floor: F2 is deterministic per seed (2b.3 spreads 0), so any difference is above it;
  the real noise is ABC's response to small netlist changes (pairs within 1%: 4 and 11).

## 3.6 Verdict: can operator estimates drive pipelining and folding?

### The macN anomaly (two F2 runs, sky130hd @6300, FOLD=1, default and/wallace/ks)

| variant | cuts (fixed rule) | WNS | critical path |
|---|---|---|---|
| S1 (`macN__v245ddb63`) | after reduction level 6 | -4.04 ns | `u_core.bnd[6]` reg -> acc[63] |
| S2 (`macN__v0cfe3e74`) | after levels 4 and 8 | -6.18 ns | `u_core.bnd[8]` reg -> acc[63] |

In both, the critical path is the last segment: the tail of the multiplier fused with
the 64-bit accumulate add (`acc <= acc + ps` in macN.v) and ends at acc[63]. In S2 that
segment is only the final adder plus the accumulate, yet it is the slower one: synthesis
merges the final carry-propagate add with the accumulate into a three-operand add and maps
it as long full-adder carry chains (12 `fa_1` COUT->COUT in series, then an a21o chain),
12.4 ns of the 6.3 ns budget. **The sum is in the critical path: the accumulate add.** The
fixed rule (and the stage model) divide only the multiplier and do not count the add that
follows it, so adding a stage moves work out of a segment that is not the limit, and
where the last cut lands decides how synthesis builds the fused add. FOLD=2/4 add the
chunk shift (`p << C*kl`) to the same segment. Not fixed here: the fix is to count the
accumulate in the cut rule or allow a cut after the final adder (a CUTA bit at boundary T
would do it without RTL change; latency +1).

### Verdict

- **Pipelining (cut placement): yes on asap7, mixed on sky130hd.** Model-placed cuts beat
  the fixed rule at equal stage count in 68 of 104 asap7 pairs (median +6.2%, worse in 25)
  and give the fastest multipliers on both nodes (-19/-20%). On sky130hd they win at 1-2
  stages (median +14/+34%) and lose 1-4% at 3-5 stages: the sky130hd stage model
  misplaces deep cuts (its fastest point uses the asap7 model's cut). The model is
  good enough to balance stages; it is not good enough to rank configs within one stage
  count (per-STAGES rho 0.45-0.83 sky130, down to -0.06 asap7; overall 0.84/0.86 with the
  fanout fit, so the rho >= 0.8 target is met only across stage counts).
- **Folding: area yes, period no.** Area falls with FOLD as expected (sky130hd S0 39.5k /
  25.6k / 18.1k um2), but period is set by the accumulate add and the shift that no operator
  estimate of the multiplier sees, so the stage model does not predict the folded MAC's
  period (STAGES=2 worse than 1 for every FOLD). A composite estimate needs the
  downstream operator (accumulate add, shift) in the stage it lands in.
- **F2 evals saved:** for the fastest point, many: asap7 true best at model rank 5 of 248
  (a point within 5% at rank 1); sky130hd within 5% at rank 13, true best at 69 of 259.
  For the whole (period, area) front, none: a period-only model needs ~all evals; an
  area estimate per config is needed. Early "nothing meets P" stop is safe only with a
  >= 30% margin (asap7 false empties below that).
- **New default:** place cuts with the stage model (asap7 model's cuts on both nodes are
  the best single choice seen); at 3+ stages on sky130hd also evaluate the fixed rule
  (F2 is ~3.5 s, so evaluating both cut sets costs little).
- **Next:** (1) count the operator after a pipelined block (accumulate, shift) in cut
  placement and recheck macN with a cut after the final adder; (2) add an area estimate
  per config so model ranking can recover the period/area front; then phase 4.
