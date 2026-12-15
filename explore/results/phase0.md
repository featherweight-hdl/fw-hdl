# Phase 0 results: evaluator and noise floor

Plan: `exploration.md` §7, "Phase 0 steps". One section per step.

## 0.1 qor.json schema v0 (done 2026-12-13)

Where: `packages/dv-flow-liborfs` branch `gpform-explore` (commit d831525,
not pushed), package `dv-flow-liborfs`:

- `src/dv_flow/liborfs/share/schema/qor.v0.schema.json`: JSON Schema
  (draft 2020-12). Required: `schema` (= `qor/v0`), `design`, `status`
  (`ok` | `error`), `clock_target_ps`, `run`. With `status: ok` the core
  metrics are required (`cell_area_um2`, `cell_count`, `ff_count`,
  `wns_ps`); with `error`, `failed_stage` and `errors`. Metric names stay
  flat and unit-suffixed (what `orfs.Compare` reads); each one's METRICS2.1
  equivalent is in its schema description.
- Run record `run`: `task`, `stage`, `parasitics`, `tools` (name ->
  version), `script_sha256` (ORFS scripts dir + generated report script),
  `platform`, `corner`, `liberty`, `liberty_sha256`, `constraints`
  (`clock_period_ps`, `sdc`, `sdc_sha256`), `knobs`, optional `fidelity`
  and `seed`. With the RTL hash this is the evaluation key of §5.
- `src/dv_flow/liborfs/qor_schema.py`: `validate(doc)` (uses `jsonschema`
  when installed, else a required-keys check), hashing helpers,
  `corner_from_liberty`. CLI: `python -m dv_flow.liborfs.qor_schema f.json`.

Gaps closed in `orfs.SynthReport`: it had no schema id, no status, no
corner, no script / liberty / SDC hashes, and wrote nothing when the
OpenROAD report failed. It now writes all of these, writes `qor.json` on
failure too (status `error`, `failed_stage: report_<stage>`), validates its
own output (a violation is a task error), and takes a `fidelity` parameter.
The old fields (`tools`, `settings`, `platform`, `liberty`) are kept so
`orfs.Compare` still works.

Check run: gcd on sky130hd, synth + SynthReport, OpenROAD
26Q4-3723-ge545fa7c8a, Yosys 0.71, corner tt_025C_1v80, SDC 1100 ps:
valid; 253 cells, 35 FFs, 2489 um^2, WNS -2764 ps (achieved 3864 ps).
Synth + report took 4.5 s.

Tests (in `packages/dv-flow-liborfs/packages/dv-flow-liborfs`):

```
direnv exec . bash -c 'cd packages/dv-flow-liborfs/packages/dv-flow-liborfs && python -m pytest tests/unit -q'          # 34 passed
direnv exec . bash -c 'cd packages/dv-flow-liborfs/packages/dv-flow-liborfs && python -m pytest tests/system/test_gcd_sky130hd.py -k qor_v0 -q'   # 1 passed
```

Not yet covered: power metrics (`orfs.Power` writes its own `power.json`;
`power_total_mw` is in the schema but nothing fills it yet), and the yosys
script knobs beyond `abc_clock_period_ps`. Rung tasks in 0.2 must emit this
same schema.

## 0.2 Evaluation rungs F1-F3 (done 2026-12-13)

Flow: `examples/explore/rungs/flow.dv`; designs in `designs/<name>/`
(`*.v`, `constraint.sdc` whose period comes from `clock_period_ps` via
`ABC_CLOCK_PERIOD_IN_PS`). Run from that dir:
`direnv exec ../../.. dfm run all -D design=gcd -D clock_period_ps=1500`
(or `f1`, `f2`, `f3`). Each rung writes `rundir/rungs.<f>/qor.json`, valid qor/v0.

| Rung | Tasks | gcd sky130hd @1500 ps | wall time (task) |
|---|---|---|---|
| F1 | `synth.yosys.Synth` generic, `abc -g AND; ltp -noff` + `orfs.YosysQoR` | 653 gates, 35 FF, depth 66 | 0.6 s |
| F2 | `orfs.Synth` + `orfs.SynthReport` (OpenSTA, ideal clocks, no wires) | 2489 um2, 253 cells, WNS -2364 ps | 2.6 + 1.0 s |
| F3 | + `orfs.Floorplan` (util 40) + `orfs.Place` + `SynthReport` (estimated parasitics) | 3197 um2, 351 cells, WNS -2148 ps | +3.7 +5.3 +1.1 s |

Decisions:
- F2 needs no standalone OpenSTA task: SynthReport already loads 1_synth.odb
  in OpenROAD/OpenSTA without parasitics. (fw-verilog-axi `sta.sh` not converted.)
- F3 runs the whole `orfs.Place` (global place, resize/repair_design, detail
  place) rather than stopping after global place: detail place costs little
  and the repaired netlist is what later stages see. F3 WNS is better than F2
  because repair_design resizes/buffers (cells 253 -> 351).
- qor/v0 change: `status: ok` needs cell_count, ff_count; plus cell_area_um2
  and wns_ps except when `run.fidelity == F1`, which needs `logic_depth`.
- gcd WNS is far negative at 1.1-1.5 ns on sky130hd (critical path ~3.6 ns,
  real cells); fine for noise work, revisit periods when choosing benchmarks.

Open: F1's run.script_sha256 hashes synth.ys, which holds absolute paths, so
it changes with the checkout location (fix before 0.4 uses it as a cache key).
PDK swap for asap7 (0.3) is untested; plan: `--override pdk=...` or a sibling flow.

## 0.3 Second technology: asap7

New package `dv-flow-liborfs-asap7` (`orfs.asap7.Platform`, PDK from
`$IVPM_PACKAGES/openroad-pdk-asap7`); liborfs `gpform-explore` 39abac3.
The rung flow has a `pdk_asap7` task; select it with a qualified override
(unqualified `--override pdk=...` is silently ignored):

    dfm run all --override rungs.pdk=rungs.pdk_asap7 -D rungs.clock_period_ps=400

gcd, asap7 (corner BC = FF, NLDM, RVT, the config.mk default), 400 ps:

