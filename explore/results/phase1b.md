# Phase 1b results: capability score and period sweep

Spec: `exploration.md` §7 "Phase 1b". Steps 1b.1-1b.6.

## 1b.1 Capability per variant (latency, throughput)

Every phase-1 space now has capability formulas in `space.json` "derived"
(Python over the parameters, no tools). They are written into each copy's
`variant.json`, onto the DB `variant.capability` column (all 367 existing
copies and perturbed copies backfilled), and into the stored `qor.json`
under `capability` for new evaluations (zuspec-synth 35fac9f).

Conventions: `latency_cycles` = clock edges from the edge that samples an
input to the edge after which the result is visible (input and output
registers count). `throughput` = transfers per cycle, steady state, on the
slowest channel. All readies held high.

| Design | latency_cycles | throughput | other |
|---|---|---|---|
| addN | 2 (in + out reg) | 1 | |
| mulN | 2 + STAGES | 1 | bits_per_cycle 2*WIDTH (as before) |
| crcN | 3 (in reg, state, out reg) | 1 | bits_per_cycle DW |
| axireg | max over AW/AR, W/R, B: 0 bypass, 1 simple or skid | min over channels: 0.5 if a channel is REG_TYPE 1 (simple buffer), else 1 | data_throughput: 0.5 if DATA_REG_TYPE 1 |
| axififo | 3 (W beat in -> out) | 1 | aw/ar_wait_beats_max: DEPTH if WRITE/READ_DELAY else 0 |

### Sim check (measured vs derived)

Probes: `explore/results/phase1b/probe/` (`run_dp.sh`, `run_axi.sh`, run with
`direnv exec .`); raw lines in `dp_measured.txt`, `axi_measured.txt`.

| Config | derived | measured |
|---|---|---|
| addN W=16, 64 | lat 2, 1/cycle | lat 2, new result every cycle (40-cycle stream checked) |
| mulN W=12 STAGES 0/1/2/3 | lat 2/3/4/5, 1/cycle | 2/3/4/5, every cycle |
| crcN DW 1/8/32/64 | lat 3 | 3 |
| axireg DATA=0 (ADDR=1) | W lat 0, W 1/cycle; AW lat 1 | W 0, 1.000; AW 1 |
| axireg DATA=1 | lat 1, W 0.5/cycle | lat 1, 16 beats in 31 cycles (0.516 -> 0.5 steady) |
| axireg DATA=2 | lat 1, 1/cycle | lat 1, 1.000 |
| axireg B=0/1/2 | B lat 0/1/1 | 0/1/1 |
| axififo DEPTH 4/16, WRITE_DELAY 0 | W lat 3, 1/cycle, AW not held | W 3, 1.000, AW 0 (bypass) |
| axififo DEPTH 4, WRITE_DELAY 1 (16-beat burst) | AW held <= DEPTH beats | AW after 5 edges (FIFO full) |
| axififo DEPTH 16, WRITE_DELAY 1 (16-beat burst) | AW held <= DEPTH beats | AW after 17 edges (burst stored) |

Not measured: READ_DELAY (ar_wait_beats_max by symmetry with the write
side), axireg AR/R channels (tied to ADDR/DATA, same RTL module type as
AW/W). The axireg `latency_cycles` and `throughput` are worst-channel
figures; a burst-only workload sees `data_throughput`.

Consequence for 1b.2: axireg's phase-1 pick on both nodes, for every
objective (`explore/results/phase1/picks.json`), is ADDR=0, DATA=0, B=1:
everything bypassed except a simple buffer on B. That is the smallest
legal point, it registers almost nothing (latency 1 only on B), and its
worst-channel throughput is 0.5 (one write response every 2 cycles), while
data_throughput is 1. Under "meet latency/throughput, then least area" the
pick depends on which throughput the target names; 1b.2 must say.

## 1b.2 Picks under "meet targets, then least area"

