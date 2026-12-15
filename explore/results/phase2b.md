# Phase 2b: a space big enough to test search

Plan: `exploration.md` §7 "Phase 2b steps (batch 5)". Phase 2 results:
`explore/results/phase2.md`.

## 2b.1 Harness fixes (done 2026-12-15)

Code: `packages/zuspec-synth/src/zuspec/synth/explore/study.py`, `db.py`;
tests `packages/zuspec-synth/tests/test_explore_study2b.py` (6 new; explore
suite 70 passed, 2 skipped; was 64).

- **Stale running trials.** `study` table gains `pid` and `host` (additive
  columns, added on open of an old DB; no schema bump). `Study.run` records
  its own PID/host, and on start marks any trial left `running` as
  `stale` (then re-evaluates it as before, reusing finished replicates).
  `study_state(row)` reports a `running` study whose recorded process is
  gone (same host, `kill(pid, 0)` fails) as `stale`; `study ... list`
  prints it, plus `stale trial <n>` / `running trial <n>` for open trials.
  Another host's PID is reported as recorded (unknown, not stale).
- **Cost across restarts.** `Study.spent(variant, since)` sums
  `evaluation.runtime_s` for the variant and its `__p<k>` replicates at the
  study's platform created since the trial row was created. A live trial's
  `cost_s` is the larger of that and what the oracle reports, so a trial
  resumed after a kill counts the killed run's replicates; evaluations
  cached before the trial (another study, a sweep) still cost 0. On resume
  the pending trial's already-spent time counts against `--max-cost-s`
  before anything runs (test: 6 s + 4 s spent reaches a 10 s budget).
  Replay studies are unchanged (no evaluation rows; oracle `cost_s`).
- **WNS-guided descent.** `timing_hints(space_doc)`: per parameter, values
  from worst to best expected WNS: a `wns_order` list in the space
  description when given, else ascending for a numeric `latency`
  parameter (STAGES). While the incumbent misses timing, `descent` moves
  next the parameter with a faster value left (fastest first), then an
  unhinted one by the best WNS gain its single-parameter moves showed so
  far, then hinted ones that can only get slower; any improvement re-plans
  from the new incumbent. Feasible incumbents: the old seeded round-robin.
  The CLI passes the hints from the design's `space.json`
  (`make_algorithm`); other algorithms ignore them.

Replay of 2.4's live24 case (mulN W16 sky130hd @3200, 8 configs, only
wallace/3 feasible), eval at which the feasible point is first found, 20
seeds:

| descent | evals to the feasible point (sorted) | max |
|---|---|---|
| WNS-guided (STAGES hint from `latency`) | 1,1,1,2,2,2,2,2,2,2,2,2,2,3,3,3,3,3,3,3 | 3 |
| WNS-guided, no hints (learned gain only) | 1,1,1,2,3,3,3,3,4,4,4,4,5,5,5,5,5,5,5,5 | 5 |

Done-when met: tests pass; guided descent reaches the feasible point by
eval <= 3 from every start.

Notes:
- An existing descent study created before this change would not replay
  identically on resume (the move order changed); all phase-2 studies are
  finished, so nothing is affected.
- mulN's new FINAL / RED / PPG parameters (2b.2) should carry `wns_order`
  in `space.json` (e.g. FINAL ripple < bk < ks/sklansky) so they are hinted too.

## 2b.2 mulN: 144 implementation choices (done 2026-12-15)

`examples/explore/rungs/designs/mulN/mulN.v` now has parameters
PPG {and, booth4} x RED {array, wallace, dadda} x FINAL {ripple, ks, bk,
sklansky} x STAGES 0..5 (WIDTH 8/12/16 kept, functional) = 144 per width.

- **booth4**: radix-4 Booth, W/2+1 signed rows (full 2W-bit sign
  extension) plus one row holding the +1 negate corrections at bit 2i;
  16 rows -> 10 at W16 (W8: 6, W12: 8).
- **dadda** is a *row-level* Dadda schedule: per level, only as many
  3:2 groups as bring the row count to the next Dadda height (2,3,4,6,9,13,19..).
  Same depth as wallace, fewer early groups; not column-level Dadda with
  half adders. Every word-level schedule uses n-2 3:2 groups in total, so
  wallace vs dadda differ only in which (shifted) rows meet.