| Rung | Result |
|---|---|
| F2 | 41.0 um2, 312 cells, 35 FFs, WNS -100.2 ps (achieved 500 ps) |
| F3 | 48.1 um2, WNS -30.4 ps |

All qor.json validate. Whole flow ~30 s. sky130hd rerun at 1500 ps gives
exactly the 0.2 numbers (F2 2489 um2 WNS -2364; F3 3197 um2 WNS -2148).

Fixes needed on the way (all in liborfs 39abac3):
- asap7's config.mk uses make conditionals/functions; the Python parser left
  LIB_FILES empty. Such config.mk files are now evaluated with GNU make.
- asap7 liberty time unit is ps. SynthReport now reads `sta::unit_scale time`
  and converts; the design SDC converts ABC_CLOCK_PERIOD_IN_PS with
  `::sta::unit_scale` (absolute name: the SDC is sourced inside namespace sta).
- corner in qor.json comes from liberty names (asap7 `FF_nldm`), CORNER only
  as fallback.
- Bug: Synth/Floorplan/Place/Route/Finish copied SDCs only if missing, so an
  edited SDC was ignored on rerun in the same rundir. Now always refreshed.

## 0.4 Results database (done 2026-12-13)

Code: `packages/zuspec-synth` branch `gpform-sync`:
`src/zuspec/synth/explore/db.py` (6f669e4) and `explore/evaluate.py`
(ad3545f); tests `tests/test_explore_db.py`, `tests/test_explore_evaluate.py`
(11 pass). liborfs `gpform-explore` 2c9a51d: YosysQoR `run.script_sha256`
now hashes synth.ys with absolute directories stripped (`sha256_script`),
so it no longer changes with the run directory.

- SQLite, WAL, tables `meta`, `design`, `variant`, `evaluation`; database
  file `explore/db/explore.sqlite` (gitignored).
- Evaluation key = SHA-256 of canonical JSON of: RTL hash (file base names +
  contents), rung, platform, liberty hash, constraints (period, SDC hash),
  knobs (F3: core utilization), tool versions (`yosys -V`, `openroad
  -version`), flow hash (rung `flow.dv` + the `dv_flow.liborfs` package
  tree), perturbation seed. All computed before any EDA tool runs; the
  liberty list comes from running the tool-free platform task and its
  config.mk.
- Metrics are columns (area, cells, FFs, WNS, TNS, min/achieved period,
  logic depth, target); the full qor.json and key inputs are kept as JSON.
  Failed runs are stored with `failed_stage`.
- Guard: a qor.json whose run record disagrees with the key (rung,
  platform, liberty hash, period, SDC hash) is refused; the driver then
  reruns once with `dfm run -f`, and fails if it still disagrees.
- Loose qor.json files can be imported (`db import`); their key uses the
  run record's tool strings and script hash, so it differs from the
  driver's key for the same run. Use the driver for cached evaluation.

Check (gcd): `python -m zuspec.synth.explore.evaluate --db
explore/db/explore.sqlite --flow examples/explore/rungs --design gcd --rung
F1 F2 F3 --period 1500`, run twice:

| Run | F1 | F2 | F3 |
|---|---|---|---|
| 1st (miss, sky130hd) | 1.9 s | 5.9 s | 14.7 s |
| 2nd (hit) | 0.0 s | 1.6 s | 1.4 s |
| asap7 @400 ps, 1st | - | 8.9 s | 28.2 s |
| asap7 @400 ps, 2nd (hit) | - | 1.6 s | 1.4 s |

Results equal 0.2/0.3 (sky130 F2 2489.0 um2 / WNS -2364.2 ps; asap7 F2 41.0
/ -100.2, F3 48.1 / -30.4). A hit costs ~1.5 s, nearly all the `dfm run
pdk` call that finds the liberty files; F1 hits are instant.

Shared run directory: switching sky130 -> asap7 -> sky130 without `-f`,
dfm reran the stages and every run record matched its key (no `-f` retry
was needed). The guard stays, since nothing else checks it.

## 0.5 Benchmark designs (done 2026-12-13)

### 0.5a 32-bit adders: ripple vs Kogge-Stone

Designs: `examples/explore/rungs/designs/add32_ripple/`, `add32_ks/`. Each
file holds the core (`<name>_core`, explicit gates, no `+`) and the
registered-I/O harness top `<name>` (a, b, cin and sum, cout registered on
`clk`; 98 FFs). `constraint.sdc` is gcd's with `current_design` changed.
Simulation check: `tb/run.sh` (iverilog, self-checking against `+`: 7
corner vectors + 20000 random); both print `PASS 20008 vectors`. The
testbench lives in `tb/`, outside the RTL hash.

Evaluated with the cached driver (sky130hd @1500 ps; asap7 @400 ps). All
runs ok; FFs 98 everywhere. Area um2; min period = period - WNS, ps.

| Design | Rung | Tech | Area | Cells | Min period | F1 depth |
|---|---|---|---|---|---|---|
| ripple | F1 | generic | - | 579 | - | 132 |
| KS | F1 | generic | - | 711 | - | 90 |
| ripple | F2 | sky130hd | 2602.0 | 130 | 12660 | |
| KS | F2 | sky130hd | 4021.0 | 372 | 5400 | |
| ripple | F3 | sky130hd | 3047.9 | 228 | 11680 | |
| KS | F3 | sky130hd | 4873.4 | 515 | 4870 | |
| ripple | F2 | asap7 | 47.0 | 194 | 1137.9 | |
| KS | F2 | asap7 | 61.0 | 374 | 593.1 | |
| ripple | F3 | asap7 | 57.9 | 371 | 1183.7 | |
| KS | F3 | asap7 | 73.8 | 577 | 601.3 | |

KS is 2.3-2.4x faster on sky130 and 1.9-2.0x on asap7, for 1.3-1.6x the
area: a T1-sized effect at every rung. Every rung ranks the pair the same
way. sky130 ripple has only 130 cells at F2 (ABC likely maps to full-adder
cells; unchecked). F1 depth ratio 132/90 understates the timing ratio
(F1 depth counts generic gates, not delay). Runtimes as for gcd (F2 ~6 s /
9 s, F3 ~14 s / 29 s, sky130 / asap7).

### 0.5b Multiplier, CRC-32, skid buffer

