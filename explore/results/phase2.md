# Phase 2 results: search against ground truth

Plan: `exploration.md` §7 "Phase 2 steps (batch 4)".

## 2.0 Gate: is area really period-free?

**Period reaches ABC: no (before the fix).** Fixed in liborfs; addN and
mulN period sweeps are being rerun. Phase-1b §1b.4/§1b.5 verdicts for addN
and mulN are superseded until the rerun is compared.

### Evidence

The flow passed the period to yosys, but not on to ABC. `synth_preamble.tcl`
ran `abc -script abc_speed.script ... -D <P>` (the log says "Setting clock
period to <P>", and `-D 1000` is on the `abc` command line). yosys only
replaces `{D}` with `-D <P>` in its own built-in ABC scripts. With
`-script <file>` it just runs `source <file>`, and liborfs'
`abc_speed.script` (identical to upstream ORFS at the cached commit) has no
`{D}`. So ABC's `&nf`, `upsize` and `dnsize` ran with no delay target:
every run mapped and sized for best delay. Upstream ORFS has the same
inert `-D`.

Test: one config per design, synthesised (F2 synth only) at a period well
below the tightest swept, at the tightest swept, and at the loosest swept.
Files are in `explore/results/phase2/gate/` (`run_gate.sh`; the pre-fix
outputs are in `before/`; `gate_summary.txt` holds the tables below).

| Config | Node | Periods (ps) | Pre-fix netlist | Post-fix area (um2) |
|---|---|---|---|---|
| addN ks W32 | sky130hd | 1000 / 4000 / 25000 | one md5 at all three periods, area 4021.4 | 3781.1 / 3726.1 / 3726.1 |
| addN ks W32 | asap7 | 100 / 315 / 2000 | one md5, area 61.24 | 58.35 / 58.35 / 58.31 |
| mulN wallace S1 W16 | sky130hd | 500 / 1600 / 10000 | one md5, area 10762.8 | 10714.0 / 10702.8 / 10702.8 |
| mulN wallace S1 W16 | asap7 | 80 / 200 / 1250 | one md5, area 159.42 | 157.49 / 157.10 / 157.10 |

- Pre-fix: the netlists are byte-identical at all three periods, including
  a period 4-6x tighter than any swept. The cell-type histograms are
  identical too.
- Post-fix: the log says "ABC delay target: -D <P>". The netlist changes
  with the period. The number of cells stays the same, but the sizes
  change. For example, addN sky130 at 1000 ps vs 25000 ps uses
  `nor3_2`, `o21ai_2` and `a311oi_4` where the loose run uses
  `nor3_1`, `o21ai_0` and `a311oi_1`.
- What changes: area drops 0.3-7 % at every period, because `dnsize` now
  recovers area while slack allows. Inside the swept range the period
  still barely matters (0-0.3 %). Only periods below the swept range cost
  area (+1.5 % addN sky130). Mapping is the same; only sizing changes.
  So "area is period-free" was mostly true in shape, but absolute areas
  shift by up to 7 %, and that shift differs between configs. A config's
  achieved delay can now also depend on the target, because area
  recovery spends slack. Ranks and min periods must be re-measured.

### Fix (liborfs, branch `gpform-explore`, uncommitted)

- `share/scripts/abc_speed.script`: `&nf` -> `&nf {D}`,
  `upsize -c` -> `upsize {D} -c`, `dnsize -c` -> `dnsize {D} -c`. This is
  where yosys' own `ABC_COMMAND_CTR` puts `{D}`.
- `share/scripts/synth_preamble.tcl`: reads the period first, then writes
  `$OBJECTS_DIR/abc_run.script` with `{D}` replaced by `-D <P>` (or by
  nothing if there is no period, or if `ABC_DELAY_TARGET=0`), and passes
  that file to `abc -script`.
- The evaluation cache key hashes the liborfs package directory
  (`sha256_flow`), so every cached evaluation is now stale. New runs
  re-synthesise; old DB rows stay, under the old key.

### Rerun

`explore/results/sweep/run2_0.sh` (resumable; status in `run2_0.status`)
reruns the 1b.3 at-period sweeps for addN and mulN on both nodes. The
pre-fix JSONs moved to `explore/results/sweep/prefix_abcD/`. The phase-1
sweeps used as `--prior` (min-period pruning) are pre-fix. Pruning there
is at 1.25x, and post-fix delay at a tight target is no worse, so the
pruning stays safe.
crcN, axireg and axififo sweeps are still pre-fix. They are only used as
sanity cases (crcN) or ranked by F3 (axireg), but their absolute areas
carry the same bias.

Tool time for the rerun: 9142 s (2.5 h) summed `tool_time_s` over the 20
addN/mulN `*_at*.json` (10 sweeps per design, both nodes); wall time was
longer because background jobs died at step ends and were restarted.

Result (`python3 explore/results/phase2/cmp_prefix.py explore/results/sweep/{addN,mulN}_*_at*.json`):

- Area per variant: -0.4..-8.5 % (addN sky130hd, median 0 to -0.4 %),
  -2.9..-4.2 % median (addN asap7), -0.5..-0.8 % median (mulN). Never larger.
- Feasibility flips (variant met timing only after the fix): 5, all addN
  (asap7 500/800, sky130hd 6300).
- Picks changed in 4 of 59 (sweep, group) pairs, all asap7:

| sweep | group | pre -> post | post-fix gap | within noise? |
|---|---|---|---|---|
| addN asap7 1250 | W32 | bk -> ripple | 46 vs 45 um2 (2.2 %) | resolution: asap7 area is reported in whole um2; 1 um2 step |
| addN asap7 2000 | W32 | bk -> ripple | same | same |
| addN asap7 800 | W24 | sklansky -> bk | 36 vs 34 (5.9 %) | **no**: bk met timing only after the fix (was infeasible) |
| mulN asap7 500 | W12 | wallace -> array | 97 vs 96 (1.0 %) | yes (band 1 %, 1 um2 step) |

  The sweeps' `band_F2_pct.area` is 1 % everywhere; on asap7 one um2 is
  2-4 % of a small adder, so three of the four changes are one rounding
  step, i.e. ties. Only addN asap7 W24 @800 is a real change, and it comes
  from feasibility (period reaching ABC), not from area.
- `verdict.py --period`: same verdicts as 1b.4 except addN asap7 area F2
  "differs" 4/5 (was 5/5). Conclusion of 1b.4 (period changes the pick
  for addN/mulN; area otherwise ~flat) stands; the post-fix sweeps are
  the ground truth for 2.2.

## 2.1 Studies, trials and oracles

`zuspec.synth.explore.study` (zuspec-synth, branch `gpform-sync`, uncommitted)
plus `study` / `trial` tables in `db.py` (additive DDL, schema version unchanged).

- A **study** = one search: design, PDK, period, target (objective "min F2
  area, feasible at period", fixed params, searched params), algorithm, seed,
  budget (max trials / max tool seconds), state (new/running/stopped/done),
  result (best). A **trial** = one proposal: choices, variant name, state
  (running/done), oracle result, tool cost, and the evaluations it used
  (replicate name, seed, rung, PDK, period -> `evaluation` rows).
- **Oracle** `(design, choices, period) -> {status, feasible, area, wns, cost_s, evals}`.
  `ReplayOracle` reads at-period sweep JSONs (sweep-skipped configs are
  infeasible, cost 0; absent configs `missing`); `LiveOracle` emits/elaborates
  the variant and runs k F2 replicates at the period through `evaluate`
  (cache first), like `sweep --at-period`. LiveOracle is not yet exercised
  with tools (first use: 2.4).
- **Resume**: algorithms are deterministic in (params, seed, tells); a
  restarted study replays its done trials into a fresh algorithm (checking
  each ask matches) and re-asks a trial left `running` by a kill.
- Algorithms so far: `exhaustive`, `random` (without replacement); 2.3 adds the rest.
- Tests `tests/test_explore_study.py` (10): replay oracle; exhaustive/random
  find the best; budget stop then continue (only new configs evaluated);
  kill after 0/1/5/11 oracle calls, reopen DB, resume -> same best as an
  uninterrupted study, 12 evaluations in total, none repeated.
- CLI: `python -m zuspec.synth.explore.study --db D run --name N --design addN
  --pdk asap7 --period 2000 --fix WIDTH=32 --replay <sweep JSONs> [--seed S]
  [--algorithm random] [--max-trials N]`; `... --db D list`. Replay on the
  real addN asap7 32-bit sweeps: at 2000 ps both seeds pick ripple (45 um^2),
  at 315 ps all four architectures are sweep-skipped (no feasible point).

## 2.2 Ground truth

`python3 explore/results/phase2/ground_truth.py` (repo root) writes
`explore/results/phase2/ground_truth.json`: 369 cases, one per (design,
node, width/depth group, period, objective, F2|F3) from the at-period
sweeps, i.e. the cases of `verdict.py --period`. Per case:

- `best` / `best_area`: least area among variants that are feasible at the
  period and admissible under the objective (area only; mulN latency in ns;
  axireg throughput >= 1; axififo no AW/AR wait; crcN bandwidth in bits/ns).
  Ties broken by name.
- `band_pct`: the sweep's `band_F<n>_pct.area`, at least 1 %; `hits`: every
  admissible feasible variant within the band of `best_area` (a search
  succeeds when it finds any of them). `best: null` means no feasible
  admissible variant (a search should report "none").
- `variants`: every variant of the group with choices, feasible, area,
  admissible; sweep-skipped ones (prior min period > target) are included
  as infeasible with `skipped: true`, so `space` = size of the search space.
- `params`: the choices the search varies (group keys are fixed);
  `flow`: post-fix for addN/mulN, pre-fix for the rest (see 2.0).

| design | cases | with a feasible pick | with ties (>1 hit) | space per case |
|---|---|---|---|---|
| addN | 76 | 64 | 18 | 4 |
| axififo | 76 | 68 | 8 | 4 |
| axireg | 32 | 25 | 0 | 26 |
| crcN | 81 | 55 | 0 | 4 |
| mulN | 104 | 84 | 1 | 8 |
| all | 369 | 296 | 27 | |

Spot check against `verdict.py --period` (addN/mulN W16/W32, both nodes,
area F2): every pick equals the verdict pick or lies in its tie set
(verdict breaks ties by file order: e.g. addN W16 sklansky (+2) there,
bk with 3 hits here). Per-design/node/objective counts: run the script.

Note for 2.3: the spaces are tiny (4, 8 or 26 variants per case), so
evaluations-to-band is bounded by 4/8/26; axireg (26) and mulN (8) are the
only cases where search can beat exhaustive by much.

## 2.3 Search algorithms

### 2.3a The algorithms (`zuspec.synth.explore.study`, `ALGORITHMS`)

All are ask/tell, deterministic in their seed (so studies resume by
replay), and never propose a point twice. Tests:
`packages/zuspec-synth/tests/test_explore_algos.py` (no repeats,
determinism, Study + replay finds the best, kill-and-resume for each).

| name | what it does |
|---|---|
| `exhaustive` | every point, fixed order |
| `random` | uniform without replacement (baseline) |
| `descent` | coordinate descent: from a seeded random start, all untried values of one parameter with the rest held at the incumbent, move to the best, next parameter (seeded order); a round with no improvement restarts from a random untried point. Not *bottleneck*-guided: replayed sweeps carry no per-parameter bottleneck, so the order is seeded. |
| `local` | one untried Hamming-1 neighbour of the best point seen (then of the next best), else a random untried point |
| `tpe` | Optuna 5.1 `TPESampler(seed, n_startup_trials=3)`, categorical params; repeated suggestions are told their known value and not counted; infeasible = 1e12 penalty. Optuna installed into the venv with `uv pip install --python packages/python/bin/python optuna` (no pip in the venv). |
| `solver` | constraint solver with an outer optimisation loop, on **dv-solve** (`dv_solve.builder.SolveProblemBuilder` + `dv_solve.ctx.SolveCtx.solve(seed)`; importable from the venv). Hard: evaluated points excluded; area bound = exclude untried points whose area an additive model (least squares on all measured areas) *determines* to be above the best feasible area. Soft: user preferences by priority (none in the 2.3 runs). Stops on unsat, so it can stop early; with additive area it is exact. `backend='python'` is a pure-Python enumerator with the same constraints. |

Bound detail: a minimum-norm least-squares fit pruned the true best in a
toy (unidentified combinations get arbitrary estimates), so a point is
pruned only when its one-hot vector lies in the row space of the
measured ones. The bound is computed in Python and handed to dv-solve as
exclusions; dv-solve picks among the rest (soft preferences, seed). A
linear area expression inside the solver (`ite` sums, `BIN_SLE` bound)
worked in a prototype but cannot express the identifiability condition.

dv-solve note (for 2.6): `SolveCtx.optimize(obj_var, minimize)` exists, a Python binary search over solve() calls; the 2.3a solver loop does its own outer bound loop instead (the objective is measured, not a solver expression).

### 2.3b Each method scored against the ground truth

`direnv exec . python explore/results/phase2/score_algos.py --F F2` (and
`--F F3`); under 10 s each, no tool jobs. Writes
`explore/results/phase2/score_{F2,F3}.json` (evals per case x algorithm x
seed) and `score_{F2,F3}.csv` (fraction of runs in band after k
evaluations, per design x algorithm: the 2.3c curves). Every case of
`ground_truth.json`, 20 seeds (0..19) per algorithm.

Counting: one evaluation = one told point that is a cached variant.
The space given to the algorithm is the product of the distinct values;
for axireg that is 27 combinations against 26 variants (0/0/0 is not in
the space), and the missing one is told infeasible at no cost. Skipped
variants (sweep did not run them) are told infeasible and cost 1.
Feasible = feasible and admissible (the case's objective constraint).
"Band" = a `hits` member has been told. Success = band within
ceil(20 % of space) evaluations (1 for 4-point spaces, 2 for mulN, 6 for
axireg). `exhaustive` is one fixed order, the same for every seed: its
numbers say where the best happens to sit in that order, not a method.

**F2** (cases with a feasible point; median / p90 evals to band / success):

| design | space | cases | exhaustive | random | descent | local | solver | tpe |
|---|---|---|---|---|---|---|---|---|
| addN | 4 | 33 | 2 / 3 / 33% | 2 / 4 / 34% | 2 / 4 / 38% | 2 / 4 / 35% | 2 / 4 / 37% | 2 / 4 / 37% |
| axififo | 4 | 36 | 1 / 1 / 100% | 2 / 4 / 38% | 2 / 4 / 27% | 3 / 3 / 31% | 2 / 4 / 29% | 2 / 4 / 24% |
| axireg | 26 | 13 | 3 / 6 / 100% | 12 / 24 / 18% | 11 / 23 / 31% | **8 / 11 / 41%** | 10 / 22 / 15%, stops early 1% | 10.5 / 22 / 33% |
| crcN | 4 | 28 | 2 / 3 / 46% | 2 / 4 / 26% | 2 / 4 / 26% | 3 / 4 / 26% | 2 / 4 / 23% | 2 / 4 / 25% |
| mulN | 8 | 42 | 5 / 8 / 29% | 5 / 8 / 21% | **4 / 6 / 28%** | 4 / 8 / 25% | 4 / 7 / 26%, stops early 4% | 4 / 7 / 29% |

**F3**: same picture (axireg local 8 / 11 / 42 %, tpe 11 / 22 / 31 %,
random 12 / 24 / 19 %; mulN descent 4 / 6 / 30 %, random 5 / 8 / 20 %;
solver stops early 3 % on mulN, 0 % on axireg).

Cases with no feasible point (F2: 10 addN, 4 axififo, 5 axireg, 14 crcN,
14 mulN): every method spends the whole space (4, 8 or 26) to show that
nothing fits; the solver loop cannot prune without a feasible area.

Reading:
- The spaces are 4, 8 and 26 points. On the 4-point cases (addN,
  axififo, crcN) no method is distinguishable from random: there is no
  structure to exploit in two or three evaluations. Only axireg (26) and
  mulN (8) separate methods.
- axireg: `local` is the only one clearly better than random (median 8
  vs 12, p90 11 vs 24, 41 % vs 18 % within 6). `descent` and `tpe` help
  at the median of success (31-33 %) but not at p90. The `solver` loop
  is no better than random: its additive area model only prunes once
  enough points are measured to identify each parameter's effect, which
  on 26 points comes late.
- mulN: every adaptive method saves about one evaluation at the median
  (4 vs 5); `descent` has the best p90 (6 of 8).
- The solver loop misses the band in 4 % of mulN F2 runs: it stops on
  unsat after pruning the best with an additive model that does not hold
  for ARCH x STAGES (area is not additive there). 1 % on axireg.

**Shortcut** ("one synthesis per config, then a period check"): a
config's F2 area in these sweeps is identical at every period of its
group in 309 of 310 configs (asap7 areas are whole um2), so the
shortcut is legal for F2. F3 (post-route) differs in 113 of 304 configs,
by placement noise. Counted by rerunning each (design, PDK, group,
objective) loosest period first with a shared synthesis cache: a config
costs 1 the first time it is synthesized in the group, and later periods
only check its timing. Sum over the 44 groups of the median over seeds:

| algorithm | F2 syntheses, each period alone | F2 with shortcut | saved | F3 alone | F3 with shortcut |
|---|---|---|---|---|---|
| exhaustive | 767 | 284 | 63% | 591 | 208 |
| random | 922 | 290.5 | 68% | 709.5 | 240 |
| descent | 872 | 288 | 67% | 660.5 | 247 |
| local | 891 | 301 | 66% | 687 | 249 |
| solver | 941 | 296.5 | 68% | 740 | 258 |
| tpe | 921.5 | 296.5 | 68% | 727.5 | 269 |

The shortcut saves about two thirds whatever the method, far more than
any method saves over random. Much of it is the no-fit cases (the
tightest periods, which alone cost the whole space each); with the
shortcut they pay only for configs the looser periods did not already
synthesize (not broken out). With it, the per-group cost tends to the
group's number of distinct configs (304 F2), so search order matters
little across periods on spaces this small.

### 2.3c Curves and which method wins

Fraction of runs (cases with a feasible point x 20 seeds) that have told
a band member after k evaluations, from `score_F2.csv` (cumulative; no
PNG: matplotlib is not in the venv). F3 differs by at most 0.09 in any
cell, same ranking.

axireg (26 points, 13 cases):

| k | 1 | 2 | 3 | 4 | 6 | 8 | 12 | 16 | 26 |
|---|---|---|---|---|---|---|---|---|---|
| random | 0.10 | 0.13 | 0.18 | 0.18 | 0.18 | 0.28 | 0.53 | 0.65 | 1.00 |
| descent | 0.03 | 0.08 | 0.10 | 0.15 | 0.31 | 0.41 | 0.61 | 0.71 | 1.00 |
| **local** | 0.05 | 0.13 | 0.20 | 0.27 | **0.41** | **0.56** | **0.96** | **1.00** | 1.00 |
| solver | 0.03 | 0.05 | 0.07 | 0.10 | 0.15 | 0.32 | 0.61 | 0.75 | 0.99 |
| tpe | 0.05 | 0.10 | 0.15 | 0.21 | 0.33 | 0.39 | 0.59 | 0.71 | 1.00 |
| (exhaustive order) | 0.00 | 0.00 | 0.54 | 0.54 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

mulN (8 points, 42 cases):

| k | 1 | 2 | 3 | 4 | 6 | 8 |
|---|---|---|---|---|---|---|
| random | 0.10 | 0.21 | 0.31 | 0.49 | 0.73 | 1.00 |
| **descent** | 0.15 | 0.28 | 0.42 | 0.54 | **0.90** | 1.00 |
| local | 0.13 | 0.25 | 0.38 | 0.54 | 0.78 | 1.00 |
| solver | 0.15 | 0.26 | 0.38 | 0.53 | 0.84 | 0.96 |
| tpe | 0.15 | 0.29 | 0.40 | 0.52 | 0.84 | 1.00 |
| (exhaustive order) | 0.19 | 0.29 | 0.38 | 0.41 | 0.69 | 1.00 |

Which method wins, and why:
- **axireg: `local`.** It finds the band in 96 % of runs within 12 of 26
  evaluations (random 53 %, the others 59-61 %). The space has structure
  a neighbour search uses: the Hamming-1 neighbours of a good point
  (change one parameter) are mostly good, so after a few random starts
  the walk stays in the good region. `descent` and `tpe` help in the
  middle (k = 6-8) but flatten after; they spend evaluations on
  exploration that this small space does not repay.
- **mulN: the adaptive methods save about one evaluation** over random
  (median 4 vs 5); `descent` is best at k = 6 (0.90 vs 0.73). With 8
  points that is the most any method can show.
- **4-point spaces (addN, axififo, crcN): nothing separates.** Two or
  three evaluations leave nothing to learn from.
- **The solver loop is no better than random**, and is the only method
  that can stop without the best (4 % of mulN runs, 1 % of axireg; F3
  3 % / 0 %). Its additive area model (area = sum of per-parameter
  effects) does not hold where ARCH x STAGES interact, so a "cannot
  beat the incumbent" constraint prunes the true best. Fixes: add
  pairwise interaction terms for parameters known to interact (or fit
  them once enough points exist), or prune only with a margin (drop a
  point only if its predicted area exceeds the incumbent by more than
  the model's largest residual so far). Either keeps it exact; neither
  is worth doing until the spaces are large enough for pruning to pay.
- **The shortcut beats every method.** One synthesis per config, reused
  across clock periods with a timing check, saves 63-68 % of F2
  syntheses whatever the search order (2.3b), far more than the best
  method saves over random (about 4 of 12 on axireg, 1 of 5 on mulN).
  Recommendation: make the shortcut the default for F2 (synthesis
  area); for F3 it is approximate (post-route area moves by placement
  noise in 113 of 304 configs).
- **The spaces are too small to rank methods firmly.** Only one design
  (axireg, 26 points, 13 cases) separates them clearly; the answer for a
  100- or 1000-point space may differ (TPE and the solver loop are built
  for spaces where random needs many tries). This feeds 2.5: the next
  space enlargement should give at least one design a few hundred
  points with known interacting parameters, so the ranking and the
  solver-loop fix can be tested.

Default for 2.4: `local` with the shortcut.

## 2.4 Live study, killed and resumed

Command (repo root; script `explore/results/phase2/live24/run.sh`, logs
`run1.log`, `run2.log` beside it):

    direnv exec . python -m zuspec.synth.explore.study --db explore/db/explore.sqlite \
      run --name live24 --design mulN --pdk sky130hd --period 3200 \
      --fix WIDTH=16 --algorithm descent --seed 0 -k 3

mulN WIDTH=16 (ground truth has a WIDTH=16 group), space 8 (ARCH x
STAGES), period 3200 ps (not in any cached sweep, so every evaluation is
a live F2 run), k = 3 perturbed replicates per config.

**Kill.** After trials 0 and 1 were `done` and trial 2 (wallace, STAGES=0)
was `running` with 2 of its 3 replicates synthesized, the study process
got SIGTERM (by PID). The trial row stayed `running`, the study `running`.

**Resume.** The same command again: it re-asked trial 2, reused the two
replicates already in `evaluation` (log shows them without `(ran)`), ran
only `__p2`, and went on to trial 7. `trial` table: 8 rows, n = 0..7, all
`done`, 8 distinct configs, no config evaluated twice; study `done`.
Lost work from the kill: only the in-flight replicate.

| n | ARCH, STAGES | feasible @3200 | area (median, um2) | worst WNS (ps) |
|---|---|---|---|---|
| 0 | wallace, 2 | no | 12910 | -2500 |
| 1 | array, 2 | no | 13602 | -2883 |
| 2 | wallace, 0 | no | 9429 | -4630 |
| 3 | wallace, 1 | no | 10697 | -2629 |
| **4** | **wallace, 3** | **yes** | **15170** | **+500** |
| 5 | array, 3 | no | 15676 | -1635 |
| 6 | array, 0 | no | 8481 | -9772 |
| 7 | array, 1 | no | 10703 | -4438 |

(From the `evaluation` rows at clock_target_ps = 3200; F2 runtime per
synthesis 2.0-3.0 s, sum 56.9 s.)

**Exhaustive check.** `descent` restarts from an untried point until the
space is used up, so with no `--max-trials` the study itself is the
exhaustive run at k = 3: all 8 configs at 3200 ps. Only wallace/3 meets
timing (all 3 replicates WNS +500..+559 ps), so the study's pick
(`mulN__v7e733363`, area 15170) is the exhaustive best. Descent reached it
at the 5th evaluation (n = 4). It agrees with the cached ground truth
around it: at 4000 ps the WIDTH=16 best is the same variant, same area
(15170; area is period-free, 1b); at 2500 nothing is feasible.

**Tool time.** 51.6 s of recorded F2 time for 24 syntheses (the `cost_s`
sum; trial 2 counts only its resumed replicate), plus 6.0 s for the
two replicates done before the kill: 56.9 s (`evaluation.runtime_s`), ~2.4 s per synthesis.
Wall time 26 s (run 1) + 60 s (run 2).

**Findings.**
- Kill and resume works live, at replicate granularity: evaluations are
  committed one by one, so a resumed trial re-runs nothing that finished.
- A killed trial is left `running` until the study is resumed; nothing
  marks it stale. Harmless (resume reuses it) but a status listing shows
  it as running while no process exists.
- The `cost_s` of a resumed trial counts only the resumed part; the time
  of the killed run is not recorded anywhere. Fine for search scoring,
  wrong for a tool-time budget (`--max-cost-s`) across restarts.
- Mostly-infeasible spaces give descent little to descend on: 7 of 8
  points fail timing and are ranked by area alone, which steers away from
  the one feasible point (the largest). A feasibility-aware order
  (prefer more STAGES when WNS < 0) would have found it at once; this is
  the bottleneck-guided order the plan asked for, now possible live
  because WNS comes back with every evaluation.

## 2.5 Verdict

Exit criteria (exploration.md §7 Phase 2): "a search reaches a variant
within the noise band of the exhaustive best using a small fraction of
the space (target: 20 % or less on spaces of 100+ points), and a study
survives a restart."

| criterion | verdict | evidence |
|---|---|---|
| study survives a restart | **met** | 2.1 unit tests (replay kill/resume, same answer, no repeats); 2.4 live: SIGTERM mid-trial, resume reused 2 of 3 replicates, no config run twice, pick = exhaustive best |
| band reached with <= 20 % of a 100+-point space | **not testable; not met on what exists** | No space at one target has 100+ points: area is period-free (1b), so the search space is the configs, 4 / 8 / 26. On axireg (26), 20 % = 5 evals: `local` 0.40 of runs in band (random 0.18, tpe 0.28, descent 0.24, solver 0.12). `local` needs 12 evals (46 %) for 0.96. mulN (8): 20 % is under 2 evals; descent/tpe 0.29 at k = 2 vs random 0.21 |
| search beats random | **met on axireg, marginal on mulN** | axireg: local 0.96 vs random 0.53 at k = 12; mulN: ~1 eval saved (median 4 vs 5); 4-point spaces (addN, axififo, crcN): no separation |

The plan's "if it fails" note holds: with these spaces the shortfall is
the space size, not the algorithm or the noise handling (2.4 live and
the replay agree; no method was misled by noise).

**Which algorithm, at what cost.** Default: `local` (neighbour search
around the best so far) with the shortcut (one synthesis per config,
reused across clock periods with a timing check). The shortcut saves
63-68 % of F2 syntheses in every method, more than any ordering saves
over random (~4 of 12 on axireg, ~1 of 5 on mulN). Live cost at this
scale is small: mulN W16 sky130hd, 8 configs x k = 3, 57 s of tool
time. Add WNS-guided moves to `descent` (below) before comparing again.

**How much of the result is the small space.** All of the ranking. With
8-26 configs per target an exhaustive run costs 1-2 minutes of F2 tool
time, so no search pays for itself yet, and TPE and the solver loop
(built for spaces where random needs many tries) have no room to learn.
The solver loop's 1-4 % misses come from its additive area model
(ARCH x STAGES interact); its fixes (interaction terms, margin pruning)
need a bigger space to be tested.

### Next space enlargement: mulN with more encodings (recommended)

One design, a few hundred configs at fixed width, with parameters known
to interact. Proposed mulN parameters (fixed WIDTH = 16):

| parameter | values | notes |
|---|---|---|
| PPG (partial products) | and, booth4 | radix-4 Booth halves the rows |
| RED (reduction) | array, wallace, dadda | dadda new |
| FINAL (final adder) | ripple, ks, bk, sklansky | reuse addN prefix adders |
| STAGES | 0..5 | two more than now |

2 x 3 x 4 x 6 = **144 configs per width**; known interactions: RED x
STAGES (cut positions depend on tree depth), FINAL x period (prefix vs
ripple only pays at tight periods), PPG x RED (Booth narrows the
array-vs-tree gap). Adding WIDTH {8, 12, 16} as a functional value
gives 432 points but the search runs per width.

Cost estimate (guess; scaled from 2.4's ~2.4 s per F2 synthesis at
W16 sky130hd, bigger configs assumed ~3 s): ground truth with the
shortcut at k = 3 is 144 x 3 = 432 syntheses ~ 22 min per node per
width, ~1.8 h if swept honestly at 5 periods (ABC now sees the period,
2.0). W16 on both nodes: ~3.5-4 h tool time. RTL work: Booth PPG,
Dadda reduction, final-adder selection in `mulN.v`, plus the testbench
checks over the new space: about 2 steps.

Rejected: axireg + more knobs (its implementation space is the 3 x 3 x 3
REG_TYPE settings, 26 legal; other parameters are functional widths);
crcN width parameter (functional only, 4 configs; a width is a fixed
value, not a search dimension); phase-4 option trees (right next step
after the search is shown to scale, not before).

### Harness fixes found in 2.4 (before the enlarged run)

- **Stale `running` trials:** record the study process PID and host;
  `list` shows a trial whose process is gone as `stale`, and resume
  marks it so.
- **Cost across restarts:** record per-evaluation runtime in the trial
  when each replicate finishes (already in `evaluation.runtime_s`), and
  compute study cost from evaluations, so a `--max-cost-s` budget counts
  the killed run's work.
- **WNS-guided descent:** when the current point misses timing, order
  moves by the parameter that most improves WNS (more STAGES, faster
  FINAL) before area; 2.4 found the only feasible point at eval 5 of 8
  where this would find it at eval 2.

## 2.6 Optimisation inside dv-solve

Note: `docs/design/research/dv-solve-optimisation.md`. Solver-loop
counters (`explore/results/phase2/dvs26/measure.py` -> `measure.json`,
F2, 20 seeds): mulN 5.2 solve() calls per run, 0.04 ms each; axireg
16.4 calls, 0.11 ms each; unsat ends 3 % / 1 % of runs. Solver time is
four orders of magnitude below synthesis time; the requirements are
about expressing the bound and objective inside the solver (tables,
objectives, lexicographic MaxSAT softs, incremental scopes), not speed.
