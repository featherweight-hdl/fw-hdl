# Phase 4: architecture refinement from synthesis feedback (batch 7)

Plan: `exploration.md` §7 "Phase 4 steps". Priority change (owner,
2026-12-16): only 4.1 and 4.2 run in this batch; 4.3-4.7 are deferred until
the G-form/P-form front end to Zuspec IR exists.

## 4.1 Fix the phase-3 misses

### 4.1a Cut placement counts the operator after the pipelined block (macN)

Phase-3 finding (phase3.md §3.6): macN's critical path ends at acc[63], from
the last core cut through the final adder fused with the 64-bit accumulate
add; the cut model treated the segment after the last boundary as just the
output register. Boundary T (after the final adder) is already a legal cut in
`mulN_core.v` (`cut(bb)`, bb = 0..T).

Fix (`explore/results/phase4/macN_model.py`, -> `macN_model.json/.out`): the
3.3b mulN stage model at W32 (coef `scale+fanout` from phase 3), with the tail
segment replaced by the operator after the pipelined block: the chunk shift
(log2 FOLD mux levels) and the 2W-bit accumulate add, taken whole and unscaled
from the F2 operator model (`add` 64 bits: 8338 ps sky130hd, 1346 ps asap7).
Guess: for FOLD > 1 the zero rows of b are trimmed, so only nlev(C) CSA levels
are modelled as logic.

Predicted vs achieved period for the 18 phase-3 macN points (fixed cut rule,
best of the 3 phase-3 periods), mean abs error:

| node | old tail (`out` only) | with accumulate add | mulN stage model, usual (3.3b in-sample) |
|---|---|---|---|
| sky130hd | 66.9 % | 23.9 % | 26.6 % |
| asap7 | 70.8 % | 31.1 % | 22.7 % |

FOLD = 1 is predicted within ~5-10 %; FOLD > 1 is over-predicted (the shifted
add synthesises faster than a full 64-bit add; achieved is also non-monotone in
STAGES, e.g. sky130hd FOLD 2: S1 9452, S2 13932, S3 7816 ps).

Model cuts with the tail: the accumulate stage is the floor (add + overhead
~9.1-10.0 ns sky130hd, ~1.5 ns asap7), so the best placement is one register
at boundary T (after the core's final adder); further stages do not lower the
prediction and the model is indifferent where they go (it put them at
boundaries 0, 1, ...). New design `examples/explore/rungs/designs/macNt/`
(macN with CUTA = bit T + first S-1 boundaries; tb PASS for FOLD 1/2/4 x
S 1-3: `direnv exec . bash explore/results/phase4/macNt_tb.sh 1 2 3`).
F2 at the tightest phase-3 periods (`explore/results/sweep/macNt4_<node>_at<P>.json`):

| node @P | FOLD | S | tail-model cuts ps (area um2) | fixed rule ps (area) | predicted ps |
|---|---|---|---|---|---|
| sky130hd @4000 | 1 | 1 | 10834 (42872) | 10338 (44526) | 9118 |
| | 1 | 2 | 10592 (66344) | 12484 (47890) | 9118 |
| | 2 | 1 | 11763 (28233) | 9452 (27594) | 9543 |
| | 2 | 2 | 12462 (39123) | 13932 (30189) | 9543 |
| | 4 | 1 | 9702 (20161) | 10228 (19837) | 9968 |
| | 4 | 2 | 9938 (25788) | 14452 (20724) | 9968 |
| asap7 @500 | 1 | 1 | 1228 (580) | 1439 (594) | 1492 |
| | 1 | 2 | 1312 (970) | 1469 (655) | 1492 |
| | 2 | 1 | 1633 (391) | 1460 (382) | 1526 |
| | 2 | 2 | 1584 (585) | 1796 (438) | 1526 |
| | 4 | 1 | 1289 (302) | 1418 (300) | 1559 |
| | 4 | 2 | 1365 (394) | 1415 (317) | 1559 |

Findings:
- With the accumulate counted, macN's period is predicted within the stage
  model's usual error (mean 12.5 % sky130hd, 13.4 % asap7 on these 12 runs):
  **4.1a done-when met.**
- Moving the cut does not beat the floor: the best any placement reaches is
  the 64-bit accumulate add plus register overhead (sky130hd ~9.5-10.5 ns,
  asap7 ~1.2-1.3 ns). Tail-aware cuts win 7 of 12 (asap7 FOLD 1 S1 -15 %,
  FOLD 4 S1 -9 %; S2 always better than the poor fixed S2) and lose 3 by
  5-24 % (FOLD 2 S1 on both nodes), within the noise of a model at ~13 % error.
  The fix for the period is to change the accumulator (4.2), not the cuts.
- Indifferent extra cuts are expensive: S2 puts a register at boundary 0 (all
  W x W partial-product bits), +30-67 % area. Cut placement must break ties by
  fewest register bits (already the stated 4.3 objective).


### 4.1b Per-config area estimate

Script `phase4/evals_front_area.py` (pure replay, ~5 s; output `.out`/`.json`).
Area model per config: live register bits at the cuts (a row at CSA level l
taken as W+1..PW live bits wide, prefix boundaries 3 x PW; in/out regs added)
x the F2 model's `reg.area`, plus logic = per-bit gate areas (F2 op-model area
/ 8) x live bits per segment. Weights fitted per node by least squares on the
2b.3 fixed-rule sweep at the replay period (144 pts; a different data set from
the 3.5 replay it is scored on).