Designs under `examples/explore/rungs/designs/`, each with `tb/tb.v` and
`tb/run.sh` (iverilog, self-checking; prints PASS):

- `mul16`: 16x16 unsigned, behavioural `*` (Yosys picks the structure);
  a, b, p registered (64 FFs). Check: 6 corners + 20000 random vs `*`.
- `crc32_8`: CRC-32 IEEE reflected (0xEDB88320), 8 bits/clock; init, en,
  data registered in, crc registered out (74 FFs). Check: "123456789" ->
  CBF43926, plus 200 random messages of 1-64 bytes with random idle
  cycles vs a bitwise model.
- `skid32`: 32-bit two-entry skid buffer, valid/ready, synchronous reset
  (67 FFs). Every output is a flop; the inputs are not registered, since a
  register on s_valid/m_ready would change the handshake. So its harness is
  registered outputs only. Check: 40000 cycles of random valid/ready with an
  in-order, no-loss scoreboard, plus full rate (9980 words in 9980 cycles)
  when both sides are always ready.

All three pass (`PASS 20006 vectors`, `PASS 201 messages`, `PASS 22051
words`). `add32_ks` simulation takes ~2 min in iverilog (bit-level assigns
on a flat vector); the others take ~1 s.

| Design | Rung | Tech | Area | Cells | Min period | F1 depth | Runtime s |
|---|---|---|---|---|---|---|---|
| mul16 | F1 | generic | - | 3997 | - | 125 | 2.4 |
| mul16 | F2 | sky130hd | 9045.0 | 837 | 8230 | | 6.6 |
| mul16 | F3 | sky130hd | 10392.5 | 960 | 7520 | | 17.4 |
| mul16 | F2 | asap7 | 137.0 | 1284 | 797.7 | | 9.5 |
| mul16 | F3 | asap7 | 151.5 | 1524 | 789.4 | | 33.4 |
| crc32_8 | F1 | generic | - | 632 | - | 23 | 1.7 |
| crc32_8 | F2 | sky130hd | 2987.0 | 246 | 1980 | | 4.2 |
| crc32_8 | F3 | sky130hd | 3518.4 | 302 | 1730 | | 12.5 |
| crc32_8 | F2 | asap7 | 49.0 | 281 | 220.0 | | 7.2 |
| crc32_8 | F3 | asap7 | 54.3 | 394 | 228.7 | | 26.0 |
| skid32 | F1 | generic | - | 322 | - | 10 | 1.9 |
| skid32 | F2 | sky130hd | 2586.0 | 116 | 2420 | | 4.1 |
| skid32 | F3 | sky130hd | 2915.3 | 188 | 1380 | | 12.3 |
| skid32 | F2 | asap7 | 45.0 | 296 | 144.2 | | 7.1 |
| skid32 | F3 | asap7 | 51.3 | 421 | 227.2 | | 26.2 |

(Runtime = tool time stored in the DB; driver wall time is ~1-2 s more.)
Observations, unchecked: skid32's F2 and F3 periods disagree most (sky130
F3 43% shorter than F2, asap7 F3 58% longer). Its critical path is likely
the input-delay path from m_ready, which fans out to ~65 flop enables:
unbuffered at F2, buffered after placement. That is the cost of having no
input registers, and a reason to read skid32's timing with care in 0.6.
crc32_8 and skid32 meet 400 ps on asap7 (positive WNS), so their min
period there is period - WNS as for the others.

### 0.5c Perturbation script

`python -m zuspec.synth.explore.perturb --flow examples/explore/rungs --design <d> --seed N [N ...] [--jitter 0.05] [--no-rename] [--no-reorder] [-f]`
writes `designs/<d>__p<N>/` (gitignored): comments dropped; internal
names (reg/wire/integer/genvar/localparam, functions, instances) renamed to
seeded random names, ports kept; every module renamed `<m>__p<N>` and the
module order shuffled; runs of adjacent `assign` / `always ... begin ... end`
items shuffled; `clk_io_pct` in the SDC scaled by a seeded factor in
[1-j, 1+j]; a seeded period factor in the same range recorded in
`perturb.json` (the clock period is a flow parameter, so the 0.6 driver
must multiply the period by it). `tb/` is copied with module names mapped.
In the DB a copy is its own design (`<d>__p<N>`); group by stripping
`__p<N>`. Pass `--seed N` to the evaluator too.

Check (seeds 1 and 2, all five tb designs): every copy's `tb/run.sh` prints
PASS. F1 on seed 1 vs the original (cells / FFs / depth): identical for
add32_ripple, crc32_8, gcd, mul16, skid32; add32_ks 711/98/90 -> 707/98/88.
So F1 sees name/order perturbations only weakly; 0.6 will tell for F2/F3.


## 0.6 Noise runs

### 0.6a Noise driver

`python -m zuspec.synth.explore.noise --db explore/db/explore.sqlite --flow examples/explore/rungs --design <d> [...] --rung F1 F2 F3 --pdk sky130hd -k 10 --period 1500 [--json rows.json] [-v]`
(zuspec-synth `explore/noise.py`, commit 4c3b2bc). Replicate 0 is the
design itself (seed 0); replicates 1..k-1 are `<d>__p<N>` copies (made by
0.5c if missing, reused otherwise), evaluated with `--seed N`.

- F2/F3: minimum met period per replicate (met = WNS >= 0). Run at the
  start period, probe `ceil(start - WNS)`, close the bracket (5 %, 10 %, ...
  steps if one end is missing), probe 2 % below the met end, then bisect
  until hi - lo <= 2 % of hi + 1 ps (at most 6 runs). Area and cells are
  taken from the run at the min met period. When synthesis is not
  timing-driven (slack linear in the period) this takes 3 runs.
- F1: one run at the start period; cells and logic depth.
- Table: median [min, max] and spread = (max - min) / median per metric.
- **Period jitter is not applied in the bisection**: the swept period
  replaces the fixed constraint, so the copy's `period_factor` would only
  move the start point. It is applied with `--fixed` (one run per
  replicate at period x factor, for area at a fixed constraint). The IO
  constraint jitter (`clk_io_pct`) does apply in both modes.

Check (add32_ripple, sky130hd, k = 3, 40 s with partial cache):