- **FINAL**: addN's prefix networks (`src()` copied) over 2W bits; ripple
  has 2W-1 levels. bk works at PW = 24 (non-power-of-2), checked by the W12 tb.
- **Cuts**: weights Booth PPG 2, 3:2 level 2, adder level 1; boundary 0
  (after PPG) may now be cut; two cuts never share a boundary (pushed to
  the next one); elaboration fails if STAGES registers cannot be placed
  (never happens in the 432 configs).
- **Old points**: ARCH=array|wallace == PPG=and, RED=array|wallace, FINAL=ks
  with the same structure and cut placement (by construction: PG=0, same
  ng(), same ks src(), same cut rule when no collisions; not netlist-diffed).
  Old RTL/space/tb: `explore/results/phase2b/mulN_v1/`. Old variant copies
  `mulN__v*` keep their old RTL; new choice sets hash to new names.
- `space.json`: `wns_order` RED [array, dadda, wallace], FINAL [ripple, bk,
  sklansky, ks] (guesses); PPG unhinted (booth saves a level or two but adds
  encode/select delay; sign unclear). STAGES hinted by `latency`.
- tb unchanged except a comment (it only needs P_WIDTH, P_STAGES; exp
  buffer holds 1+S <= 7).

Checks:
- `explore/results/phase2b/mulN_tb_all.sh <W>` (iverilog, wrapper DUT, 8
  in parallel): W16 144/144 PASS, W8 144/144, W12 144/144 (~20k vectors each).
- `python -m zuspec.synth.explore.space --flow examples/explore/rungs
  --design mulN --fix WIDTH=16 --emit`: "144 legal, 0 failed to elaborate";
  the 144 emitted copies' own `tb/run.sh`: 144/144 PASS.
- explore pytest: 70 passed, 2 skipped.
- Space not yet recorded in the DB (no `--db`); 2b.3 does that.

## 2b.3 Ground truth: mulN W16, 144 configs, 2 nodes x 5 periods (done 2026-12-15)

Honest at-period sweeps (F2, k = 3 seeds, ABC sees the period), script
`explore/results/sweep/run2b_3.sh` (status `run2b_3.status`), outputs
`explore/results/sweep/mulN2b_<pdk>_at<P>.json`. Ground-truth cases
`mulN2b/<pdk>/WIDTH=16/<P>/<objective>/F2` added to
`explore/results/phase2/ground_truth.json` (old cases unchanged).

**Tool time**: ~1245 s per sky130hd period, ~1795 s per asap7 period (432
runs each, ~3-4 s per run); total ~15 200 s = **~4.2 h** (estimate was
3.5-4 h). The logs of restarted periods (sky130 6300: 426 s, asap7 315:
925 s) count only the runs after the restart.

**Picks** (least area meeting timing; band = 1 % noise band; "2nd" = next
feasible config, % above the pick; feasible = configs meeting P of 144):

| node | P ps | feasible | pick PPG/RED/FINAL/STAGES | area | 2nd | hits in band |
|---|---|---|---|---|---|---|
| sky130hd | 1600 | 0 | - (best WNS ~-1080 ps) | - | - | 0 |
| sky130hd | 2500 | 10 | and/wallace/sklansky/4 | 16684 | +2.5 % | 1 |
| sky130hd | 4000 | 54 | and/wallace/bk/2 | 12261 | +1.1 % | 1 |
| sky130hd | 6300 | 83 | and/wallace/ks/1 | 10686 | +0.7 % (and/dadda/ks/1) | 2 |
| sky130hd | 10000 | 120 | and/array/ripple/1 | 8598 | +6.9 % | 1 |
| asap7 | 200 | 0 | - | - | - | 0 |
| asap7 | 315 | 30 | and/wallace/bk/3 | 218 | +1.4 % | 1 |
| asap7 | 500 | 66 | and/dadda/ripple/2 | 170 | +10.0 % | 1 |
| asap7 | 800 | 105 | and/wallace/bk/1 | 142 | +3.5 % | 1 |
| asap7 | 1250 | 133 | and/array/sklansky/0 | 114 | +3.5 % | 1 |