Offline from the phase-1 sweep JSONs (no tool runs). `fronts.py --target
NAME:KEY_min=V,KEY_max=V` keeps the points meeting every bound (KEY: a
capability from the copy's `variant.json` "derived", or `period`, `time` =
period/bits_per_cycle, `latency_ps` = latency_cycles x period;
`period_max=sweep` = the sweep's own period), then least F3 area with ties in
the F3 area band. The F2 pick over all points is shown too, flagged "(no F3)"
when F3 was never run on it. Full tables: `phase1b/picks/<d>.md`, JSON
`phase1b/picks/<d>.json`. Periods below are F3 median min period.

```
direnv exec . python -m zuspec.synth.explore.fronts --json explore/results/phase1b/picks/axireg.json \
  explore/results/sweep/axireg_sky130hd_1500.json explore/results/sweep/axireg_asap7_400.json \
  --target "tp1:throughput_min=1" --target "dtp1:data_throughput_min=1" [..]
```

### axireg (the case 1b.1 flagged)

| node | objective | meet F3/F2 | new pick | old area pick |
|---|---|---|---|---|
| sky130hd | throughput (worst channel) >= 1 | 0/7 | none on F3; F2: ADDR0/DATA0/B2 (skid on B), F2 area 1972 vs 1613 (+22 %), period 1228 | ADDR0/DATA0/B1 |
| sky130hd | data_throughput >= 1 | 1/17 | ADDR0/DATA0/B1 (= old) | ADDR0/DATA0/B1 |
| sky130hd | period <= 1500 | 1/2 | ADDR0/DATA0/B1, 950 ps | ADDR0/DATA0/B1 |
| asap7 | throughput >= 1 | 0/7 | none on F3; F2: ADDR0/DATA0/B2, F2 area 25 vs 18 (+39 %), period 146 | ADDR0/DATA0/B1 |
| asap7 | data_throughput >= 1 | 3/17 | ADDR0/DATA0/B1 (= old) | ADDR0/DATA0/B1 |

The old pick is right if only data bandwidth matters (the simple buffer is
on B, which carries one response per burst); if every channel must take a
beat per cycle the pick moves to a skid buffer on B. That point was off the
unconstrained front, so it has no F3: 1b.3 must run F3 on per-objective
fronts, not only on the area/time front.

### Other designs

| design | node | objective | new pick (F3) | old area pick |
|---|---|---|---|---|
| addN W16/32/64 | sky130hd | period <= 1500 | none meet (0 points) | ripple |
| addN W16 | asap7 | period <= 400 | ks, 383 ps | ripple |
| addN W16 / W32 / W64 | asap7 | latency <= 2 ns | ripple (ties sklansky, bk) / sklansky / ks | ripple / bk / ripple |
| mulN W8, W16 | both | latency <= 2 or 3 cycles | array STAGES=0 (= old) | array STAGES=0 |
| mulN W8 / W16 | asap7 | period <= 400 | array STAGES=2, 324 ps (F2: wallace STAGES=1) / wallace STAGES=3, 282 ps | array STAGES=0 |
| mulN | both | latency <= 3 and period <= sweep | none on F3 (asap7 W8 F2: wallace STAGES=1) | array STAGES=0 |
| crcN | sky130hd | time/bit <= 300 / 120 / 30 ps | DW=8 / DW=32 / none | DW=1 |
| crcN | asap7 | time/bit <= 120 or 30 ps / 10 ps | DW=8 / none | DW=1 |
| axififo | both | no AW/AR wait | DEPTH=4, no delays (= old) | same |
| axififo | sky130hd | period <= 1500 | none meet | DEPTH=4, no delays |

Findings:
- Capability targets change the pick for axireg (worst-channel throughput),
  crcN (bandwidth -> wider DW) and mulN/addN under a period or ns-latency
  target; latency in cycles alone changes nothing (the area pick already has
  the fewest stages).
- Most period targets equal to the sweep period are met by few or no points
  (sky130hd 1500 ps: addN 0, mulN 0, axififo 0). The min period is what one
  synthesis at the sweep target reached; a config might meet a looser target
  if synthesised for it, so single-period picks are pessimistic. This is what
  the 1b.3 period sweep is for.

## 1b.3 Period sweep

### Batch A: addN, mulN, crcN

Mode: `sweep.py --at-period` (zuspec-synth fb7341c): every config is
synthesised at the target period P (no bisection), F2 k = 3, a point is
feasible if most replicates meet P; F3 k = 5 at P on the per-period front
points. `--prior` skips configs whose phase-1 F2 min period is > 1.25 P
(counted as "skipped" = known infeasible). Wall-clock timeout 600 s per tool
run (DB status `timeout`). Script `explore/results/sweep/run1b3.sh`, outputs
`explore/results/sweep/<d>_<pdk>_at<P>.json`; table from
`python3 explore/results/phase1b/tab1b3.py` (tool min = sum of row runtimes).

| design | node | period ps | evaluated | skipped | feasible | timeouts | F3 pts | tool min |
|---|---|---|---|---|---|---|---|---|
| addN | asap7 | 315 | 1 | 19 | 0 | 0 | 0 | 0 |
| addN | asap7 | 500 | 7 | 13 | 2 | 0 | 2 | 3 |
| addN | asap7 | 800 | 12 | 8 | 9 | 0 | 9 | 9 |
| addN | asap7 | 1250 | 15 | 5 | 14 | 0 | 14 | 14 |
| addN | asap7 | 2000 | 20 | 0 | 18 | 0 | 18 | 20 |
| **addN** | **asap7** | all (5) | 55 | 45 | 43 | 0 | 43 | 46 |
| addN | sky130hd | 4000 | 2 | 18 | 0 | 0 | 0 | 0 |
| addN | sky130hd | 6300 | 8 | 12 | 5 | 0 | 5 | 3 |
| addN | sky130hd | 10000 | 12 | 8 | 11 | 0 | 11 | 5 |
| addN | sky130hd | 16000 | 17 | 3 | 15 | 0 | 15 | 7 |
| addN | sky130hd | 25000 | 20 | 0 | 20 | 0 | 20 | 11 |
| **addN** | **sky130hd** | all (5) | 59 | 41 | 51 | 0 | 51 | 26 |
| crcN | asap7 | 125 | 1 | 3 | 0 | 0 | 0 | 0 |
| crcN | asap7 | 160 | 1 | 3 | 1 | 0 | 1 | 1 |
| crcN | asap7 | 200 | 2 | 2 | 1 | 0 | 1 | 1 |
| crcN | asap7 | 315 | 2 | 2 | 2 | 0 | 2 | 2 |
| crcN | asap7 | 500 | 3 | 1 | 3 | 0 | 3 | 3 |
| crcN | asap7 | 630 | 4 | 0 | 3 | 0 | 3 | 3 |
| crcN | asap7 | 800 | 4 | 0 | 4 | 0 | 4 | 4 |
| **crcN** | **asap7** | all (7) | 17 | 11 | 14 | 0 | 14 | 15 |
| crcN | sky130hd | 1600 | 2 | 2 | 1 | 0 | 1 | 1 |
| crcN | sky130hd | 2000 | 2 | 2 | 2 | 0 | 2 | 1 |
| crcN | sky130hd | 2500 | 2 | 2 | 2 | 0 | 2 | 1 |
| crcN | sky130hd | 3200 | 3 | 1 | 2 | 0 | 2 | 1 |
| crcN | sky130hd | 4000 | 3 | 1 | 3 | 0 | 3 | 1 |
| crcN | sky130hd | 5000 | 4 | 0 | 3 | 0 | 3 | 2 |
| crcN | sky130hd | 6300 | 4 | 0 | 4 | 0 | 4 | 2 |
| **crcN** | **sky130hd** | all (7) | 20 | 8 | 17 | 0 | 17 | 8 |
| mulN | asap7 | 200 | 2 | 22 | 1 | 0 | 1 | 1 |
| mulN | asap7 | 315 | 7 | 17 | 5 | 0 | 5 | 6 |
| mulN | asap7 | 500 | 16 | 8 | 14 | 0 | 14 | 15 |
| mulN | asap7 | 800 | 23 | 1 | 21 | 0 | 21 | 24 |
| mulN | asap7 | 1250 | 24 | 0 | 23 | 0 | 23 | 26 |
| **mulN** | **asap7** | all (5) | 72 | 48 | 64 | 0 | 64 | 71 |
| mulN | sky130hd | 1600 | 2 | 22 | 0 | 0 | 0 | 0 |
| mulN | sky130hd | 2500 | 3 | 21 | 2 | 0 | 2 | 1 |
| mulN | sky130hd | 4000 | 13 | 11 | 7 | 0 | 7 | 4 |
| mulN | sky130hd | 6300 | 22 | 2 | 19 | 0 | 19 | 10 |
| mulN | sky130hd | 10000 | 23 | 1 | 23 | 0 | 23 | 12 |
| **mulN** | **sky130hd** | all (5) | 63 | 57 | 51 | 0 | 51 | 28 |

Points (config x period) per node: addN 20 x 5 = 100, mulN 24 x 5 = 120,
crcN 4 x 7 = 28.

Findings:
- No tool run timed out (0 timeouts on all 12 design/node pairs).
- The lowest period is below every config's reach for
  addN (asap7 315, sky130hd 4000), mulN sky130hd 1600 and crcN asap7 125
  (0 feasible); mulN asap7 200 and crcN sky130hd 1600 have 1 feasible point.
  The grid spans "nothing meets it" to "everything meets it" on every pair.
- Tool time per node stays near the ~1 h budget: addN 46/26 min,
  mulN 71/28 min (asap7/sky130hd), crcN 15/8 min.
- All configs pass their testbenches (addN 20, mulN 32 incl. widths, crcN 4).

Drops (recorded): crcN has only 4 configs (DW 1/8/32/64), so 28 points per
node, below the 100-point target; accepted rather than adding a CRC-width
parameter (new RTL + tb). No widths or periods were dropped for time.

### Batch B: axireg, axififo

Script `explore/results/sweep/run1b3b.sh` (skips periods already done), same
mode as batch A. The 1b.2 axireg pick with a B-channel skid
(ADDR_REG_TYPE=0, DATA_REG_TYPE=0, B_REG_TYPE=2, "B2") is also swept alone
with `--fix` so it always gets F3 k = 5 (`<d>_<pdk>_at<P>_B2.json`).

| design | node | period ps | evaluated | skipped | feasible | timeouts | F3 pts | tool min |
|---|---|---|---|---|---|---|---|---|
| axififo | asap7 | 200 | 1 | 11 | 1 | 0 | 1 | 1 |
| axififo | asap7 | 315 | 6 | 6 | 3 | 0 | 3 | 8 |
| axififo | asap7 | 500 | 6 | 6 | 6 | 0 | 6 | 13 |
| axififo | asap7 | 800 | 12 | 0 | 12 | 0 | 12 | 26 |
| **axififo** | **asap7** | all (4) | 25 | 23 | 22 | 0 | 22 | 48 |
| axififo | sky130hd | 2500 | 0 | 12 | 0 | 0 | 0 | 0 |
| axififo | sky130hd | 4000 | 2 | 10 | 2 | 0 | 2 | 3 |
| axififo | sky130hd | 5000 | 7 | 5 | 2 | 0 | 2 | 4 |
| axififo | sky130hd | 6300 | 11 | 1 | 10 | 0 | 10 | 11 |
| axififo | sky130hd | 8000 | 12 | 0 | 12 | 0 | 12 | 13 |
| **axififo** | **sky130hd** | all (5) | 32 | 28 | 26 | 0 | 26 | 31 |
| axireg | asap7 | 100 | 7 | 19 | 0 | 0 | 0 | 1 |
| axireg | asap7 | 115 | 9 | 17 | 7 | 0 | 7 | 7 |
| axireg | asap7 | 130 | 26 | 0 | 11 | 0 | 11 | 14 |
| axireg | asap7 | 150 | 26 | 0 | 16 | 0 | 16 | 18 |
| axireg | asap7 | 175 | 26 | 0 | 26 | 0 | 26 | 28 |
| **axireg** | **asap7** | all (5) | 94 | 36 | 60 | 0 | 60 | 69 |
| axireg | sky130hd | 1000 | 2 | 24 | 0 | 0 | 0 | 0 |
| axireg | sky130hd | 1600 | 11 | 15 | 2 | 0 | 2 | 2 |
| axireg | sky130hd | 2500 | 17 | 9 | 11 | 0 | 11 | 6 |
| axireg | sky130hd | 4000 | 26 | 0 | 25 | 0 | 25 | 13 |
| **axireg** | **sky130hd** | all (4) | 56 | 48 | 38 | 0 | 38 | 20 |
| axireg_B2 | asap7 | 100 | 1 | 0 | 0 | 0 | 0 | 0 |
| axireg_B2 | asap7 | 115 | 1 | 0 | 0 | 0 | 0 | 0 |
| axireg_B2 | asap7 | 130 | 1 | 0 | 1 | 0 | 1 | 1 |
| axireg_B2 | asap7 | 150 | 1 | 0 | 1 | 0 | 1 | 1 |
| axireg_B2 | asap7 | 175 | 1 | 0 | 1 | 0 | 1 | 1 |
| **axireg_B2** | **asap7** | all (5) | 5 | 0 | 3 | 0 | 3 | 4 |
| axireg_B2 | sky130hd | 1000 | 1 | 0 | 0 | 0 | 0 | 0 |
| axireg_B2 | sky130hd | 1600 | 1 | 0 | 1 | 0 | 1 | 0 |
| axireg_B2 | sky130hd | 2500 | 1 | 0 | 1 | 0 | 1 | 0 |
| axireg_B2 | sky130hd | 4000 | 1 | 0 | 1 | 0 | 1 | 0 |
| **axireg_B2** | **sky130hd** | all (4) | 4 | 0 | 3 | 0 | 3 | 1 |

B2 pick per period (`python3 explore/results/phase1b/tabB2.py`):

| node | period ps | F2 met/k | F2 wns ps | F2 area um2 | F3 met/k | F3 wns ps | F3 area um2 |
|---|---|---|---|---|---|---|---|
| asap7 | 100 | 0/3 | -24 | 25 | - | - | - |
| asap7 | 115 | 0/3 | -9 | 25 | - | - | - |
| asap7 | 130 | 3/3 | 6 | 25 | 0/5 | -2 | 17 |
| asap7 | 150 | 3/3 | 26 | 25 | 5/5 | 15 | 17 |
| asap7 | 175 | 3/3 | 51 | 25 | 5/5 | 31 | 16 |
| sky130hd | 1000 | 0/3 | -227 | 1972 | - | - | - |
| sky130hd | 1600 | 3/3 | 373 | 1972 | 5/5 | 217 | 684 |
| sky130hd | 2500 | 3/3 | 1168 | 1972 | 5/5 | 903 | 669 |
| sky130hd | 4000 | 3/3 | 2252 | 1972 | 5/5 | 2103 | 669 |

Findings:
- No timeouts on any batch-B run.
- axireg has 27 configs, 26 legal; at most 26 evaluated per period
  (26 x 5 = 130 points on asap7, 26 x 4 = 104 on sky130hd).
- axififo sky130hd 2500: all 12 configs skipped as known infeasible from
  phase 1 (min period > 1.25 x 2500); the grid still spans 0 -> 12/12
  feasible (2500 -> 8000). axififo asap7 spans 1 -> 12/12 (200 -> 800).
- B2 pick: sky130hd fails 1000, meets 1600/2500/4000 (F2 3/3, F3 5/5).
  asap7 fails 100/115; at 130 it meets in F2 (wns +6 ps) but fails all 5 F3
  runs by 2 ps, so F2 would accept a point that place-and-resize rejects;
  meets 150/175 in both.
- F2 area of B2 is about 3x its F3 area (sky130hd 1972 vs ~670 um2, asap7 25
  vs 17). Not a bug: it holds for every ADDR0/DATA0 (pass-through) config in
  the phase-1 sweep too (B1: F2 1613 vs F3 319 um2; cells 194 vs 30). The
  F2 netlist keeps one buffer per feed-through net; ORFS floorplan runs
  `remove_buffers`, so F3 counts only the real logic. For pass-through-heavy
  designs, rank by F3 area; F2 area overstates them. Configs that register
  channels go the other way (F3 > F2 from repair buffers).
- Tool time: axireg 69/20 min (asap7/sky130hd), axififo 48/31 min.
- All axireg (27) and axififo (12) variant testbenches pass (rerun after batch B).

## 1b.4 Does the pick change with period?

> **Superseded for addN and mulN (phase 2, step 2.0).** These numbers came from a flow
> in which ABC never saw the clock period, so every run was sized for best delay.
> The addN/mulN sweeps are being rerun after the liborfs fix (pre-fix JSONs:
> `explore/results/sweep/prefix_abcD/`). See `explore/results/phase2.md` §2.0.

`python3 explore/results/phase1/verdict.py --period` (reads the 1b.3
`<d>_<pdk>_at<P>.json`, not `_B2`; full per-group table with the pick at
every period: [phase1b/verdict_period.md](phase1b/verdict_period.md)).
Per (design, node, width group, objective, rung): at each period, the
least-area point that meets the period (majority of replicates) and the
objective, ties within the 1 % area band. Objectives: "area" (meet P only),
plus the 1b.2 capability targets restated per period: axireg worst-channel
throughput >= 1; axififo no AW/AR wait; crcN bandwidth (DW x 1000 / P bits/ns)
>= 2 and 8 (sky130hd) or 10 and 50 (asap7); mulN latency (STAGES + 2 cycles
x P) <= 16 ns (sky130hd) or 2.5 ns (asap7). "differs": two periods whose
picks do not tie each other. "reranks": a pick at one period is still
feasible at another but no longer best there (the ranking itself moves, not
only feasibility).

| design | node | objective | F | n | differs | reranks |
|---|---|---|---|---|---|---|
| addN | asap7 | area | F2 | 5 | 5 | 5 |
| addN | asap7 | area | F3 | 5 | 5 | 5 |
| addN | sky130hd | area | F2 | 5 | 5 | 5 |
| addN | sky130hd | area | F3 | 5 | 5 | 5 |
| axififo | asap7 | area | F2 | 3 | 0 | 0 |
| axififo | asap7 | area | F3 | 3 | 0 | 0 |
| axififo | asap7 | no AW/AR wait | F2 | 3 | 0 | 0 |
| axififo | asap7 | no AW/AR wait | F3 | 3 | 0 | 0 |
| axififo | sky130hd | area | F2 | 3 | 0 | 0 |
| axififo | sky130hd | area | F3 | 3 | 0 | 0 |
| axififo | sky130hd | no AW/AR wait | F2 | 3 | 0 | 0 |
| axififo | sky130hd | no AW/AR wait | F3 | 3 | 0 | 0 |
| axireg | asap7 | area | F2 | 1 | 0 | 0 |
| axireg | asap7 | area | F3 | 1 | 0 | 0 |
| axireg | asap7 | tp>=1 | F2 | 1 | 0 | 0 |
| axireg | asap7 | tp>=1 | F3 | 1 | 0 | 0 |
| axireg | sky130hd | area | F2 | 1 | 0 | 0 |
| axireg | sky130hd | area | F3 | 1 | 0 | 0 |
| axireg | sky130hd | tp>=1 | F2 | 1 | 0 | 0 |
| axireg | sky130hd | tp>=1 | F3 | 1 | 0 | 0 |
| crcN | asap7 | area | F2 | 1 | 0 | 0 |
| crcN | asap7 | area | F3 | 1 | 0 | 0 |
| crcN | asap7 | bw>=10b/ns | F2 | 1 | 0 | 0 |
| crcN | asap7 | bw>=10b/ns | F3 | 1 | 0 | 0 |
| crcN | asap7 | bw>=50b/ns | F2 | 1 | 1 | 0 |
| crcN | asap7 | bw>=50b/ns | F3 | 1 | 1 | 0 |
| crcN | sky130hd | area | F2 | 1 | 0 | 0 |
| crcN | sky130hd | area | F3 | 1 | 0 | 0 |
| crcN | sky130hd | bw>=2b/ns | F2 | 1 | 1 | 1 |
| crcN | sky130hd | bw>=2b/ns | F3 | 1 | 1 | 1 |
| crcN | sky130hd | bw>=8b/ns | F2 | 1 | 1 | 0 |
| crcN | sky130hd | bw>=8b/ns | F3 | 1 | 0 | 0 |
| mulN | asap7 | area | F2 | 3 | 3 | 3 |
| mulN | asap7 | area | F3 | 3 | 3 | 3 |
| mulN | asap7 | lat<=2.5ns | F2 | 3 | 3 | 2 |
| mulN | asap7 | lat<=2.5ns | F3 | 3 | 3 | 2 |
| mulN | sky130hd | area | F2 | 3 | 3 | 3 |
| mulN | sky130hd | area | F3 | 3 | 3 | 3 |
| mulN | sky130hd | lat<=16ns | F2 | 3 | 2 | 0 |
| mulN | sky130hd | lat<=16ns | F3 | 3 | 2 | 0 |

Findings:
- Yes for the datapath spaces: under "meet P, least area" the pick differs and
  reranks with period in every addN (5/5) and mulN (3/3) width group, on both
  nodes. Tight periods pick the fast structure, loose ones the small one
  (addN sky130hd W32: ks @6300 -> sklansky @10000 -> ripple @16000/25000;
  mulN asap7 W8: wallace STAGES=3 @200/315 -> array STAGES=1 @500 -> array
  STAGES=0 @800+). A single-period pick (phase 1) fixes one point on this
  curve; the period is a required input of the score.
- No for crcN, axireg, axififo asap7 under "area": the smallest config
  (crcN DW=1, axireg ADDR0/DATA0/B1, axififo DEPTH=4 no delays) wins at
  every period where it is feasible; period only decides feasibility.
  axireg under throughput >= 1 is likewise stable (B2 skid at every
  feasible period).
- Verdict: the period changes the pick where the space trades speed for
  area (addN, mulN: all groups), and where a capability target is stated in
  time units (crcN bandwidth, mulN ns latency); it does not where the
  options trade capability for area (crcN, axireg, axififo under fixed
  requirements).
- Capability targets bring period dependence back for crcN: at a fixed
  bandwidth, a looser period needs a wider word (sky130hd >= 2 b/ns: DW=8 at
  2000-4000, DW=32 at 5000/6300). mulN under a ns latency budget: the
  stage count falls as P grows (asap7 W12: STAGES 3 -> 2 -> 0, then array).
- axififo is grouped by DEPTH (a capacity requirement, not a free choice;
  ungrouped, DEPTH=64 at ~193k um2 "won" at sky130hd 4000/5000 only because
  nothing smaller met those periods). Per DEPTH the pick is no delays at
  every period on both nodes: stable. Odd but recorded: on sky130hd DEPTH=64
  meets 4000 while DEPTH=4/16 fail 5000 (open; guess: shallow FIFOs use a
  register-file read mux on the critical path, deep ones a different
  structure).
- F2 and F3 give the same differs/reranks verdict in 19 of 20 (design, node,
  objective) summary rows (crcN sky130hd >= 8 b/ns differs only in F2, where DW=64
  appears at 6300 without F3 confirmation). Cells differ in a few places
  (mulN asap7 W8 @315: F2 array STAGES=2, F3 wallace STAGES=3).


## 1b.5 Datasheet per family, fit, cross-node ratio

> **Superseded for addN and mulN (phase 2, step 2.0).** These numbers came from a flow
> in which ABC never saw the clock period, so every run was sized for best delay.
> The addN/mulN sweeps are being rerun after the liborfs fix (pre-fix JSONs:
> `explore/results/sweep/prefix_abcD/`). See `explore/results/phase2.md` §2.0.

`python3 explore/results/phase1b/datasheet.py --md explore/results/phase1b/datasheet.md`
(reads every `<d>_<pdk>_at<P>[_B2].json`; full datasheet, one table per
design/node with F2 area at each target period and the tightest period met:
[phase1b/datasheet.md](phase1b/datasheet.md)). Fidelity F2 (synth) for all
tables; F2 area band 1 % everywhere. Pass-through axireg F2 area is ~3x F3
(§1b.3 batch B), so its cross-node ratios compare like with like but its
absolute areas do not.

Findings:
- **Area does not depend on the target period.** For every config met at
  two or more periods, F2 area is identical at all of them (max spread 0.0 %,
  all 10 design/node pairs); F3 varies by at most 5 % (crcN sky130hd;
  others <= 2.5 %). The synth step runs the ABC speed script with `-D <P>`,
  but the mapped netlist does not change across the swept periods. The
  period therefore acts only as a **feasibility filter**: the datasheet is
  "area(config) + tightest period met(config)", and the period-dependent
  correction in the fit (b2) is ~0 everywhere it is determined (|b2| <= 0.14
  except axififo asap7 WRITE_DELAY=1, 3 training points, b2 = 1.1, overfit).
- **Fit** ln A = b0 + b1 ln S + b2 (Pmin/P) per family, trained on all
  periods but the median one, tested there. Held-out error (median over
  families): addN 1.3-1.7 %, mulN 0.7-1.0 %, axififo 1.6 % (sky130hd) /
  8.6 % (asap7, the overfit family; size-only 3.5 %), axireg 0 % (no size
  parameter, area constant), crcN 15-18 %. Dropping the period term
  (size-only column) is as good or better everywhere: the held-out error is
  the width law's error, not a period effect. crcN is not a power law in
  DW (asap7 37/49/92/154 um2 at DW 1/8/32/64 is affine: ~35 + 1.85 DW);
  an affine basis would fit it. Width exponents b1: addN ripple/bk ~1.0,
  ks/sklansky 1.05-1.13 (W log W), mulN 1.6-1.9 (wallace below array),
  axififo DEPTH 0.84-0.87.
- **Cross-node ratio** sky130hd/asap7 F2 area at each node's loosest
  period, median per design: addN 60, mulN 64, crcN 61, axireg 52, axififo 52.
  Register-heavy designs (axireg, axififo) sit at ~50-53; logic-heavy ones
  at 55-73, with the ratio rising for logic-dominated configs (mulN
  STAGES=0 ~70, STAGES=3 ~62; addN ks 63 vs ripple 55). Pass-through axireg
  configs (B_REG_TYPE only) reach 79-90: these are the F2-buffer cases.
  A single per-node scale factor is good to ~+-15 % within a design and
  ~+-25 % across designs.
- What the period does set, per family and width, is the "tightest period
  met" column (datasheet.md); its width law is the phase-1 min-period fit
  (1.10, `widthfit`), not refitted here.

### Fit: ln A = b0 + b1 ln S + b2 (Pmin/P), held-out median period

| design | node | held-out P | family | n train | b1 (size exp) | b2 (period) | held-out pts | median abs err % | max abs err % | size-only err % |
|---|---|---|---|---|---|---|---|---|---|---|
| addN | asap7 | 800 | ARCH=bk | 7 | 0.96 | -0.06 | 1 | 1.8 | 1.8 | 0.8 |
| addN | asap7 | 800 | ARCH=ks | 12 | 1.11 | +0.02 | 5 | 1.6 | 4.2 | 1.8 |
| addN | asap7 | 800 | ARCH=ripple | 7 | 0.97 | -0.02 | 1 | 1.0 | 1.0 | 0.6 |
| addN | asap7 | 800 | ARCH=sklansky | 8 | 1.05 | +0.14 | 2 | 3.9 | 4.9 | 1.3 |
| addN | sky130hd | 10000 | ARCH=bk | 8 | 1.04 | +0.04 | 2 | 0.8 | 1.0 | 0.3 |
| addN | sky130hd | 10000 | ARCH=ks | 15 | 1.13 | +0.00 | 5 | 1.8 | 2.7 | 1.8 |
| addN | sky130hd | 10000 | ARCH=ripple | 8 | 0.98 | -0.01 | 1 | 0.3 | 0.3 | 0.2 |
| addN | sky130hd | 10000 | ARCH=sklansky | 9 | 1.12 | +0.03 | 3 | 4.5 | 7.5 | 4.0 |
| axififo | asap7 | 500 | READ_DELAY=0,WRITE_DELAY=0 | 7 | 0.87 | +0.03 | 3 | 3.5 | 6.9 | 3.4 |
| axififo | asap7 | 500 | READ_DELAY=0,WRITE_DELAY=1 | 3 | 0.85 | +1.10 | 3 | 13.8 | 26.8 | 3.6 |
| axififo | sky130hd | 5000 | READ_DELAY=0,WRITE_DELAY=0 | 7 | 0.86 | +0.10 | 1 | 1.7 | 1.7 | 2.3 |
| axififo | sky130hd | 5000 | READ_DELAY=0,WRITE_DELAY=1 | 7 | 0.84 | +0.10 | 1 | 1.6 | 1.6 | 2.2 |
| axireg | asap7 | 130 | ADDR_REG_TYPE=0,B_REG_TYPE=0,DATA_REG_TYPE=1 | 3 | - | +0.00 | 1 | 0.0 | 0.0 | 0.0 |
| axireg | asap7 | 130 | ADDR_REG_TYPE=0,B_REG_TYPE=1,DATA_REG_TYPE=0 | 3 | - | +0.00 | 1 | 0.0 | 0.0 | 0.0 |
| axireg | asap7 | 130 | ADDR_REG_TYPE=0,B_REG_TYPE=1,DATA_REG_TYPE=1 | 3 | - | +0.00 | 1 | 0.0 | 0.0 | 0.0 |
| axireg | asap7 | 130 | ADDR_REG_TYPE=0,B_REG_TYPE=2,DATA_REG_TYPE=0 | 2 | - | +0.00 | 1 | 0.0 | 0.0 | 0.0 |
| axireg | asap7 | 130 | ADDR_REG_TYPE=0,B_REG_TYPE=2,DATA_REG_TYPE=1 | 2 | - | +0.00 | 1 | 0.0 | 0.0 | 0.0 |
| axireg | asap7 | 130 | ADDR_REG_TYPE=1,B_REG_TYPE=0,DATA_REG_TYPE=0 | 3 | - | +0.00 | 1 | 0.0 | 0.0 | 0.0 |
| axireg | asap7 | 130 | ADDR_REG_TYPE=1,B_REG_TYPE=0,DATA_REG_TYPE=1 | 3 | - | +0.00 | 1 | 0.0 | 0.0 | 0.0 |
| axireg | asap7 | 130 | ADDR_REG_TYPE=1,B_REG_TYPE=1,DATA_REG_TYPE=0 | 3 | - | +0.00 | 1 | 0.0 | 0.0 | 0.0 |
| axireg | asap7 | 130 | ADDR_REG_TYPE=1,B_REG_TYPE=1,DATA_REG_TYPE=1 | 3 | - | +0.00 | 1 | 0.0 | 0.0 | 0.0 |
| axireg | asap7 | 130 | ADDR_REG_TYPE=1,B_REG_TYPE=2,DATA_REG_TYPE=0 | 2 | - | +0.00 | 1 | 0.0 | 0.0 | 0.0 |
| axireg | asap7 | 130 | ADDR_REG_TYPE=1,B_REG_TYPE=2,DATA_REG_TYPE=1 | 2 | - | +0.00 | 1 | 0.0 | 0.0 | 0.0 |
| axireg | sky130hd | 2500 | ADDR_REG_TYPE=0,B_REG_TYPE=1,DATA_REG_TYPE=0 | 2 | - | +0.00 | 1 | 0.0 | 0.0 | 0.0 |
| axireg | sky130hd | 2500 | ADDR_REG_TYPE=0,B_REG_TYPE=2,DATA_REG_TYPE=0 | 2 | - | +0.00 | 1 | 0.0 | 0.0 | 0.0 |
| crcN | asap7 | 315 | - | 12 | 0.29 | +0.16 | 2 | 17.8 | 29.0 | 16.5 |
| crcN | sky130hd | 3200 | - | 15 | 0.26 | -0.11 | 2 | 14.6 | 22.0 | 15.4 |
| mulN | asap7 | 500 | ARCH=array,STAGES=1 | 6 | 1.78 | +0.00 | 2 | 0.9 | 1.2 | 0.9 |
| mulN | asap7 | 500 | ARCH=array,STAGES=2 | 7 | 1.86 | +0.02 | 2 | 1.4 | 2.4 | 1.3 |
| mulN | asap7 | 500 | ARCH=array,STAGES=3 | 7 | 1.76 | +0.02 | 3 | 1.2 | 3.4 | 1.7 |
| mulN | asap7 | 500 | ARCH=wallace,STAGES=1 | 6 | 1.70 | +0.00 | 2 | 0.3 | 0.4 | 0.3 |
| mulN | asap7 | 500 | ARCH=wallace,STAGES=2 | 6 | 1.67 | +0.00 | 2 | 1.3 | 1.8 | 1.3 |
| mulN | asap7 | 500 | ARCH=wallace,STAGES=3 | 10 | 1.57 | -0.00 | 3 | 0.8 | 1.5 | 0.9 |
| mulN | sky130hd | 4000 | ARCH=array,STAGES=2 | 6 | 1.92 | +0.00 | 1 | 0.7 | 0.7 | 0.7 |
| mulN | sky130hd | 4000 | ARCH=array,STAGES=3 | 6 | 1.83 | +0.00 | 2 | 1.1 | 1.5 | 1.1 |
| mulN | sky130hd | 4000 | ARCH=wallace,STAGES=2 | 6 | 1.76 | +0.00 | 1 | 0.7 | 0.7 | 0.7 |
| mulN | sky130hd | 4000 | ARCH=wallace,STAGES=3 | 8 | 1.66 | +0.01 | 3 | 0.7 | 0.7 | 0.6 |

Per design/node (median over families of the family median error):

| design | node | families | held-out pts | fit err % | size-only err % |
|---|---|---|---|---|---|
| addN | asap7 | 4 | 9 | 1.7 | 1.0 |
| addN | sky130hd | 4 | 11 | 1.3 | 1.0 |
| axififo | asap7 | 2 | 6 | 8.6 | 3.5 |
| axififo | sky130hd | 2 | 2 | 1.6 | 2.2 |
| axireg | asap7 | 11 | 11 | 0.0 | 0.0 |
| axireg | sky130hd | 2 | 2 | 0.0 | 0.0 |
| crcN | asap7 | 1 | 2 | 17.8 | 16.5 |
| crcN | sky130hd | 1 | 2 | 14.6 | 15.4 |
| mulN | asap7 | 6 | 14 | 1.0 | 1.1 |
| mulN | sky130hd | 4 | 7 | 0.7 | 0.7 |

### Cross-node ratio: F2 area sky130hd / asap7 at each node's loosest period

| design | family | configs | median ratio | min | max |
|---|---|---|---|---|---|
| addN | ARCH=bk | 4 | 57.7 | 55.0 | 59.3 |
| addN | ARCH=ks | 5 | 63.4 | 61.7 | 65.9 |
| addN | ARCH=ripple | 4 | 55.4 | 55.0 | 56.1 |
| addN | ARCH=sklansky | 5 | 61.5 | 55.0 | 63.3 |
| **addN** | all | 18 | **60.1** | 55.0 | 65.9 |
| axififo | READ_DELAY=0,WRITE_DELAY=0 | 3 | 51.9 | 51.4 | 52.5 |
| axififo | READ_DELAY=0,WRITE_DELAY=1 | 3 | 53.1 | 51.4 | 53.2 |
| axififo | READ_DELAY=1,WRITE_DELAY=0 | 3 | 52.3 | 51.6 | 53.3 |
| axififo | READ_DELAY=1,WRITE_DELAY=1 | 3 | 52.4 | 51.3 | 53.2 |
| **axififo** | all | 12 | **52.4** | 51.3 | 53.3 |
| axireg | ADDR_REG_TYPE=0,B_REG_TYPE=0,DATA_REG_TYPE=1 | 1 | 60.3 | 60.3 | 60.3 |
| axireg | ADDR_REG_TYPE=0,B_REG_TYPE=0,DATA_REG_TYPE=2 | 1 | 52.1 | 52.1 | 52.1 |
| axireg | ADDR_REG_TYPE=0,B_REG_TYPE=1,DATA_REG_TYPE=0 | 1 | 89.6 | 89.6 | 89.6 |
| axireg | ADDR_REG_TYPE=0,B_REG_TYPE=1,DATA_REG_TYPE=1 | 1 | 59.3 | 59.3 | 59.3 |
| axireg | ADDR_REG_TYPE=0,B_REG_TYPE=1,DATA_REG_TYPE=2 | 1 | 52.2 | 52.2 | 52.2 |
| axireg | ADDR_REG_TYPE=0,B_REG_TYPE=2,DATA_REG_TYPE=0 | 1 | 78.9 | 78.9 | 78.9 |
| axireg | ADDR_REG_TYPE=0,B_REG_TYPE=2,DATA_REG_TYPE=1 | 1 | 59.3 | 59.3 | 59.3 |
| axireg | ADDR_REG_TYPE=0,B_REG_TYPE=2,DATA_REG_TYPE=2 | 1 | 52.1 | 52.1 | 52.1 |
| axireg | ADDR_REG_TYPE=1,B_REG_TYPE=0,DATA_REG_TYPE=0 | 1 | 57.8 | 57.8 | 57.8 |
| axireg | ADDR_REG_TYPE=1,B_REG_TYPE=0,DATA_REG_TYPE=1 | 1 | 53.2 | 53.2 | 53.2 |
| axireg | ADDR_REG_TYPE=1,B_REG_TYPE=0,DATA_REG_TYPE=2 | 1 | 50.5 | 50.5 | 50.5 |
| axireg | ADDR_REG_TYPE=1,B_REG_TYPE=1,DATA_REG_TYPE=0 | 1 | 57.1 | 57.1 | 57.1 |
| axireg | ADDR_REG_TYPE=1,B_REG_TYPE=1,DATA_REG_TYPE=1 | 1 | 52.5 | 52.5 | 52.5 |
| axireg | ADDR_REG_TYPE=1,B_REG_TYPE=1,DATA_REG_TYPE=2 | 1 | 53.0 | 53.0 | 53.0 |
| axireg | ADDR_REG_TYPE=1,B_REG_TYPE=2,DATA_REG_TYPE=0 | 1 | 57.6 | 57.6 | 57.6 |
| axireg | ADDR_REG_TYPE=1,B_REG_TYPE=2,DATA_REG_TYPE=1 | 1 | 53.6 | 53.6 | 53.6 |
| axireg | ADDR_REG_TYPE=1,B_REG_TYPE=2,DATA_REG_TYPE=2 | 1 | 50.8 | 50.8 | 50.8 |
| axireg | ADDR_REG_TYPE=2,B_REG_TYPE=0,DATA_REG_TYPE=0 | 1 | 51.0 | 51.0 | 51.0 |
| axireg | ADDR_REG_TYPE=2,B_REG_TYPE=0,DATA_REG_TYPE=1 | 1 | 50.2 | 50.2 | 50.2 |
| axireg | ADDR_REG_TYPE=2,B_REG_TYPE=0,DATA_REG_TYPE=2 | 1 | 50.9 | 50.9 | 50.9 |
| axireg | ADDR_REG_TYPE=2,B_REG_TYPE=1,DATA_REG_TYPE=0 | 1 | 50.9 | 50.9 | 50.9 |
| axireg | ADDR_REG_TYPE=2,B_REG_TYPE=1,DATA_REG_TYPE=1 | 1 | 50.1 | 50.1 | 50.1 |
| axireg | ADDR_REG_TYPE=2,B_REG_TYPE=2,DATA_REG_TYPE=0 | 1 | 50.5 | 50.5 | 50.5 |
| axireg | ADDR_REG_TYPE=2,B_REG_TYPE=2,DATA_REG_TYPE=1 | 1 | 52.2 | 52.2 | 52.2 |
| axireg | ADDR_REG_TYPE=2,B_REG_TYPE=2,DATA_REG_TYPE=2 | 1 | 50.0 | 50.0 | 50.0 |
| **axireg** | all | 25 | **52.2** | 50.0 | 89.6 |
| crcN | - | 4 | 61.2 | 59.4 | 65.7 |
| **crcN** | all | 4 | **61.2** | 59.4 | 65.7 |
| mulN | ARCH=array,STAGES=0 | 2 | 69.7 | 66.5 | 72.8 |
| mulN | ARCH=array,STAGES=1 | 3 | 63.9 | 61.6 | 65.4 |
| mulN | ARCH=array,STAGES=2 | 3 | 62.7 | 61.1 | 63.6 |
| mulN | ARCH=array,STAGES=3 | 3 | 61.6 | 58.9 | 61.7 |
| mulN | ARCH=wallace,STAGES=0 | 3 | 69.7 | 64.8 | 71.9 |
| mulN | ARCH=wallace,STAGES=1 | 3 | 66.8 | 60.4 | 67.7 |
| mulN | ARCH=wallace,STAGES=2 | 3 | 64.0 | 61.6 | 65.4 |
| mulN | ARCH=wallace,STAGES=3 | 3 | 62.5 | 60.8 | 64.8 |
| **mulN** | all | 23 | **63.9** | 58.9 | 72.8 |


## 1b.6 Verdict: which spaces are phase-2 ground truth

Phase-1b exit (exploration.md §7): "phase-2-ready ground truth exists (at
least two spaces of 100+ points with a latency/throughput-aware objective),
and we know whether picks move with period". **Met**: addN (100 points/node)
and mulN (120) move with period and with ns-latency targets; axireg
(104-130) has a throughput-aware objective; we know the period moves the pick
only where the space trades speed for area (§1b.4).