| design | rung | pdk | k | min met period ps | area um2 | cells | depth | runtime s/replicate |
|---|---|---|---|---|---|---|---|---|
| add32_ripple | F1 | sky130hd | 3 | - | - | 579 [579, 579] 0.0% | 132 [132, 132] 0.0% | 1.7 |
| add32_ripple | F2 | sky130hd | 3 | 14925 [12656, 14925] 15.2% | 2602.0 [2602.0, 2602.0] 0.0% | 130 [130, 130] 0.0% | - | 12.1 |

First finding: the original meets 12656 ps, both perturbed copies 14925 ps
(+18 %), with the same area, cells and F1 depth, and the same result for
two different `clk_io_pct` factors; reproduced with `--rerun`. The
critical path is register to register (slack moves 1:1 with the period).
Cause (checked, F2 at 15000 ps, original vs `__p1`): both netlists have
the same 32 `fa_1` cells and the same 33-cell critical path
`cin_q -> 31 x fa COUT -> fa SUM -> sum[31]`. In the original the carry
enters each full adder on `CIN` (380 ps/stage); in the copy it enters on
`A` and the operand bit goes to `CIN` (453 ps/stage): 31 x 73 ps = the
2.27 ns gap. The RTL expressions are identical in the copy (the reorder
pass did not touch them); only the signal names differ. So Yosys's
full-adder extraction picks the cell pins by signal order, which follows
the names. This is real flow noise, not a design bug: renaming alone can
move F2 min period by 18 % on a carry chain. Kept as is; 0.6b measures it
on all designs.

### 0.6b Noise band on sky130 (F1-F3, k = 10)

Command per design (per-replicate rows in `explore/results/noise/<d>_sky130_k10.json`):
`python -m zuspec.synth.explore.noise --db explore/db/explore.sqlite --flow examples/explore/rungs --design <d> --rung F1 F2 F3 --pdk sky130hd -k 10 --period 1500 --json ...`
(replicate 0 = original, 1-9 = perturbed copies seeds 1-9; `--max-evals 6`, tol 2 %).
Cells: median [min, max] spread, spread = (max-min)/median.

| design | rung | pdk | k | min met period ps | area um2 | cells | depth | runtime s/replicate |
|---|---|---|---|---|---|---|---|---|
| add32_ripple | F1 | sky130hd | 10 | - | - | 579 [579, 579] 0.0% | 132 [132, 132] 0.0% | 1.7 |
| add32_ripple | F2 | sky130hd | 10 | 13879 [12656, 14925] 16.3% | 2602.0 [2602.0, 2602.0] 0.0% | 130 [130, 130] 0.0% | - | 12.4 |
| add32_ripple | F3 | sky130hd | 10 | 14525 [13217, 15639] 16.7% | 2970.3 [2970.3, 2970.3] 0.0% | 228 [228, 228] 0.0% | - | 87.1 |
| gcd | F1 | sky130hd | 10 | - | - | 653 [653, 653] 0.0% | 66 [66, 66] 0.0% | 1.8 |
| gcd | F2 | sky130hd | 10 | 3865 [3847, 3990] 3.7% | 2489.0 [2457.0, 2492.0] 1.4% | 252 [244, 253] 3.6% | - | 13.0 |
| gcd | F3 | sky130hd | 10 | 4275 [4149, 4409] 6.1% | 2691.3 [2668.8, 2745.1] 2.8% | 300 [294, 308] 4.7% | - | 84.1 |
| skid32 | F1 | sky130hd | 10 | - | - | 322 [322, 322] 0.0% | 10 [10, 10] 0.0% | 1.9 |
| skid32 | F2 | sky130hd | 10 | 2644 [2644, 2644] 0.0% | 2586.0 [2586.0, 2586.0] 0.0% | 116 [116, 116] 0.0% | - | 24.6 |
| skid32 | F3 | sky130hd | 10 | 1500 [1473, 1557] 5.6% | 2909.1 [2890.3, 2967.8] 2.7% | 188 [188, 190] 1.1% | - | 49.2 |
| crc32_8 | F1 | sky130hd | 10 | - | - | 632 [632, 632] 0.0% | 23 [23, 23] 0.0% | 1.7 |
| crc32_8 | F2 | sky130hd | 10 | 1976 [1976, 1976] 0.0% | 2987.0 [2987.0, 2987.0] 0.0% | 246 [246, 246] 0.0% | - | 12.7 |
| crc32_8 | F3 | sky130hd | 10 | 1967 [1918, 2020] 5.2% | 3208.7 [3200.6, 3219.3] 0.6% | 292 [289, 293] 1.4% | - | 74.6 |
| add32_ks | F1 | sky130hd | 10 | - | - | 711 [707, 711] 0.6% | 90 [88, 90] 2.2% | 1.7 |
| add32_ks | F2 | sky130hd | 10 | 5405 [5405, 5405] 0.0% | 4021.0 [4021.0, 4021.0] 0.0% | 372 [372, 372] 0.0% | - | 12.6 |
| add32_ks | F3 | sky130hd | 10 | 5676 [5652, 5735] 1.5% | 4415.4 [4396.7, 4434.3] 0.9% | 472 [470, 475] 1.1% | - | 64.3 |
| mul16 | F1 | sky130hd | 10 | - | - | 3997 [3997, 3997] 0.0% | 125 [125, 125] 0.0% | 2.2 |
| mul16 | F2 | sky130hd | 10 | 8232 [8232, 8232] 0.0% | 9045.0 [9045.0, 9045.0] 0.0% | 837 [837, 837] 0.0% | - | 19.3 |
| mul16 | F3 | sky130hd | 10 | 8705 [8692, 8715] 0.3% | 9446.6 [9431.5, 9461.6] 0.3% | 901 [899, 903] 0.4% | - | 81.7 |

F3 rows for add32_ripple, gcd, add32_ks are from a rerun with `--max-evals 10`
(`<d>_sky130_k10_f3e10.json`); every replicate's bracket (lo_fail..min_met)
is now <= 2 %. The other F3 rows already had <= 3.8 % brackets at 6 evals.