| node @ P | fit wf / wl / c | rho raw / fitted (2b.3) | mean err fitted | rho on 3.5 replay |
|---|---|---|---|---|
| sky130hd @2500 | 0.78 / -0.05 / 8775 um2 | 0.951 / 0.964 | 5.6 % | 0.953 |
| asap7 @315 | 0.98 / 0.02 / 106 um2 | 0.954 / 0.969 | 6.3 % | 0.960 |

- Area variation across configs is the register bits: the logic weight fits to
  ~0 (the logic is nearly the same for every config, so it folds into the
  constant). The raw sum is ~85 % off in absolute terms (op-model areas of
  bitwise words overcount gate-level logic) but ranks as well as the fit.

Evals to recover the true (achieved period, area) F2 front of the 3.5 replay
(sky130hd 259 candidates / 29 front pts; asap7 248 / 23):

| order | sky130hd full / 90 % / 50 % | asap7 full / 90 % / 50 % |
|---|---|---|
| random (mean, full) | 250 | 239 |
| predicted period only (phase 3) | 259 / 253 / 156 | 241 / 239 / 197 |
| Pareto layers of (pred period, pred area) | 225 / 190 / 74 | 212 / 172 / 75 |
| predicted area only | 234 / 217 / 48 | 228 / 204 / 43 |

- **4.1b result:** ranking by non-dominated layers of the two estimates cuts
  evals to 90 % of the front by 25-28 % and to half of it by 52-62 % vs
  period-only ranking; the full front still needs 85-87 % of all candidates
  (the last front points are slow, small configs whose predicted period is
  ranked badly). The area estimate is good enough (rho 0.95-0.96); the
  remaining loss is the period model's ~20 % error on the front's tail.

## 4.2 Carry-save accumulator for macN

Design `examples/explore/rungs/designs/macNcs/` (copy of macN, fixed-rule
cuts): the running sum is two 64-bit words updated by a 3:2 compressor (no
carry chain in the loop); `acc` comes out of a 2-stage read add split in
32-bit halves with the carry registered between them (+2 edges of latency).
Check: macN's self-checking tb with the latency shifted by 2
(`direnv exec . bash explore/results/phase4/macNcs_tb.sh`): all 18 FOLD x
STAGES PASS, 4008 checks each against the exact running sum, i.e. the same
output sequence as the plain accumulator (simulation equivalence; no formal
check). F2 sweep `sweep/run4_2.sh` (36 runs, ~3 min) at the most aggressive
phase-3 periods, compared with macN3 (fused add, same cuts):
`python3 explore/results/phase4/macNcs_cmp.py` (-> `macNcs_cmp.out`, combined
front in `macNcs_front.out`).

| node @ P | achieved period vs macN, same FOLD x STAGES | area vs macN | best period macN -> macNcs |
|---|---|---|---|
| sky130hd @4000 | median -24 % (range -42 % .. +16 %; slower in 3 of 18) | +10 .. +39 % | 6821 -> 6851 ps (area 25359 -> 49694) |
| asap7 @500 | median -34 % (range -50 % .. -7 %; faster in all 18) | +11 .. +44 % | 870 -> 780 ps (area 426 -> 645) |

- **Does it help?** Per config, yes: the loop no longer holds a 64-bit carry
  chain, so the shallow configs (STAGES 0-2) gain most (-20..-50 %), the
  macNt "64-bit add floor" of 4.1a is gone (macNcs reaches 7.0-7.3 ns /
  0.8 ns at S3+). For the best reachable period: asap7 -10 % (780 ps, and
  macNcs owns the whole fast end of the combined front: 6 of 11 front pts,
  everything below 870 ps); sky130hd no gain (macN FOLD 4 S3 already reaches
  6.8 ns at half the area; no macNcs point is on the sky130hd front).
- **Cost:** +10-44 % area: 2 x 64 state bits instead of 64, the read-add
  registers, and the 3:2 logic; worst at FOLD 4 (small multiplier, so the fixed
  overhead weighs more).
- **Redundant form kept?** Yes by construction: the sum and carry words are
  separate registers and the flow does no retiming, so yosys/ABC cannot merge
  them back into one adder; the loop-path gain above confirms it.
- Caveat on 4.1a's "64-bit add floor" (~9.5-10.5 ns sky130hd): it held for
  the S1/S2 runs there, but fused-add macN FOLD 4 S3/S4 reaches 6.8-7.1 ns
  (and FOLD 2 S3-S5 7.5-7.8 ns) at 4000 ps. With 3+ stages, synthesis seems to
  pull part of the add's work into earlier stages (unverified; paths not read).
- What limits macNcs now (guess, critical paths not read): the multiplier
  stage or the 32-bit half of the read add; a 4-way split read add or more
  STAGES would show which. That belongs to the deferred 4.3 work.