Latency objective (sky130 lat <= 16 ns, asap7 lat <= 2.5 ns): same pick as
the area objective wherever it has one. sky130 6300 and 10000 have no
admissible feasible config under the latency cap (10000: 0 admissible;
6300: only STAGES 0, none meets timing), so those 2 cases are empty.

Findings:
- **Booth never wins**; PPG = and in all 8 picks. Every RED and three of
  the four FINAL choices win somewhere; STAGES falls with the period.
- The band holds **1 config** in 7 of 8 cases (2 at sky130 6300): search
  must find the exact best, not any of a cluster. This is the hard target
  2b.4 needs; at 20 % (29 evals) random search hits a 1-of-144 target with
  p = 0.20 per run.
- Non-empty cases: 8 area + 6 latency (the latency ones duplicate area
  picks), so 8 distinct targets for 2b.4. 4 cases are empty (2 no feasible
  config, 2 no admissible one).

**Shortcut** (`explore/results/phase2b/shortcut.py`: one seed-0 synthesis per
config at a reference period, estimated min period = Pref - WNS, area at
Pref; pick least area that meets P): **same pick as the honest sweep in all
14 non-empty cases**, with the reference at the loosest other period
(default) and at the tightest (`--ref tightest`). It never changed the pick
and never declared a feasible case empty or the reverse. So one synthesis
per config at one period, plus a period check, would have given the same
ground truth for ~1/15 of the tool time (144 runs vs 2160 per node). Caveat:
only checked on this design; area at Pref vs P differs by ABC's sizing, but
the order of configs did not change here.

## 2b.4 Search methods on the 144-config space (done 2026-12-15)

Replay scoring on the 20 mulN2b F2 cases, 20 seeds each, same counting
rules as phase 2.3b (`explore/results/phase2/score_algos.py`, imported):
`direnv exec . python explore/results/phase2b/score2b.py` (~5 min; tables in
`score2b_F2.md`, data `score2b_F2.json`, CDF `score_2b_F2.csv`).
`descent` = no hints, `descent_h` = WNS-guided (hints from mulN space.json).
14 cases have a pick (all 1 config in band but sky130 6300, 2).

**Evaluations to the band** (median / p90 / success within 29 evals = 20 %;
solver: share of runs that stop before the band):

| random | descent | descent_h | local | tpe | solver |
|---|---|---|---|---|---|
| 68.5 / 122 / 22 % | 34.5 / 106 / 43 % | 40 / 110 / 40 % | 29 / 68 / 52 % | 27 / 79 / 53 % | 37 / 86 / 34 %, miss 19 % |

Per case (median evals to band; `score2b_F2.md` has the full table): no
method wins everywhere. tpe is best on sky130 2500 (23) and asap7 500 (16);
local on asap7 800 (20-26) and sky130 4000 (28); solver on asap7 1250
(14-18), sky130 6300 (21) and 10000 (18); descent on asap7 315 (17).
descent_h is no better than plain descent here (40 vs 34.5 median): the
hint only orders moves while the current point misses timing, and the
guessed `wns_order` for RED/FINAL is not reliable (picks use wallace and
array, ripple and bk).

**Verdict on the phase-2 criterion "band reached within 20 % of a 100+-point
space": not met.** The best methods (tpe, local) reach the band within 29
evals in about half the runs (random: 22 %, i.e. 29/144 as expected); p90 is
68-122 evals. Cases with no feasible config cost every method all 144
evals (no method can prove "nothing fits" early).

**Solver interaction terms** (`SolverLoop(interactions=[(p, q)...])`, new;
unit test `test_solver_interactions_fix_non_additive_miss`):
`score2b.py --algos solver,solver_rs,solver_pr,solver_rs_pr --out solverx`
(`score2b_F2_solverx.md`, ~8 min):

| solver (additive) | + RED x STAGES | + PPG x RED | + both |
|---|---|---|---|
| 37 / 86 / 34 %, miss 19 % | 38.5 / 88 / 30 %, miss 14 % | 37 / 84 / 33 %, miss 17 % | 39.5 / 105 / 30 %, miss 14 % |

Interaction terms reduce the misses (19 -> 14 %) but do not remove them, and
cost a few evals; area on this space is not additive in a way two pair
terms capture (timing-driven sizing per period). The bound-pruning loop
stays unsafe as a default.