Reading (0.6b done):
- F1 (cells, depth): essentially no noise (0 %, add32_ks 0.6 % / 2.2 %).
- F2 min period: 0 % on skid32, crc32_8, add32_ks, mul16; 3.7 % on gcd; 16 % on
  add32_ripple, in three discrete levels (12656 / 13879 / 14925 ps) from
  the full-adder pin choice (see 0.6a). Area/cells 0 % except gcd (1.4 % / 3.6 %).
- F3 min period, once brackets converge: 0.3 % (mul16), 1.5 % (add32_ks),
  5-6 % (crc32_8, skid32, gcd), 16.7 % (add32_ripple). The first 6-eval run
  overstated gcd (21 %) and add32_ks (18 %): that was the bisection, not the
  flow. F3 slack is not linear in the period, so F3 needs ~10 evals for a
  2 % bracket (F2 converges in ~3).
- add32_ripple F3 follows the same three F2 levels per replicate
  (F2 12656 / 13879 / 14925 -> F3 ~13230 / ~14490 / ~15610 ps): the
  name-driven full-adder pin choice survives placement; placement adds
  ~1 % on top.
- F3 area 0-2.8 %, cells 0-4.7 % (gcd largest).
- skid32: F3 meets ~1500 ps but F2 only 2644 ps (all F2 brackets 2545..2644,
  3.7 %): F2 is slower than F3 here. Not checked; guess: an unbuffered
  high-fanout select net in the F2 netlist that placement repairs.
- Runtime per replicate: F1 ~2 s, F2 12-25 s, F3 50-90 s (single eval).
- No replicate had lo_fail_ps null.

### 0.6c1 Noise band on asap7 (F2, F3, k = 10)

Command per design (rows in `explore/results/noise/<d>_asap7_k10.json`):
`python -m zuspec.synth.explore.noise --db explore/db/explore.sqlite --flow examples/explore/rungs --design <d> --rung F2 F3 --pdk asap7 -k 10 --period 400 --max-evals 10 --json ...`
(same replicates as 0.6b; tol 2 %). Whole run ~65 min, ~10 min/design.

| design | rung | pdk | k | min met period ps | area um2 | cells | depth | runtime s/replicate |
|---|---|---|---|---|---|---|---|---|
| add32_ripple | F2 | asap7 | 10 | 1191 [1138, 1234] 8.1% | 47.0 [47.0, 47.0] 0.0% | 194 [194, 194] 0.0% | - | 8.2 |
| add32_ripple | F3 | asap7 | 10 | 1247 [1184, 1295] 8.9% | 57.8 [57.8, 57.8] 0.0% | 370 [370, 370] 0.0% | - | 49.3 |
| gcd | F2 | asap7 | 10 | 501 [494, 528] 6.8% | 39.5 [37.0, 41.0] 10.1% | 305 [272, 312] 13.1% | - | 8.6 |
| gcd | F3 | asap7 | 10 | 444 [436, 472] 8.1% | 45.6 [43.7, 46.9] 7.0% | 422 [394, 432] 9.0% | - | 51.8 |
| skid32 | F2 | asap7 | 10 | 145 [145, 146] 0.7% | 45.0 [45.0, 45.0] 0.0% | 296 [296, 296] 0.0% | - | 25.1 |
| skid32 | F3 | asap7 | 10 | 159 [149, 159] 6.3% | 52.6 [52.4, 52.7] 0.6% | 433 [431, 434] 0.7% | - | 102.5 |
| crc32_8 | F2 | asap7 | 10 | 220 [220, 220] 0.0% | 49.0 [49.0, 49.0] 0.0% | 281 [281, 281] 0.0% | - | 11.3 |
| crc32_8 | F3 | asap7 | 10 | 224 [224, 228] 1.8% | 55.0 [54.8, 55.1] 0.5% | 402 [400, 403] 0.7% | - | 50.4 |
| add32_ks | F2 | asap7 | 10 | 594 [594, 594] 0.0% | 61.0 [61.0, 61.0] 0.0% | 374 [374, 374] 0.0% | - | 8.5 |
| add32_ks | F3 | asap7 | 10 | 616 [607, 633] 4.2% | 72.6 [72.4, 72.8] 0.6% | 564 [562, 566] 0.7% | - | 51.2 |
| mul16 | F2 | asap7 | 10 | 798 [798, 798] 0.0% | 137.0 [137.0, 137.0] 0.0% | 1284 [1284, 1284] 0.0% | - | 11.6 |
| mul16 | F3 | asap7 | 10 | 808 [808, 827] 2.4% | 144.0 [143.0, 144.2] 0.8% | 1445 [1434, 1447] 0.9% | - | 60.9 |

Reading (0.6c1 done):
- Same pattern as sky130: F2 period 0 % on crc32_8, add32_ks, mul16
  (skid32 0.7 %); gcd is the noisy one at both rungs (F2 6.8 %, area 10 %,
  cells 13 %; sky130 3.7 % / 1.4 % / 3.6 %).
- add32_ripple again shows three discrete F2 levels (1138 / 1191 / 1234 ps,
  8.1 %; sky130 16 %), and F3 follows them per replicate. The replicates
  fall into the same three groups as on sky130 (seeds {0,5}, {1,2,4,7},
  {3,6,8,9}), but the order of the upper two swaps: on sky130 {1,2,4,7} is
  slowest, on asap7 {3,6,8,9}. So the name-driven FA pin choice is the same
  netlist decision in both PDKs; which choice is worse depends on the library.
- F3 period 1.8-4.2 % on crc32_8, mul16, add32_ks (sky130 0.3-5.2 %);
  8-9 % on gcd and ripple; skid32 6.3 %.
- skid32 F3: the original (seed 0) meets 149 ps, eight of nine copies 159 ps,
  and every F3 bracket is ~6 % wide at 10 evals (e.g. 150 fail / 159 met):
  slack is not monotone in the period here, so the bracket does not close.
  Treat the skid32 F3 number as +-6 %. Unlike sky130 (F2 2644 > F3 1500),
  skid32 F2 (145) < F3 (159) on asap7, as for most designs.
- gcd F3 (444) is faster than gcd F2 (501) on asap7, as skid32 was on
  sky130. Not checked; guess: placement-time repair (resizing/buffering).
- All other brackets <= 2.5 %. Runtime per replicate: F2 8-25 s,
  F3 50-100 s, about the same as sky130.