One caveat changes how "100+ points" should be read. A config's area does
not change with the target period (§1b.5), so a (config, period) point adds
only a feasibility bit. At one target the search chooses among the configs:
addN 20, mulN 24 (incl. widths), axireg 26 legal, axififo 12, crcN 4. The
phase-2 exit "within the band using 20 % or less of the space" then means
4-5 evaluations on addN/mulN. That is a fair first test, not a hard one.

| design | points/node (configs) | noise vs differences | pick moves with period / target? | ready? | caveats |
|---|---|---|---|---|---|
| addN | 100 (20) | F2 MDE 0-4 % vs ~2.6x ripple/ks spread; neighbours (bk/sklansky) can sit inside the band | yes: every width group, both nodes (ks -> sklansky -> ripple as P loosens) | **yes**, primary | width is a fixed requirement: search per width (4-5 configs each) or across widths with W fixed by a hard constraint |
| mulN | 120 (24) | F2 0-4 %; F2/F3 disagree on one cell (W8 @315) | yes: every width group; ns-latency target moves STAGES | **yes**, primary | use F3 k=5 to settle near-ties; STAGES gives a latency (cycles) axis |
| axireg | 104-130 (26) | F2 area overstates pass-through configs ~3x (F3 floorplan removes buffers) | no under area or throughput >= 1 (one winner at every feasible P) | **yes, for constraint handling only** | rank by F3 area; tests "meet throughput, then least area" (the B2 skid), not optimisation over a curve; asap7 130 ps is an F2-pass/F3-fail case |
| crcN | 28 (4) | DW areas 1.3-4x apart, far above noise | under bandwidth (b/ns) targets only | **no** (too small); replay as a sanity case | 4 configs: any search finds it; a CRC-width parameter would make it 100+ |
| axififo | 48-60 (12) | not measured on axififo (F2 MDE 0-4 % on phase-0 designs) | no: per DEPTH, "no delays" wins at every period | **no** | DEPTH is a requirement, leaving 3 configs per group; DEPTH=64 meets 4000 ps where 4/16 fail 5000 (open) |

What phase 2 should replay first (offline, no tool time):
- Input: the cached sweep JSONs `explore/results/sweep/*_at*.json` (61
  files; F2 k=3 median per point, F3 k=5 on front points) plus the DB.
  The replay oracle returns the cached median for a (config, period) and
  "infeasible" where the min period exceeds the target.
- Objective: "meet target (period; ns latency or throughput where stated),
  then least area", ties within the F2 noise band broken by preference
  (soft constraints). Ground truth = the exhaustive pick per (design, node,
  period, target) in §1b.4 (`verdict.py --period`).
- Cases: addN and mulN per width group at each swept period (the pick
  moves: the search must find a different answer per target); mulN under
  ns-latency budgets; axireg under worst-channel throughput >= 1 (F3 area);
  crcN under bandwidth targets as a 4-config sanity check.
- Measure evaluations-to-band per algorithm (random, coordinate descent,
  solver-spread + relax-soft-constraints, TPE). Because area is period-free,
  a search that reuses one area per config across periods (one synthesis,
  then a period check) is a legitimate shortcut; count it separately.
- Then live: one study on addN or mulN at an unswept period, killed and
  restarted. Spaces large enough to make 20 % a hard target need either more
  parameters (crcN width, mulN encodings) or phase-4 structural options.