**Shortcut** (one synthesis per config across the periods of a node and
objective, loosest first; `explore/results/phase2b/shortcut_nonempty.py`,
over the 14 non-empty cases; with the empty cases in, every method
synthesises all 144 per group and the saving is just "each config once"):

| algorithm | syntheses, each period alone | with shortcut | saved |
|---|---|---|---|
| random | 975.5 | 454.5 | 53 % |
| descent | 649 | 438.5 | 32 % |
| descent_h | 694.5 | 446 | 36 % |
| local | 486 | 301 | 38 % |
| tpe | 515.5 | 341.5 | 34 % |
| solver | 586.5 | 343.5 | 41 % |

(sum over the 4 node x objective groups of the median over seeds). With
2b.3's finding that the shortcut never changes the pick, `local` + shortcut
is the cheapest sound combination (301 syntheses for 14 cases, ~21 per case
vs 144 exhaustive).

## 2b.5 Verdict (done 2026-12-15)

**Phase-2 exit criterion** ("a search reaches the noise band of the
exhaustive best using <= 20 % of a 100+-point space, and a study survives a
restart"):
- Restart part: met (2.4 live study; 2b.1 adds stale-trial detection and
  cost across restarts).
- Search part: **not met.** At 29 evals (20 % of 144) the best methods
  reach the band in about half the runs (tpe 53 %, local 52 %), against
  22 % for random. To reach the band in 90 % of runs, local needs 68 evals
  (47 % of the space) and tpe 79 (55 %), so the gap is about 2.3-2.7x
  in evaluations. Medians (27-29 evals) are right at the 20 % mark. The
  target is hard: the 1 % band holds exactly one config in 7 of 8 cases.
  Two of the 10 node/period cases have no feasible config, and every method
  pays all 144 evals to find that out.

**Default algorithm and cost**: `local` + the shortcut (one synthesis per
config across the periods of a node and objective, then a period check).
- The shortcut never changed a pick here (2b.3: 14/14 non-empty cases)
  and saves 32-53 % of syntheses (2b.4).
- local + shortcut: 301 syntheses for the 14 non-empty cases, ~21 per case
  against 144 exhaustive (and 2160 per node for the honest k = 3 sweep).
  Its p90 (68) is the best of all the methods.
- tpe is close (median 27 vs 29, success 53 vs 52 %) but has a worse tail
  (p90 79), needs optuna, and with the shortcut costs 341.5 vs 301. Keep it
  as the alternative.
- The solver bound loop is not safe as a default: it stops before the band
  in 19 % of runs (14 % with interaction terms). Keep it only for
  constraint handling (legality, fixed values, preferences), not to prune on
  a bound.
- WNS-guided descent did not help here (guessed hint order is wrong for
  RED/FINAL). Plain descent is between random and local.

**Next phase: 3 (estimator in the loop), not 4.** Reasons:
1. The open problem is cost per case, not the size of the space. Phase 2b
   shows model-free search tops out at ~50 % success at 20 %. The 2.3x tail
   gap is what a ranking model should close: phase 3's target is "match
   phase-2 results with >= 3x fewer F2+ evaluations", which on this space
   means ~10 evals per case instead of ~21-29.
2. The shortcut is already a crude estimator that works. One synthesis
   predicts period feasibility well enough to never change a pick. Phase
   3 turns this into a screen (F0/F1 rank, then promote), and it can be
   measured right away on the 144-config ground truth that now exists.
3. Empty cases (nothing meets P) cost 144 evals with any search. A bound
   from an estimator (or from one synthesis of the fastest configs) is the
   only way to stop early, and that is phase 3's pruning filter.
4. Phase 4 (option trees) makes spaces larger and conditional. Without a
   cheaper evaluator, the ~50 %-at-20 % search would get worse there, not
   better. Phase 4 also needs the estimator bounds to prune sub-trees.

**Next action** (first phase-3 item): score all 144 mulN W16 configs at
F0 and F1 on both nodes and measure Spearman rank correlation against the
2b.3 F2 ground truth (area, and min period from the shortcut), above the
1 % noise floor. Then replay local/tpe with an F1 screen (successive
halving: F1 on all, F2 on the top k) and count F2 evals to the band.