### 0.6c2 Rung-vs-rung rank correlation

From the 0.6b/0.6c1 json only (no new tool runs); sky130 F3 uses the
`_f3e10` rerun for add32_ripple, gcd, add32_ks. Script:
`python3 explore/results/noise/rank_corr.py` (Spearman with tied ranks,
no scipy). F1 is technology-independent, so its depth/cells come from the
sky130 file for both PDKs.

Across the 6 designs (medians over 10 replicates). n = 6 is small: one
swapped pair gives 0.943, two give ~0.83, and |rho| >= 0.886 is needed
for p < 0.05 (two-sided), so these say "same order", not more.

| pair | sky130 | asap7 |
|---|---|---|
| F1 logic depth vs F3 period | 1.000 | 1.000 |
| F1 cells vs F3 area | 0.657 | 0.600 |
| F2 period vs F3 period | 0.943 | 1.000 |
| F2 area vs F3 area | 1.000 | 0.943 |
| sky130 vs asap7, F2 period | 0.943 | |
| sky130 vs asap7, F3 period | 1.000 | |
| sky130 vs asap7, F3 area | 0.943 | |

Within a design, across the 10 replicates (only where F2 varies):

| design | pdk | distinct F2 periods | rho F2 vs F3 period | rho F2 vs F3 area |
|---|---|---|---|---|
| add32_ripple | sky130 | 3 | 0.934 | - (area constant) |
| add32_ripple | asap7 | 3 | 0.937 | - (area constant) |
| gcd | sky130 | 6 | 0.350 | 0.912 |
| gcd | asap7 | 7 | -0.224 | 0.972 |
| skid32 | asap7 | 2 (145/146) | -0.394 | - |

add32_ks, mul16, crc32_8 (both PDKs) and skid32 (sky130) have one F2
period for all replicates, so no within-design rho.

Reading (0.6c2 done):
- Between designs that differ a lot (periods 2x-7x apart), every rung
  orders them as F3 does. F1 logic depth alone gives F3's period order
  exactly in both PDKs; the one F2 swap on sky130 is crc32_8 / skid32
  (F2 1976 < 2644, F3 1967 > 1500; the skid32 F2/F3 anomaly of 0.5b/0.6b).
  F1 generic cell count is a weak area proxy (0.6); use F2 area instead.
- The two PDKs order the designs the same way at F3 (1.0 period).
- Within a design, F2 predicts F3 only when the F2 difference is a real
  structural one: ripple's three FA-pin levels (8-16 % apart) carry through
  to F3 (rho 0.93). gcd's F2 spread (3.7 % / 6.8 %) does not predict F3
  (rho 0.35 / -0.22): that variation is noise that placement reshuffles.
  skid32 asap7 is two F2 values 1 ps apart against 6 %-wide F3 brackets,
  so its rho means nothing.
- Consequence for 0.8: a variant ranking taken from F2 is trustworthy
  only for differences above the F2 noise band of that design (gcd: ~7 %);
  smaller F2 differences must go to F3 with replicates.

### 0.6c3 Routed sample (F4) against F3

Rung F4 = task `f4` in `examples/explore/rungs/flow.dv`: place -> CTS ->
global route -> detailed route -> finish, then `orfs.SynthReport` on
`6_final.odb` with `6_final.spef` and propagated clocks (qor.json v0
validates; `cell_area_um2` excludes fill cells). Not in `all`. Evaluate
driver accepts `--rung F4` (zuspec-synth df41365). Command:

    python -m zuspec.synth.explore.noise --db explore/db/explore.sqlite \
      --flow examples/explore/rungs --design gcd --rung F3 F4 \
      --pdk sky130hd -k 3 --period 1500 --max-evals 10 \
      --json explore/results/noise/gcd_sky130_k3_f4.json -v

sky130hd, k = 3 (original + 2 perturbed copies), same replicates at both
rungs. Period = min met period by bisection [highest failing period];
brackets all <= 2 %.

| replicate | F3 period ps | F4 period ps | F4 vs F3 | F3 area um2 | F4 area um2 | F4 vs F3 | F4 evals | F4 s/replicate |
|---|---|---|---|---|---|---|---|---|
| gcd | 4354 [4308] | 4107 [4032] | -5.7% | 2683.8 | 3012.9 | +12.3% | 7 | 176 |
| gcd__p1 | 4153 [4069] | 4058 [3983] | -2.3% | 2745.1 | 2982.9 | +8.7% | 7 | 199 |
| gcd__p2 | 4297 [4216] | 4074 [3999] | -5.2% | 2671.3 | 2956.6 | +10.7% | 7 | 270 |
| crc32_8 | 1928 [1893] | 1787 [1762] | -7.3% | 3204.3 | 3623.5 | +13.1% | 5 | 92 |
| crc32_8__p1 | 1943 [1907] | 1821 [1784] | -6.3% | 3215.6 | 3611.0 | +12.3% | 4 | 157 |
| crc32_8__p2 | 1933 [1896] | 1815 [1789] | -6.1% | 3211.8 | 3634.7 | +13.2% | 5 | 81 |

| design | rung | k | min met period ps | area um2 | s/replicate |
|---|---|---|---|---|---|
| gcd | F3 | 3 | 4297 [4153, 4354] 4.7% | 2683.8 [2671.3, 2745.1] 2.7% | 32 |
| gcd | F4 | 3 | 4074 [4058, 4107] 1.2% | 2982.9 [2956.6, 3012.9] 1.9% | 199 |
| crc32_8 | F3 | 3 | 1933 [1928, 1943] 0.8% | 3211.8 [3204.3, 3215.6] 0.4% | 32 |
| crc32_8 | F4 | 3 | 1815 [1787, 1821] 1.9% | 3623.5 [3611.0, 3634.7] 0.7% | 92 |

One F4 evaluation (a single period) takes ~18-35 s on these designs
(F3 ~5 s); a bisected replicate is 3-6x an F3 one.

Reading (0.6c3 done):
- F4 meets a 2-7 % shorter period than F3 and costs 9-13 % more cell area,
  on both designs, every replicate. Guess (not checked in the logs): the
  ORFS steps after placement (repair_timing after CTS and after global
  route) buy the timing with buffers and upsizing; CTS buffers add area.
  F3 is therefore a pessimistic timing and optimistic area estimate of the
  routed result, by a roughly constant amount here.
- Within each design the three replicates come out in the same order at
  F4 as at F3 (gcd: p1 < p2 < orig; crc32_8: orig < p2 < p1). k = 3 and
  the crc32_8 spread is ~1 %, so this is a sample, not a rank statistic.
- gcd's F4 spread (1.2 %) is smaller than its F3 spread (4.7 %): the
  post-placement repair partly evens out placement noise.
- Consequence for 0.8: F3 is a usable proxy for F4 on ranking; absolute
  F3 numbers need a per-PDK offset (~-6 % period, ~+11 % area on sky130)
  if they are quoted as routed QoR. Only sky130 was sampled.
- Side effect: editing `flow.dv` changes the flow hash in the DB key, so
  earlier F1-F3 cache entries no longer hit (they stay in the DB).

## 0.7 The two sky130hd delay models against F2/F3

Models (zuspec-synth `src/zuspec/synth/proc/models/`): `sky130hd-tt`
(format v2, charact 0.2.0, yosys 0.71, tier `place`, ABC target 1000 ps,
clk_to_q 317 / setup 120) and `sky130hd-tt-fwaxi` (v1, fw-verilog-axi's
`--target sky130hd`, no placement / liberty wire-load, ABC -D 3000,
clk_to_q 294 / setup 118, sets `ripple`). No new tool runs.

Script: `direnv exec . python3 explore/results/noise/delay_models.py`. Each
design's critical path is written by hand as a chain of model operators
(column "path"); model period = clk_to_q + ops + setup (skid32: the path
starts at an input with 0.2 T input delay, so (ops + setup) / 0.8; gcd: the
longer of sub16 -> select and ult16 -> and2 -> select). F2/F3 = median min
met period over the k = 10 replicates of §0.6b.

| design | path | F2 ps | F3 ps | sky130hd-tt ps | vs F2 | vs F3 | sky130hd-tt-fwaxi ps | vs F2 | vs F3 |
|---|---|---|---|---|---|---|---|---|---|
| add32_ripple | a 32-bit add | 13879 | 14525 | 10639 | -23 % | -27 % | 7698 | -45 % | -47 % |
| add32_ks | a 32-bit add (model has no prefix adder) | 5405 | 5676 | 10639 | +97 % | +87 % | 7698 | +42 % | +36 % |
| mul16 | 16x16 mul | 8232 | 8705 | 7837 | -5 % | -10 % | 4248 | -48 % | -51 % |
| crc32_8 | xor fan-in 14, 3:1 select (init/en/hold) | 1976 | 1967 | 2556 | +29 % | +30 % | 2241 | +13 % | +14 % |
| skid32 | input m_ready -> or2 -> 3:1 select of m_data | 2644 | 1500 | 1911 | -28 % | +27 % | 1816 | -31 % | +21 % |
| gcd | 16-bit sub -> 3:1 select into A | 3865 | 4275 | 7184 | +86 % | +68 % | 5346 | +38 % | +25 % |

Mean |error| (add32_ks excluded: neither model has a prefix adder):
sky130hd-tt 34 % vs F2, 32 % vs F3 (max 86 %); fwaxi 35 % / 32 % (max 51 %).
Rank across the five designs: F2 orders ripple > mul16 > gcd > skid32 > crc32_8.
sky130hd-tt gives ripple > mul16 > gcd > crc32_8 > skid32 (one swap, the
same crc32_8/skid32 swap F3 makes, §0.6c2); fwaxi also swaps mul16/gcd
(its mul16 is half the measured value).

Reading:
- Neither model predicts an absolute period better than ~30 % on these
  designs. The errors are not one model's calibration: both overpredict
  gcd and crc32_8 and underpredict add32_ripple, i.e. the hand-written
  operator path and the synthesis context (the rung flow sets ABC's target
  from the clock period; an isolated operator is characterized at one fixed
  target) dominate. A table of isolated operators cannot see that yosys/ABC
  restructures sub16 -> select (gcd) or the CRC XOR network.
- The two models differ mostly in method, not in data quality: fwaxi has no
  placement and a 3000 ps ABC target, so its arithmetic (add, mul) is
  30-45 % faster than `sky130hd-tt` and further from F2/F3; `sky130hd-tt`
  is closer on the arithmetic designs (mul16 -5 %, ripple -23 %) and ranks
  the designs better. fwaxi's one real addition is the `ripple` flag (series
  adds overlap bit by bit in `proc/timing.py`), a timing-analysis option,
  not a measurement.

**Verdict: one model, `sky130hd-tt`.** It is v2 with provenance, measured
with placement (closer to the F2/F3 rungs the explorer uses), nearer on the
arithmetic designs, and ranks the designs as F3 does. The `ripple` behaviour
should move onto it (`"ripple": 1`), and `sky130hd-tt-fwaxi` be kept only as
a test fixture for `test_delay_model` / `test_proc_timing` (the two
zuspec-synth tests that load it); that edit is left as a follow-up, not done
here. Consequence for 0.8 and phase 1: the delay model is a pre-filter for
ordering candidates, not a QoR number; absolute periods come from F2 or
higher rungs, and the explorer needs a prefix-adder operator (or a structure
tag) before it can rank adder architectures from the model alone.

## 0.8 Phase-0 verdict: minimum detectable effect and replication rule

From the 0.6b-0.7 data only; no new tool runs. "Replicate" = the design or
one of its perturbed copies (renamed, reordered, `clk_io_pct` jitter,
§0.5c); the tools themselves are treated as deterministic per input (the DB
cache relies on that; a repeated identical run was not re-measured).
Minimum detectable effect (MDE) = the widest gap between two evaluations
of the *same* design that the rule below can still produce; a difference
between two variants counts only if it is larger.

How far apart two median-of-k evaluations can land: every k-subset of the
10 replicates, (max - min) of the subset medians / median of all 10.
Script: `python3 explore/results/noise/mde.py` (min met period only).

| design | pdk | rung | k=1 (band) | median of 3 | median of 5 |
|---|---|---|---|---|---|
| add32_ripple | sky130 | F2 | 16.3 % | 16.3 % | 7.5 % |
| add32_ripple | sky130 | F3 | 16.7 % | 16.3 % | 8.0 % |
| add32_ks | sky130 | F2 | 0.0 % | 0.0 % | 0.0 % |
| add32_ks | sky130 | F3 | 1.5 % | 1.4 % | 1.3 % |
| mul16 | sky130 | F2 | 0.0 % | 0.0 % | 0.0 % |
| mul16 | sky130 | F3 | 0.3 % | 0.1 % | 0.0 % |
| crc32_8 | sky130 | F2 | 0.0 % | 0.0 % | 0.0 % |
| crc32_8 | sky130 | F3 | 5.2 % | 3.1 % | 2.5 % |
| skid32 | sky130 | F2 | 0.0 % | 0.0 % | 0.0 % |
| skid32 | sky130 | F3 | 5.6 % | 3.3 % | 2.5 % |
| gcd | sky130 | F2 | 3.7 % | 3.7 % | 1.0 % |
| gcd | sky130 | F3 | 6.1 % | 6.0 % | 4.1 % |
| add32_ripple | asap7 | F2 | 8.1 % | 8.1 % | 3.6 % |
| add32_ripple | asap7 | F3 | 8.9 % | 7.8 % | 3.8 % |
| add32_ks | asap7 | F2 | 0.0 % | 0.0 % | 0.0 % |
| add32_ks | asap7 | F3 | 4.2 % | 4.1 % | 2.1 % |
| mul16 | asap7 | F2 | 0.0 % | 0.0 % | 0.0 % |
| mul16 | asap7 | F3 | 2.4 % | 2.4 % | 0.6 % |
| crc32_8 | asap7 | F2 | 0.0 % | 0.0 % | 0.0 % |
| crc32_8 | asap7 | F3 | 1.8 % | 1.8 % | 0.4 % |
| skid32 | asap7 | F2 | 0.7 % | 0.0 % | 0.0 % |
| skid32 | asap7 | F3 | 6.3 % | 1.9 % | 1.9 % |
| gcd | asap7 | F2 | 6.8 % | 4.2 % | 3.8 % |
| gcd | asap7 | F3 | 8.1 % | 6.3 % | 4.5 % |

Subsets are drawn from the same 10 replicates, so the k = 3 / 5 columns are
a best estimate, not an independent test. Median of 3 barely helps where
the noise is a few discrete levels (ripple, gcd F2); median of 5 halves it.

### Per rung

| rung | what it may decide | MDE (period) | replication rule | cost per variant |
|---|---|---|---|---|
| model (`sky130hd-tt`) | order candidates before any tool run; discard only those > 2x worse | ~2x (abs. error 30-86 %, §0.7) | none (analytic) | ms |
| F1 (generic synth) | logic-depth order (rho 1.0 vs F3 period, both PDKs); not area (cells rho 0.6) | ~2 % depth (add32_ks 2.2 %, all others 0) | k = 1 | ~2 s |
| F2 (synth + STA) | period and area between variants | 2 % (bisection tol) on 4/6 designs; else the design's band: up to 8 % (gcd, ripple) with median of 5 | k = 3; if the three disagree by > 2 %, extend to k = 5 and use the median | 3 x 12-25 s (k = 3), ~3 evals each |
| F3 (placed) | confirm F2 winners; any difference F2 cannot resolve | 2-4.5 % typical (median of 5); 8 % ripple sky130 | k = 5, median, `--max-evals 10` | 5 x 50-100 s |
| F4 (routed) | finalists only; quote absolute QoR | 1-2 % (k = 3, sky130, 2 designs: a sample) | k = 3, median, `--max-evals 10` | 3 x 80-270 s |

Same rules on sky130hd and asap7: the bands differ per design (ripple is
worse on sky130, gcd on asap7) but not in a way that changes the rule.
Area: F2 area is 0 % noise except gcd (1.4 % sky130, 10 % asap7); F3 area
0-3 % (sky130) / 0.5-7 % (asap7); use F2 area, not F1 cells.

### Rules for phase 1

1. Every variant is evaluated over perturbed replicates, never one netlist:
   the add32_ripple bands are not tool randomness but a name-driven choice
   (which full-adder pin gets the carry) that is the same netlist decision
   in both PDKs and survives placement. A variant comparison on one
   replicate would measure the naming.
2. Two variants differ at a rung only if their medians differ by more than
   that rung's MDE for the design; measure the design's own band at
   k = 5 (F2 cheap) once, before ranking its variants, and use the defaults
   above (F2 8 %, F3 8 %) until then.
3. F2 differences below the design's F2 band do not predict F3 (gcd within-
   design rho 0.35 / -0.22, §0.6c2); send them to F3 with k = 5.
   F2 differences that are structural (ripple's levels, 8-16 % apart) carry
   to F3 (rho 0.93).
4. F3 is a ranking proxy for F4; quote routed QoR from F3 only with the
   offset of §0.6c3 (sky130: ~-6 % period, ~+11 % area; asap7 not sampled).
5. The delay model filters, it does not rank closely: it needs a
   prefix-adder operator before it can tell ripple from Kogge-Stone.
6. Bisection to 2 %: F2 converges in ~3 evals; F3 and F4 need
   `--max-evals 10` (6 left 15 % brackets). skid32 asap7 F3 does not close
   below ~6 % (non-monotone slack): treat it as +-6 %.

**Verdict: phase 0 exit met; phase 1 can start at F2 with F3 confirmation.**
The phase-0 "if it fails" test (block noise as large as T1 option effects)
does not fire: the one T1 option measured, ripple vs Kogge-Stone, differs
2.6x at F2 (13879 vs 5405 ps) and 2.6x at F3 (14525 vs 5676 ps) on sky130, far above the worst
band (16.7 %). Whether smaller T1 options (a few %) are visible depends on
the design: below ~2-4 % only on the quiet designs, and only at F2/F3 with
k = 5.

Not covered: axi_dma (from fw-verilog-axi) was not added (0.5); F4 sampled
on sky130 only, k = 3, two designs; repeat-run determinism of the tools not
measured; the skid32 sky130 F2 > F3 and gcd asap7 F3 < F2 anomalies not
explained (guess: placement-time repair).
