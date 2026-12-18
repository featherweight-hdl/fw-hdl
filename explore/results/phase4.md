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

# Batch 9: refinement loop on the G-form axi_dma

## 9.0 Housekeeping

- `test_tick_every_n_passes`: test text stale (P6 stores the loop counter without its constant low bit); now `[1:0]`.
- Channel join moved into fw-hdl-fe-sv `fw/hdl/fe/sv/modtop.py`. Re-emitting all 8 axi_dma configs gives RTL
  byte-identical to batch 8's scored dirs, so batch-8 scores stand: 12/12, LI 64/64, cyc_p70 1.683, 6.46 ns, 36539 um2.
  axi_dma glue: `direnv exec . python -I explore/results/phase4/gform_emit.py /tmp/b9/g/q` (all 8, ~8 min) or
  `... /tmp/b9/g/p eng` (one config; others copied from the hand base), then fw-verilog-axi `score.sh`.

### For Track B (fw-hdl-model): stable entry points

- `fw.hdl.fe.sv.modtop.emit_module_top(sources, top, out_dir, defines=, imports=, types_package=, work_dir=, **emit_sv_kw)`
  -> `{"joins": [(net, prod, cons)], "files": [...]}`. Emits `<top>.sv` = join wrapper + `<top>_pins`.
- `fw.hdl.fe.sv.modtop.channel_joins(top_inst)`: engine-to-engine rv_if nets of a slang top instance.
- `fw.hdl.fe.sv.modtop.write_join(top, joins, pins_sv)`: the wrapper text.
- CLI: `python -m fw.hdl.fe.sv.modtop <srcs...> --top T -o DIR -D HAND_UNAL=0 --import T_types_pkg`.
- Handshake classifier (9.2): `zuspec.synth.proc.handshake` — `side_facts(design, endpoint) -> SideFacts` (one
  component's from_core design; endpoints by `fw_fact_endpoint` tag, `endpoints_of(design)`), `channel_graph({chan:
  ((inst, SideFacts)|None, (inst, SideFacts)|None)}) -> {chan: Label(kind, reasons, valid_static, ready_static)}`,
  `classify(prod, cons)` for one channel. Kinds `scheduled` / `valid-only` / `elastic`. See "## 9.2".
  9.3c2: `mark_static(design, {endpoint: Label|bool}, stall=None) -> [proc names]` (sets loop `fw_static=1`, opt-in),
  `loop_put_endpoints(design, loop)`. Pipeline controllers: loop attr `fw_stall` = global|valid|skid:k|none|credit.
- Refinement loop: `zuspec.synth.explore.refine` — `refine(evaluate, boundary_of, cuts0, T, check=, noise=, max_iter=,
  allow_add=)` -> `Result(best, best_period, history)`, `Result.table()`; `parse_worst_path(report_text)`, `moves()`.
  Design-agnostic: the caller supplies evaluate (period/area/OpenSTA report), boundary_of (register -> boundary) and
  check (equivalence). Tests: `packages/zuspec-synth/tests/test_explore_refine.py`.
- STA paths in G-form terms: `zuspec.synth.explore.refine.parse_paths(text, n)` (all/first n paths) and
  `zuspec.synth.explore.gnames`: `load_emit(dirs)` -> (modules, structs); `flop_q_map(netlist)` (cell -> Q net);
  `gname(net, mods, structs, roots)` -> `GName` (inst, module, proc, kind loop-state|slot|rp|wp|state, name, channel,
  slot, bit, struct field); `name_paths(paths, cells, mods, structs, roots)`; `no_flop(cells, mods, roots)`;
  `gform_channels(top_src)` ((inst, port) -> channel); `gform_actions(module_src)` (var/port -> named blocks writing it).
  Text-only (emit dir + yosys netlist + report). Tests: `packages/zuspec-synth/tests/test_explore_gnames.py`.
  Driver for a scored axi_dma run: `explore/results/phase4/gpaths.py <score run dir> [n]`.

## 9.1a Refinement loop v0 on macN, macNcs and mulNc

Loop (`zuspec.synth.explore.refine`): evaluate F2, parse the OpenSTA worst path, map its start/end registers to
cut boundaries, try moves that shorten that stage (pull the end cut back / push the start cut forward: half-way,
then one boundary), tb-check each candidate, keep a move only if the period improves by >3 % (noise band); stop
when no move of the worst stage helps or after 6 evaluations. Retiming off. Every candidate passed its tb
(macN/macNcs 4008 checks, mulNc 20009 vectors). Adapters: `phase4/refine_macN.py`, `phase4/refine_mulNc.py`
(-> `refine_macN.json`, `refine_mulNc.json` with full per-iteration tables; logs `/tmp/b9/ref{1..6}.log`).
Periods: macN* at asap7 500 / sky130hd 4000 ps, mulNc at 300 / 1500 ps (achieved period, ps).

fw-des was not used: its pipelining comes from the run()-lowering pass, which has no explicit cut-list knob;
adding one is a zuspec-synth change, not a step's work. mulNc (W16, explicit CUTA/CUTB) is the second design.

| design / node / config | model cuts -> loop | evals | fixed rule -> loop | evals |
|---|---|---|---|---|
| macNcs asap7 F1S2 | [4,9] 858 (tail) | 1 | [4,8] 984 -> [4,12] **877** | 2 |
| macNcs asap7 F1S3 | [2,6,10] 790 (tail) | 1 | [3,6,9] 847 (tail) | 1 |
| macNcs asap7 F1S4 | [2,5,8,11] 874 (tail) | 1 | [3,5,7,10] 805 (tail) | 1 |
| macNcs asap7 F2S2 | [3,9] 809 (tail) | 1 | [4,8] 822 (tail) | 1 |
| macNcs sky130hd F1S2 | [4,10] 8390 (tail) | 1 | [4,8] 8831 -> [4,12] **7669** | 2 |
| macNcs sky130hd F1S3 | [2,7,11] 7829 (tail) | 1 | [3,6,9] 7287 (tail) | 1 |
| macN asap7 F1S2 (fused acc) | [4,9] 1350 (acc->acc) | 1 | [4,8] 1485 (acc->acc) | 1 |
| mulNc asap7 and_wallace_ks S2 | [3,7] 317 (no better move) | 5 | [3,6] 653 -> [3,7] **317** | 7 |
| mulNc asap7 and_array_bk S2 | [7,14] 572 -> [7,15] **528** | 6 | [7,13] 612 -> [8,19] **514** | 6 |
| mulNc sky130hd and_array_bk S2 | [7,16] 4891 (no better move) | 5 | [7,13] 7592 -> [7,19] **4981** | 5 |
| mulNc sky130hd and_wallace_ks S3 | [1,5,8] 2636 -> [2,4,8] **1984** | 7 | [3,5,7] 2641 -> [2,4,7] **1982** | 7 |

"(tail)": worst path in the uncuttable loop tail (macNcs read-add `as -> lo`, macN `acc -> acc`): the loop stops
after one evaluation, which is the intended outcome — no cut move can help.

Example (mulNc asap7 and_wallace_ks S2, from the fixed rule):

| it | move | cuts | period | worst stage |
|---|---|---|---|---|
| 0 | start | [3,6] | 653 | 6..12 (bnd[6] -> p) |
| 1 | start 6->10 | [3,10] | 500 | 3..10 |
| 2 | end 10->9 | [3,9] | 402 | 3..9 |
| 3 | end 9->8 | [3,8] | 386 | 3..8 |
| 4 | end 8->5 | [3,5] | 619 | dropped |
| 5 | end 8->7 | [3,7] | 317 | 3..7 |
| 6 | start 3->6 | [6,7] | 446 | dropped (max_iter) |

Findings:
- The loop never made a design worse and fixed every bad fixed-rule placement: -11 % / -13 % on macNcs F1S2,
  -51 % / -34 % / -16 % / -25 % on mulNc. Iterations per decision: 1 eval when the worst path is in a tail,
  5-7 evals when it walks the cuts; ~half the evals are dropped probes.
- Model-only placement (3.4a/4.1a) was already at the loop's optimum in 9 of 11 runs; the loop improved it in
  2 (mulNc array_bk asap7 -8 %, mulNc wallace_ks S3 sky130hd -25 %; macNcs: none). So: model first, loop as a
  cheap check that confirms or repairs it.
- Local optima are real: on mulNc asap7 array_bk the loop from the fixed rule ([8,19], 514) beat the loop from the
  model ([7,15], 528) because the one-stage moves cannot move both cuts at once. A two-cut move or restarting from
  the second-best model placement would close this; not done in v0.
- Tail periods vary 790-874 ps (asap7) and 7287-8390 ps (sky130hd) for the same tail logic with different cut
  sets: placement-dependent synthesis noise of ~10 %, larger than the 3 % band. Comparing two placements whose
  worst paths are both in the tail is noise; the loop correctly does not try.
- Worst-path register names map back cleanly (yosys `bnd[l].row[r].q.q`, `abnd[l].q.gq/pq`, `as`, `acc`, `p`):
  the structural RTL keeps its hierarchy names through F2 synthesis.

## 9.1b Worst paths of the G-form axi_dma in G-form terms

Run: batch-8 `g_all` (all 8 engines G-form; its emit = 9.0b re-emit), sky130hd, target 4.0 ns, period_min 6.46 ns
(`/tmp/b8/t1/g_all/sta`). `python3 -I explore/results/phase4/gpaths.py /tmp/b8/t1/g_all 20` (< 5 s, no tool job).
Names: `<engine> <inst>(<module>).<proc>`; `{..}` = the G-form named blocks (actions) that write the endpoint.

| # | slack ns | arrival ns | start | end |
|---|---|---|---|---|
| 1 | -2.456 | 6.324 | rd d(rd_data).run loop state (merged, see below) | wr e(wr_eng) port ent (ch ent_e) slot 0 .len[19] {beat} |
| 2 | -2.213 | 6.096 | same | wr e(wr_eng) port ent (ch ent_e) slot 0 .len[18] {beat} |
| 3 | -2.049 | 5.978 | same | wr e(wr_eng) state addr[15] {start, issue_aw} |
| 4 | -1.950 | 5.832 | same | wr e(wr_eng) state addr[14] {start, issue_aw} |
| 5 | -1.888 | 5.774 | same | wr e(wr_eng) state left[17] {start, issue_aw} |

Paths 6-20: more bits of the same (wr e addr/left {issue_aw}, ent.len {beat}); #17 and #20 are rd a(rd_addr) addr
{issue_ar}. In G-form source terms: (1) `beat`: `ent.load('{len: d.len - left, ..})`, a 20-bit subtract into the ent
channel slot (emit: `run_desc_m0[27:8] - run_t1`; ABC maps it as a ripple maj3 chain, 16 maj3 on path 1);
(2) `issue_aw`: `addr <= addr + burst_of(addr, left); left <= left - b` (compare + add chain).

glib4 (hand SV of the same G-form, period_min 5.60): worst paths `e.left[10] -> e.left[19]` / `e.addr[15]` and
`a.left[8] -> a.left[*]` (issue_aw / issue_ar), 5.34 ns. The emit adds the `beat` ent.len path on top (6.32 ns).
The emit reads every state var through `run__state ? v : 0` (`run_t1 = run__state ? run_left : 0`), which puts the
start flag and one mux level at the head of every path. Guess (unchecked): the ent.len subtract and issue_aw's
`left - b` are synthesized separately, and the extra gating changes ABC's structure choice.

What synthesis renames (yosys `synth -flatten`, then dfflibmap/abc):
- Hierarchy becomes a dotted Q-net prefix (`axi_dma_wr_inst.u_eng.u.e.run_addr [11]`); flops become `_<n>_` cells
  (map through the Q net).
- opt_merge: the 6 `run__state` flops (all reset to 0, set to 1 the next cycle) are merged into ONE (rd d's survives),
  so every path's startpoint reads "rd_data loop state", even write-engine paths. `no_flop()` lists the 5 lost names.
- Port FIFO regs `<proc>_<port>_m<k>/_rp/_wp` and state `<proc>_<var>` keep their emitted names; a slot bit's struct
  field comes from the port's type (`GName.field`).

Move candidates for 9.1c are emit changes, not cut positions: (a) drop the `run__state ?` gating of state reads in
from_core, (b) the `beat` ent.len subtract, (c) issue_aw's burst_of chain. Each checked by the bench gate (score.sh
12/12 + LI).

## 9.1c Refinement loop on the G-form axi_dma (sky130hd, target 4.0 ns)

| it | move | period_min ns | area um2 | worst path (G-form) | gate |
|---|---|---|---|---|---|
| 0 | batch-8 g_all (as 9.1b) | 6.46 | 36539 | wr_eng `beat` ent.len = d.len - left (6.32) | 12/12 |
| 1 | (a) fix 9a `reset_prefix`: drop reset-value assigns after the initial await | **5.58** | 36081 | wr_eng `issue_aw` left -> left (burst_of then left - b), 5.47 | 12/12 |
| - | glib4 (hand SV, reference) | 5.60 | 36544 | `issue_aw` left | 12/12 |

- Cause of it-0's worst path: guarded_to_task puts state decls + reset branch before `forever`; lowered, the first
  cycle is a state of its own and every loop-carried read was `run__state ? r : init`. Move (a) (zuspec-synth
  `LowerOptions.reset_prefix` / `_skip_reset_prefix` in proc/lower.py; from_core fix "9a"; drops a const assign
  only if its value is the reg's reset value and nothing earlier on any path writes the reg; initial state's known
  consts also dropped) removes the mux; yosys then drops `run__state` entirely. Tests: zuspec-synth
  tests/test_proc_reset_prefix.py (seq-equiv proved).
- (b) beat ent.len: moot, the path is gone after (a). (c) issue_aw burst_of: the remaining worst path is the
  source's own arithmetic (same as glib4's worst). A lowering move would be sub-over-select (left - b with b one of
  {to_4k, left, 64} -> select of three differences, `left - left = 0`); not done: the term builder splits b into
  bit slices ({t11,t8}) so the rewrite needs to see through the concat. Next candidate move.
- Commands: `gform_emit.py /tmp/b9/g/r --fix 9a`; AX `score.sh /tmp/b9/t1 ga /tmp/b9/g/r 4.0`; `gpaths.py /tmp/b9/t1/ga 8`.
- Track B entry point: `run_q3_fix_on=["9a"]` on emit_sv / emit_module_top (default off).
- Loop stopped after it 1: G-form now at/below glib4 on period and area; (c) left as the next candidate move.
- Regressions (option off by default): zuspec-fe-sv pass; fw-hdl-fe-sv test_modtop 4/4; zuspec-synth full suite (4 shards)
  no new failures: the failing files (python backend examples `blink`/`rotate`/`fetch` not importable, pyslang
  `Compilation` API, docs/rationale missing, test_engines x1_as_written golden seqcorr counts) fail the same with
  the 9a change stashed (checked for test_engines) or for reasons outside proc/lower.

## 9.2 Handshake classifier (zuspec-synth `proc/handshake.py`)

Per side (one component's from_core design): ops = call regions `x.get/put/pop/load` (or a depth-0 pop's `x_ready`
net), each op's guard read back through the iteration's assignments; wait loops on the endpoint; other waits,
variable-trip loops, extra edges per iteration. Per channel: valid static iff the producer's op fires every cycle
(guard reads only its own room/ready or the flow of channels static in that direction); ready likewise for the
consumer; greatest fixpoint over the graph. scheduled = both, valid-only = ready only, else elastic. Unit tests
`packages/zuspec-synth/tests/test_proc_handshake.py` (7, incl. one G-form side through from_core).

axi_dma G-form (glib, HAND_UNAL=0; `direnv exec . python -I explore/results/phase4/handshake_axi.py /tmp/b9/hs eng wr`,
~1 min/config, JSON in /tmp/b9/hs/handshake.json): **all 15 channels elastic**.

| cfg | channel | kind | valid needed because | ready needed because |
|---|---|---|---|---|
| eng | cmd_a (rd_addr.cmd -> rd_cmd_chan.i) | elastic | producer guard reads state (cmd_done) | consumer i waits on cmd_d ready |
| eng | cmd_d (rd_cmd_chan.o -> rd_data.cmd) | elastic | producer o follows cmd_a valid | consumer guard reads state (bub, in_act, out_left, run) |
| eng | a.ar / d.axis / d.sts (out) | elastic | guard reads engine state | outside the design |
| eng | a.desc / d.r (in) | elastic | outside the design | guard reads engine state |
| wr | ent_e (wr_eng.ent -> wr_sts_chan.i) | elastic | guard reads state (bon, ended, in/out_left) | i waits on ent_s ready |
| wr | ent_s (wr_sts_chan.o -> wr_sts.ent) | elastic | o follows ent_e valid | consumer guard reads the item (ent_m0) |
| wr | e.aw / e.w / s.sts (out) | elastic | guard reads engine state | outside the design |
| wr | e.axis / e.desc / s.b (in) | elastic | outside the design | guard reads engine state / item |

Reading: every engine action is guarded by its own FSM state (burst counters, run flags), so no axi_dma
channel can drop valid or ready; the pass-through chans (rd_cmd_chan, wr_sts_chan) are flow-only on both sides
but sit between state-guarded engines. Handshake moves (9.3/9.4) therefore have no target inside axi_dma
except removing the pass-through stage itself (a depth move, not a controller change).

macN (and macNcs, macNt): hand Verilog with plain ports (`a`, `b` in, `acc` out, no valid/ready), no proc IR:
**no channels; one boundary in, one out; nothing to classify.**

fw-des (`fw_des::run()` lowered as written, fw-des src/rtl rtl-elab-rpc{0,1};
`direnv exec . python -I explore/results/phase4/handshake_des.py /tmp/b9/hsd 0 1`, ~1 min, JSON /tmp/b9/hsd/handshake_des.json):
both channels are boundary channels, so both are **elastic** (the outside end is unknown), but the inner sides
carry their own reasons:

| rpc | channel | kind | design side's own reasons |
|---|---|---|---|
| 0 | req (get, in) | elastic | 1 loop of variable latency; 1 more cycle per item |
| 0 | rsp (put, out) | elastic | 1 loop of variable latency |
| 1 | req (get, in) | elastic | 1 loop of variable latency; 2 more cycles per item |
| 1 | rsp (put, out) | elastic | 1 loop of variable latency; 1 more cycle per item |

Reading: the "variable latency" loop is the 16-round `for (i = 0; i < 16; i++)`, whose trip is constant; the
classifier counts any non-endpoint loop with a pre/post test as variable (`_Walk.walk`, P.Loop branch). That is
conservative-wrong for fw-des: with a constant trip, fw-des is a fixed-latency, fixed-rate block (rpc0: one item
per 2 cycles; rpc1: one per 17), i.e. a static island whose req ready and rsp valid are a counter, the case for
the 9.3 `credit`/`none` controllers. Fix before 9.3: count a constant-trip loop's awaits as extra edges
(trip x edges) instead of var_loops. zuspec-synth suite after 9.2: 55 failed / 96 errors, the pre-existing baseline.

**9.3a correction (fixed in `handshake.py`).** The dump of the lowered IR showed the diagnosis above was wrong in
part. The "variable latency" loop was the *rsp.put wait loop* (`do await; if (qv & rsp_ready) qv = 0 (edge
update); while (qv)`): its exit reads only the local flag `qv`, and the classifier did not look through the body's
(edge-update) assignment to `rsp_ready`. In rpc0 the 16 rounds are a no-wait `trip=16` loop (one cycle); in rpc1
they are a `forever { round; if (i_sh3) break; i++; await }` loop with no pre/post, whose single await was counted
once. Fixes: `_Walk.loop_eps` follows the vars the body assigns that the exit reads (`_body_assigns`); counted
loops (exit depends only on vars with a constant value on entry) are simulated by `_const_trip` and their edges
added as extra edges (`SideFacts.fixed_loops`); a forever loop with a break and an unknown exit is now counted as
variable. axi_dma labels unchanged (JSON identical). After the fix:

| rpc | channel | kind | design side's own reasons |
|---|---|---|---|
| 0 | req (get, in) | elastic | none (waits on rsp ready, which is the outside) |
| 0 | rsp (put, out) | elastic | none (waits on req valid, the outside) |
| 1 | req (get, in) | elastic | 15 more cycles per item, 15 in counted loop(s) |
| 1 | rsp (put, out) | elastic | 15 more cycles per item, 15 in counted loop(s) |

So fw-des has no variable latency: rpc0 takes one item per get+put, rpc1 adds a fixed 15 edges (16 rounds, the
last in the put's cycle). Both stay elastic only because both ends are the design boundary. Unit tests:
`test_counted_loop_is_fixed_latency[break|pre]`, `test_loop_with_unknown_bound_stays_variable`.

**9.2 verdict.** axi_dma: nothing to move (all 15 channels state-guarded on both sides). macN: no channels.
fw-des: the only handshake target in the set (fixed-rate static island), once constant-trip loops are recognised.

## 9.3 Controllers (zuspec-synth `proc/pipeline.py`)

### 9.3b `fw_stall="none"`: no handshake inside the pipeline

`fw_stall="none"` (beside `global`, `valid`, `skid:<k>`) drops the stage enable: every stage moves every cycle; a
get with no item still makes a bubble (valid bits stay). It is legal only where the put never blocks, so the loop
must also carry `fw_static=1` (the caller's word: a scheduled region whose consumer is always ready; an item the put
cannot take is overwritten). Without it, or with `fw_out=skid`, `PipelineError`. `fw_policy=auto` never picks it.
The `fw_static` attr is the hook 9.3c's wrapper (or the 9.2 classifier, label `static`) sets.

Checks (`tests/test_proc_pipeline.py`, 120 pass / 10 skip with `test_proc_sched_random.py`):
- `test_none_stall_has_no_enable`: no `*_pl_en*` var or `If`, fewer vars than `global`; both errors.
- `test_none_stall_cosim_with_ready_consumer`: iverilog stream equal to as-written, random input valid, output
  always ready (`stream(..., o_ready_always=True)`), ii 1/2, latency 0-3, `fw_in` bypass/skid.
- `test_none_stall_rate_and_latency_match_global`: cycles to the 40th output identical to `global` (fixed offset).

Emitted Verilog of the DES-form test design (`ddesign(chain)`, ii 1; `explore/results/phase4/ctl_size.py`, run from
`packages/zuspec-synth/tests`):

| stall | latency | reg decls | lines |
|---|---|---|---|
| global | 1 / 3 | 7 / 11 | 106 / 128 |
| valid | 1 / 3 | 7 / 11 | 108 / 144 |
| none | 1 / 3 | 5 / 9 | 88 / 106 |
| credit | 1 / 3 | 11 / 17 | 145 / 192 |

The ASIC cost of the enable (fanout to every stage register's mux) is for 9.3d.

### 9.3c `fw_stall="credit"`: valid-only stages, credit FIFO at the put

`fw_stall="credit"`: stages as `none` (no enable, every stage moves every cycle), but the put side gets a
collapsing FIFO of `fw_credit_depth` entries (default L+1) behind the put's own entry, and stage 0 takes an item
only while `used < depth` (`<p>_pl_used`: +1 on accept, -1 when an item moves into the put, from the FIFO head
before the stages or straight from the last stage when the put is free). No overflow: FIFO entries <= used <= depth.
The put's flags must be set from constants (same rule and code shape as `fw_out=skid`, whose single entry it
generalises); `fw_out=skid` with credit is refused. No `fw_static` needed: safe with any consumer. Stage 0 out of
credits with an item waiting runs no get code (as ii > 1 off-phase). `rewrite`'s `credit` branch; `run` sets
`out_skid` for it (`buffered`).

Checks (155 pass / 10 skip over pipeline + sched_random + handshake tests):
- `(None, None, "credit")`, `("skid", None, "credit")` added to `_POLICIES`: iverilog cosim equal to as-written with
  random input valid and random output ready (ii 1/2, latency 0-3) and the full-rate test (one item per ii after fill).
- `test_credit_stall_has_no_enable_and_a_fifo` (structure, depth attr, both errors);
  `test_credit_shallow_fifo_cosim` (depth 1/2 < L+1: slower, still equal).

Cost: the FIFO holds every observed put datum per entry (L+1 copies), so in this tiny design credit is the largest
(table above). Its win is the enable fanout, not registers; 9.3d measures whether that pays at the ASIC level.
Static-island wrapper (classifier `static` -> `fw_static=1` -> `none`) is 9.3c2.

### 9.3c2 Static-island wrapper: classifier label -> `fw_static=1`

`proc/handshake.py` `mark_static(d, labels, stall=None)`: for each `fw_ii` loop at the end of a process body, its
put endpoints (`loop_put_endpoints`: endpoints tagged `put` among the vars the put's wait reads/writes) must all have
`labels[ep].ready_static` (a `Label` from `channel_graph`, via the parent's binding, or a bool); then the loop gets
`fw_static=1`, and with `stall="none"` also `fw_stall="none"` unless the caller set one. No tagged put, or an
endpoint missing from `labels` (outside the design), leaves the loop alone. Opt-in: no flow calls it (Track B
entry point beside `channel_graph`). Scope: this is the "consumer always ready" half of the 4.5 wrapper; the
clock-enable freeze of a scheduled region inside an elastic one is not built (`credit` covers the elastic case).
Checks (158 pass / 10 skip): `test_mark_static_from_the_classifier` (DES-shaped loop, always-taking consumer ->
marked, pipelines with no enable; consumer guarded by state -> unmarked, `none` refused),
`test_mark_static_leaves_untagged_and_unbound_puts`.

### 9.3d ASIC sweep of controllers on fw-des (F2)

Design: fw-des `DES_RPC 0` (16 rounds unrolled), run()'s forever loop pipelined at ii 1 by
`RunLowerOptions.loop_attrs` `0:fw_ii=1,fw_stall=<s>[,fw_static=1];0.0:fw_unroll`, stages cut by the
sky130hd-tt-f2 model at 4 ns -> **8 stages** (L=7; 56+64 bits per stage). The same RTL goes to both nodes (asap7 not
re-cut: the controllers are compared on one datapath). `none` gets `fw_static=1` by the caller's word: fw-des's put
is a design boundary, so `mark_static` cannot prove the consumer always ready.
Glue (needed): the front end wraps get/put in timed `P.Region`s, which `pipeline_loops` refuses ("the body must
start with a get's wait..."); `ctl_des.py` unwraps timed regions before the pipeliner (a hook). **A real fix belongs in
zuspec-synth** (unwrap in `pipeline_loops` or `from_core`) before fw-des pipelining is used outside this sweep.
Cosim: all four equal the unpipelined fw-des emit on 200 random items, random valid gaps and random ready
(`none`: ready always 1) — `ctl_des_tb.sh` PASS x4.

| node @target | ctl | min period ps | achieved ps | area um2 | vs global | cells | FFs |
|---|---|---|---|---|---|---|---|
| sky130hd @4000 | global | 5470 | 5884 | 113971 | — | 16617 | 1043 |
| | valid | 5460 | 5974 | 113700 | -0.2% | 16537 | 1043 |
| | none | 5310 | 5747 | 111531 | -2.1% | 15463 | 984 |
| | credit | 5330 | 5695 | 137208 | +20.4% | 18935 | 1563 |
| asap7 @1000 | global | 765 | 918 | 1976 | — | 17063 | 1043 |
| | valid | 745 | 899 | 1983 | +0.4% | 17187 | 1043 |
| | none | 760 | 899 | 1920 | -2.8% | 16543 | 984 |
| | credit | 838 | 985 | 2398 | +21.4% | 20003 | 1563 |

Reading: handshake overhead on a deep, wide pipeline is small. `none` (the baseline) saves 2-3% area and 59 FFs
vs `global`; period differences between global/valid/none (<= 4%) are inside F2 noise (the path is in the DES
rounds, not the controller). `credit` costs ~+20% area: its put-side FIFO of L+1 = 8 extra 64-bit entries (+520
FFs) — on this design credit only pays where an elastic consumer must not stall the stages, and a shallower
`fw_credit_depth` is the knob to try. Caveat: F2 has ideal clocks and no placement, so the global enable's fanout
to ~1000 FFs is not charged; an F3 run of global vs valid is the check of that (not run: 8-run stop rule).
The 4 ns model cut lands at 5.5-6 ns on sky130hd F2: the model underestimates DES rounds by ~1.4x.
Files: `explore/results/phase4/ctl_des.py` (emit; `/tmp/b9/ctl 4`), `ctl_des_mk.sh` (sv2v -> rung designs
`cdes_<s>`), `ctl_des_tb.sh` + `ctl_des_tb.v` (cosim), `ctl_des_f2.sh` (8 F2 runs, ~3 min) -> `ctl_des/<s>_<pdk>.json`,
table `ctl_des.out`. Not done from the 4.5 row: K = 1..4 sweep, macN (no proc-IR loop), skid.

## 9.4 Loop + handshake moves on axi_dma: do not apply

Row 4.6 lets the loop try a controller change only "when the critical path maps to a ready/enable/credit net".
On axi_dma it does not, on either side of the question:

- **Critical paths.** Worst 40 of the 9.1c best run (`fix 9a`, sky130hd @4.0 ns, period_min 5.58;
  `gpaths.py /tmp/b9/t1/ga 40`, out /tmp/b9/gp94.txt): #1-20 (slack -1.58 .. -0.76 ns) are all wr_eng
  `issue_aw` state `left[19] -> left/addr` (burst_of compare + add/subtract), the source's own arithmetic, same as
  glib4's worst path. The first handshake net is #21, `read_enable -> s_axis_read_desc_ready`, slack **+2.29 ns**
  (arrival 0.91); the port-FIFO valid/ready outputs (#23-31) arrive in 0.48-0.61 ns. No ready/valid/enable net is
  anywhere near the period; a controller change cannot move period_min.
- **Labels.** 9.2: all 15 channels elastic, every engine op guarded by its own FSM state on both sides. `none`,
  `credit` and `mark_static` (9.3b-c2) need a pipelined loop with a fixed-rate side; axi_dma's engines are
  sequential FSMs (no `fw_ii` loop to pipeline), so there is no controller to replace. `credit` costs ~+20% area
  where it does apply (9.3d), and only pays when an elastic consumer must not stall a deep pipeline.
- **Depth moves** (the one handshake-adjacent move left: drop the pass-through rd_cmd_chan/wr_sts_chan stages, or
  shrink `RunLowerOptions.port_depth`) change area and latency, not the critical path; they are area moves for a
  loop whose objective is area at met timing. Not run: at 5.58 ns timing is not met at 4.0, so the loop's next move
  stays (c) sub-over-select on issue_aw (9.1c), a datapath move.

Verdict 9.4: handshake moves do not apply to axi_dma (critical path is arithmetic; no static side; no pipelined
loop). The one design where they apply in this set is fw-des (9.3d: `none` -2..-3% area, `credit` +20%).
No tool runs beyond the gpaths replay (< 5 s, no synthesis).

## 9.5 Verdict (batch 9)

**Loop vs model-only and fixed rule** (9.1a, 11 configs x 2 starts, F2): F2 runs used = 30 from the model
placement, 34 from the fixed rule (1 per config when the worst path is in an uncuttable tail, 5-7 when the loop walks
cuts). The loop never made a design worse; it repaired every bad fixed-rule placement (-11..-51 % period) and
improved the model placement in 2 of 11 (-8 %, -25 %). Model placement first, loop as a cheap confirm/repair step.
Two-cut moves are missing (local optimum on mulNc array_bk asap7).

**axi_dma (G-form, sky130hd, target 4.0 ns; AX bench gate 12/12 for every row):**

| design | period_min ns | area um2 | vs G-form loop | how |
|---|---|---|---|---|
| G-form as written (batch 8) | 6.46 | 36539 | +16 % / +1 % | lowered as written |
| **G-form after loop (9.1c, fix 9a)** | **5.58** | **36081** | — | 1 automatic move, equivalence-checked (2 score runs) |
| glib4 (hand SV of the same G-form) | 5.60 | 36544 | +0 % / +1 % | hand |
| fmax_sk (upstream, hand-tuned) | 3.75 (11.0: 5.34 was its T70) | 23978 | -33 % / -34 % | hand |
| A2gr (LLM rewrite) | 4.00 | 19123 | -28 % / -47 % | rewrite of the architecture |

The loop closes the gap to the hand SV of the same G-form (glib4) and gets within 4 % of fmax_sk's period, but not
its area, and not A2gr. The remaining period gap is the source's own arithmetic (issue_aw `left`/`addr` burst
chain, 9.4); the area gap (~12k um2 vs fmax_sk) is not yet attributed (guess: port FIFOs and the two pass-through
channel stages; unchecked).

**Handshake overhead on ASIC** (9.3d, fw-des 8-stage, F2): `none` -2..-3 % area vs global stall, `valid` = global,
`credit` +20 % (put-side FIFO); period unchanged within noise. F3 (enable fanout) not run. On axi_dma handshake moves
do not apply (9.4).

**What is next** (named in exploration.md §10): (1) area attribution of the G-form axi_dma by G-form name (extend
`gnames` from paths to per-proc/port cell area) against fmax_sk, to decide between depth moves (`port_depth`,
dropping pass-through stages) and datapath moves; (2) sub-over-select on issue_aw (move (c)) as the next period move;
(3) loop v1: two-cut moves, lowering options as moves; (4) zuspec-synth: unwrap the front end's timed get/put regions
in `pipeline_loops` so fw-des pipelines without the `ctl_des.py` hook.

# Batch 10

## 10.0 Area attribution (G-form 9.1c `fix 9a` vs glib4 vs fmax_sk, sky130hd, yosys netlist `sta/axi_dma.v`)

Tool: zuspec-synth `explore/gnames.py` `liberty_areas`, `area_by_register` (new, stable entry points; unit test
`tests/test_explore_garea.py`); scripts `explore/results/phase4/garea.py <run dir> [g]` (per instance / kind /
register, G-form names via `gname`) and `garea_tot.py` (totals check). Full tables: /tmp/b10/{ga,gl,fsk}.md.
**Rule**: a flop's area goes to its register (Q net, bit select dropped); a combinational cell is split equally
among the endpoint registers / primary outputs in its forward cone (`assign` aliases followed). Totals match yosys
chip area within 0.3 % (35479 vs 35553, 35707 vs 35879, 23973 vs 24087).

| instance (role) | G-form 9a | glib4 | fmax_sk | G - fmax_sk |
|---|---|---|---|---|
| wr.e (write engine) | 11894 | 5942 (+ent_e 3585, axis 1745, desc 1363, aw 932 ...) | 11962 | -68 |
| rd.a (read address) | 6914 | 2265 (+cmd_a 3192, desc 1915, ar 963) | 6631 | +283 |
| rd.d (read data) | 6990 | 3462 (+cmd_d 2945, r 1140, axis 785 ...) | 3752 | +3238 |
| wr.s (write status) | 3399 | 83 (+ent_s 2946, sts 1525 ...) | 1524 | +1875 |
| rd.c + wr.c (pass-through cmd/sts stages) | 6252 | — | — | +6252 |
| total (seq / comb) | 35479 (18898 / 16581) | 35707 (28758 / 6949) | 23973 (16886 / 7087) | +11506 |

G-form by kind: FIFO slots 23273 (66 %: 13673 seq + 9600 comb), state vars 10863, FIFO pointers 1292, loop state 20.
Every port is a depth-1 FIFO (`m0`) on **both** ends of a channel: cmd (46 b, 921 um2 seq + ~590 comb per copy) is
held 4 times on rd (a.cmd, c.i, c.o, d.cmd), ent 4 times on wr (e.ent, c.i, c.o, s.ent).

**The ~11.5k um2 gap vs fmax_sk, by cause:**
1. Pass-through stages rd_cmd_chan / wr_sts_chan (two 46-b slots each): **6252 (54 %)**.
2. Registered data slots at the read-data / status ends that fmax_sk keeps once or not at all: d.cmd 1511 vs
   fmax_sk k_* ~720; d.r m0 1117, d.axis m0 728, s.sts m0 1550, s.ent m0 1518 vs fmax_sk s_* ~1350: **~5100
   (rd.d +3238, wr.s +1875; 44 %)**.
3. Address/write engines (rd.a, wr.e): within 1 % of fmax_sk (**+215, 2 %**). State widths and datapath are not
   the problem.
Cross-cutting: fmax_sk maps 513 enable flops (edfxtp, 30 um2/bit, load mux absorbed); the G-form maps **none**
(dfxtp 20 um2 + ~12.8 um2/bit of nand2/a21oi load mux; G-form comb is 2.3x fmax_sk's). The emit gives every slot a
sync reset (`if (rst) run_cmd_m0 <= 0`) and writes it as per-bit ternaries; guess (unchecked): the reset on data
slots stops yosys from inferring enables. glib4 has the same total for another reason: 3-deep cmd/ent FIFOs (4 x
~2900 seq), little logic.

**Decides 10.1** (in order of share): (a) drop the pass-through stages (join option: connect a.cmd -> d.cmd
directly), ~-6.2k; (b) `port_depth`/single-ended buffering: one slot per channel, not one at each end (receiver
reads the sender's slot), ~-3k; (c) no reset on data slots (only valid/pointers) so enables map, measure; then
re-score. Datapath sharing / state narrowing: not worth a move (2 %).

## 10.1 Area moves (sky130hd @4.0, AX score.sh into /tmp/b9/t1; emits /tmp/b10/g/<tag>)

| tag | moves (gform_emit.py flags on top of `--fix 9a`) | gate | cyc_p70 | period | area | held-out (12 + LI 64) |
|---|---|---|---|---|---|---|
| ga (9.1c) | — | 12/12 | 1.679 | 5.58 | 36081 | — |
| g10a | (a) `--bypass c` | 12/12 | 1.684 | 6.54 | 29731 | pass |
| g10ac | (a)+(c) `--fix 10c` | 12/12 | 1.682 | 6.69 | 29414 | pass |
| g10abc | (a)+(c)+(b, wr only) `--depth wr_sts.ent=0` | 12/12 | 1.685 | 6.64 | 27817 | pass |

- (a) fw-hdl-fe-sv `modtop.bypass_joins` / `write_join(.., bypass=)` / `emit_module_top(bypass=)` (new, default none):
  the pass-through instance is cut out of its two joins, inputs tied off, synthesis drops it (garea: rd.c/wr.c gone,
  -6350). Period moved 5.58 -> 6.54 on the unchanged wr_eng issue_aw `left` path (gpaths: slack -1.58 -> -2.54);
  logic there is the same, so placement/synthesis variance; 10.2 targets that path.
- (c) zuspec-synth fix `10c` = `LowerOptions.noreset_slots` (`_slot_noreset` in proc/lower.py; B10_FIXES in from_core):
  FIFO data slots get Reg.noreset, emitted in a reset-free always_ff. Guess checked: yosys on rd_data alone, r_m0 reset
  removed -> 34 edfxtp (0 before), -164 um2. Whole design: 504 edfxtp, but only -317 um2 (slots seq +5145, comb -5517:
  edfxtp ~= dfxtp + load mux on sky130hd). Kept as an option, small.
- (b) fw-hdl-fe-sv `emit_sv(run_port_depth=)` -> RunLowerOptions.port_depth (new). Depth 0 on a get port reads the
  producer's slot. `wr_sts.ent=0` works (-1597). `rd_data.cmd=0` is refused by from_core: "FW-E-NB-PORT: 'cmd.pop()'
  (depth 0) under a condition on a value computed in the cycle (run_bub, run_in_act, ...)". External-pin ports
  (d.r, d.axis, s.sts) not tried.
- rd_data.cmd=0 not done: the ready would be a function of five run-lowering locals (run_bub, run_in_act, run_last,
  run_out_left, run_run), which exist only as blocking values inside the process. Allowing it means exporting their
  cones as nets for the pin logic (`_pop0_ready` in from_core.py) — a lowering change, not an option. Worth ~1.5k
  (d.cmd m0 1381+11). Left for later.
- g10abc garea: wr.s has no ent slots now (wr.s total 2024); producer-side wr.e ent m0 (2009) stays. Kinds: FIFO slots
  15410, state 10880, ptrs 996. Tests: zuspec-synth test_proc_reset_prefix.py (+ test_noreset_slots_only_with_option),
  test_explore_garea.py, fw-hdl-fe-sv tests/e2e/test_modtop.py all pass.
- Left of the gap: g10abc 27817 vs fmax_sk 24.0k (+3.8k) and glib4 35.7k (-7.9k). Remaining extras: double-ended
  slots on rd_data.cmd (~1.4k) and engine state; period 6.6 on issue_aw (10.2).

## 10.2 Sub-over-select on issue_aw / issue_ar (kept)

zuspec-synth fix `10s` = `LowerOptions.sub_select` (new module `proc/subsel.py`, `sub_over_select` called at the end
of `lower()`; B10_FIXES in from_core; run_lower passes `"10s" in q3_fix`). A `sub(a, b)` whose b is an `ite` tree
(also a `concat` of `ite` trees over slices, the builder's split) with at most 3 conditions, at most 4 arms, and `a`
among the arms becomes the same tree over `a - arm` (`a - a = 0`). Conditions are not cofactored (no extra compares);
arms are picked structurally and slice-split arms merge back through `concat`. Fires on both rd_addr and wr_eng
(`left <= left - burst_of(addr, left)`). Unit test `tests/test_proc_subsel.py` (term cases + rd_addr-shaped design,
`seqequiv.prove` equal).

Emit `gform_emit.py /tmp/b10/g/s --fix 9a --fix 10c --fix 10s --bypass c --depth wr_sts.ent=0`; run /tmp/b9/t1/g10s.

| tag | change | gate | cyc_p70 | period ns | area um2 | held-out |
|---|---|---|---|---|---|---|
| g10abc | baseline | 12/12 | 1.685 | 6.64 | 27817 | pass |
| g10s | + `--fix 10s` | 12/12 | 1.685 | 4.74 | 28582 | pass 12/12, 64/64 |

- Kept: -1.90 ns (-29%) for +765 um2 (+2.8%; garea: rd.a +340, wr.e +355, all in "state" comb: the extra subtractors).
- New worst path (gpaths 6): wr_eng issue_aw `addr[0] -> addr[15]` slack -0.74 (4.62 ns), then rd_addr
  `left[6] -> addr[15]` (-0.65): `addr <= addr + b` with the same selected b. Not covered by 10s (addr is not an
  arm of b); an add-over-select variant (select of `addr + arm`, 3 adders) is the next candidate for the loop (10.3).
- Tests: zuspec-synth test_proc_subsel.py, test_proc_reset_prefix.py, test_explore_garea.py (9 pass);
  fw-hdl-fe-sv tests/e2e/test_modtop.py (5 pass).

## 10.3 Loop v1

### 10.3a Tail-aware noise rule and restart from dropped placements (mulNc)
- zuspec-synth `explore/refine.py`: `refine(..., cut_noise=, lookahead=)` (defaults off = loop v0; stable entry point)
  and `is_tail(cuts, stage, T)`. (c) noise rule: the `noise` band (tail noise ~10 %) applies only when the worst
  paths of both the best and the candidate are in an uncuttable tail (unmapped, or no cut move); otherwise
  `cut_noise`. (a) when no move of the best is kept, restart from up to `lookahead` dropped placements (best period
  first) and try their moves (= two-cut moves); kept only if it beats the best.
- Why v0 missed it: from the model start v0 *evaluated* [8,15] = 514 ps but dropped it (514 vs 528 is 2.7 %, inside
  the 3 % band) although neither worst path was in a tail.
- Run: `timeout 580 direnv exec . python3 explore/results/phase4/refine_mulNc.py --v1 asap7 and_array_bk_2`
  (cut_noise 0.005, lookahead 2, max_iter 8; json key `mulNc/asap7/and_array_bk_2/v1`; log /tmp/b10/r103_bk.log).

| start | it | move | cuts | period ps | worst stage | kept |
|---|---|---|---|---|---|---|
| model | 0 | start | [7,14] | 572 | 14..24 (-> p) | yes |
| model | 1 | start 14->20 | [7,20] | 571 | 7..20 | no |
| model | 2 | start 14->15 | [7,15] | 528 | 7..15 | yes |
| model | 3 | end 15->11 | [7,11] | 727 | 11..24 | no |
| model | 4 | start 7->12 | [12,15] | 693 | -1..12 | no |
| model | 5 | start 7->8 | [8,15] | **514** | -1..8 | **yes** (v0: no) |
| model | 6 | end 8->3 | [3,15] | 728 | 3..15 | no |
| model | 7-8 | via [7,20] (restart): end 20->13 / 20->19 | [7,13] / [7,19] | 612 / 560 | | no |
| fixed | 0-5 | as v0 | [7,13] -> [7,19] -> [8,19] | 612 -> 560 -> **514** | | |
| fixed | 6-8 | via [7,18] (restart) | [7,12] / [7,17] / [13,18] | 681 / 545 / 733 | | no |

- Result: model start reaches 514 ps (target <= 514) in 5 evaluations, = the fixed-start optimum; restarts found
  nothing better (both runs settle at 514, area 191/192 um2). All evaluations but [3,15], [7,12], [7,17], [13,18]
  were DB hits.
- Tests: `pytest packages/zuspec-synth/tests/test_explore_refine.py` (13 pass; 3 new v1 tests on a table fake shaped
  like this run).
- Open (10.3b): lowering options as moves on the G-form axi_dma.

### 10.3b Lowering options as loop moves (G-form axi_dma, sky130hd @4.0)

- zuspec-synth `explore/refine.py` (stable entry points, defaults unchanged): `OptionMove(name, fires, why)`,
  `option_moves(opts, feats, table)`, `keep_option(b, c, noise, area_noise, area_band)`,
  `refine_options(evaluate, opts0, table, ...)` -> `OptResult.table()`. A configuration is a set of option tokens;
  first-improvement greedy in table order; triggers re-read from the best after each kept move.
- **Keep rule** (decided here): period move if period < best x (1 - 3 %) and area <= best x (1 + 5 %); area move if
  area < best x (1 - 0.5 %) and (period <= best x (1 + 3 %) **or** the worst path's G-form start/end registers are
  unchanged, bits dropped). The last clause is the 10.1 lesson: bypass c moved 5.58 -> 6.54 ns on the unchanged
  issue_aw `left` path (placement variance), and without it the loop would drop the biggest area move. Failing
  check (gate 12/12, held-out if run, or emit refused) = drop.
- Driver `explore/results/phase4/refine_axi.py [opts..]` (evaluate = AX score row + `gpaths.py` + `garea.py g`,
  ~1 min replay); fresh evals print `NEED <tag> <flags>` -> `nohup bash refine_axi_eval.sh <tag> <flags>` (emit +
  score.sh + heldout.sh, ~10 min) then rerun. Move table (try order) and triggers:

| move | trigger (on the best's gpaths / garea) |
|---|---|
| fix:9a | worst path starts/ends at a `loop state` register (reset-prefix `run__state`) |
| bypass:c | pass-through instances rd.c + wr.c > 5 % of area |
| fix:10c | FIFO-slot comb > 0.5 x FIFO-slot seq (load muxes, no enable flops) |
| depth:wr_sts.ent=0 / depth:rd_data.cmd=0 | port slot `ent` / `cmd` present at both channel ends |
| fix:10s | worst path start and end are the same `state` variable (`x <= x - sel(..)`) |

Run from plain `gform_emit.py <P>` (it 0 = batch-8 g_all: today's plain emit is the same SV, `diff -r` only
files.f paths). All evaluations were existing runs (ga, g10a, g10ac, g10abc, g10s in /tmp/b9/t1); the
`rd_data.cmd=0` refusal was rechecked (`gform_emit.py .. --depth 'rd_data.cmd=0;wr_sts.ent=0' eng` -> FW-E-NB-PORT).

| it | move | period ns | area um2 | worst path (G-form, bits dropped) | kept |
|---|---|---|---|---|---|
| 0 | start (no options) | 6.46 | 36539 | rd_data loop state -> wr_eng ent slot .len {beat} | start |
| 1 | +fix:9a | 5.58 | 36081 | wr_eng left -> left {issue_aw} | yes (period) |
| 2 | +bypass:c | 6.54 | 29731 | wr_eng left -> left {issue_aw} | yes (area, same worst path) |
| 3 | +fix:10c | 6.69 | 29414 | rd_addr left -> left {issue_ar} | yes (area) |
| 4 | +depth:wr_sts.ent=0 | 6.64 | 27817 | rd_addr left -> left {issue_ar} | yes (area) |
| 5 | +depth:rd_data.cmd=0 | - | - | emit refused FW-E-NB-PORT | no (check) |
| 6 | +fix:10s | **4.74** | **28582** | wr_eng addr -> addr {issue_aw} | yes (period) |
| 7 | +depth:rd_data.cmd=0 | - | - | emit refused | no (check) |

- Ends at g10s's numbers with the five options of 10.1/10.2, chosen by the triggers. Stops: no trigger left but
  the refused depth (an add-over-select move for `addr <= addr + b` is not in the table yet).
- Caveats: the try order is the hand order of 10.1/10.2 (cleanup, then area by share, then the rewrite that adds
  area); trying 10s before the area moves would need 3 fresh evals ({9a,10s}, +c, +10c) and is not run. Triggers
  are written for this design's names (rd.c/wr.c, ent/cmd channel ends); a generic version would read channel
  ends from `gnames.gform_channels`. ga has no held-out run (gate 12/12 only).
- Tests: `pytest packages/zuspec-synth/tests/test_explore_refine.py` (16 pass; 3 new: keep rule, trigger order,
  table-fake run).

## 10.4 Timed-region unwrap in the pipeliner (fw-des without the ctl_des.py hook)

- zuspec-synth `proc/pipeline.py`: new `_unwrap_timed(proc)`, called by `pipeline_loops` on every proc before it
  looks for `fw_ii` loops. In a timed proc it replaces timed `P.Region`s (at the top of the body and inside loops,
  not inside ifs or untimed regions) by their bodies, and keeps the result only if a `fw_ii` loop is then at the top
  of the body; otherwise the proc is returned unchanged. Untimed procs and untimed regions are never touched.
  Stable entry point for Track B: `pipeline_loops(d, model, period, report)` unchanged in signature.
- First version skipped the unwrap when the `fw_ii` loop was already at the top; fw-des has exactly that shape
  (loop at the top, get/put wait loops wrapped inside it), so it still failed "the body must start with a get's
  wait". Fixed; the test covers both shapes.
- `explore/results/phase4/ctl_des.py`: hook removed. Re-emit all four controllers @4 ns (/tmp/b10/ctl):
  **SV byte-identical** to the 9.3d emit (/tmp/b9/ctl) for fw_des.sv, fw_des_lowered.sv, types pkg, x4.
  `ctl_des_mk.sh /tmp/b10/ctl p4` + `ctl_des_tb.sh`: global/valid/none/credit **PASS** 200/200, errs 0.
  F2 not rerun (same RTL as 9.3d).
- Tests: `test_proc_pipeline.py` +4 (timed regions unwrapped, outer and inner-only; untimed kept; cosim of the
  wrapped design vs as-written). `pytest packages/zuspec-synth/tests -k "pipeline or explore"
  --ignore=.../test_synth_command.py`: 585 pass, 2 fail = baseline `test_rationale_docs` (missing pipeline-ir.md,
  pass-pipeline.md; pre-existing). Other fw_ii users (test_proc_ir_attrs, test_run_goal, test_proc_from_core): 53 pass.

## 10.5 Verdict (batch 10)

**axi_dma (G-form, sky130hd, target 4.0 ns; AX bench gate 12/12 for every row, held-out 12 + LI 64 for g10s):**

| design | period_min ns | area um2 | vs G-form g10s | how |
|---|---|---|---|---|
| G-form as written (batch 8) | 6.46 | 36539 | +36 % / +28 % | lowered as written |
| G-form after loop v0 (9.1c, fix 9a) | 5.58 | 36081 | +18 % / +26 % | 1 option |
| **G-form after loop v1 (g10s)** | **4.74** | **28582** | — | 5 lowering options, chosen by the loop (10.3b) |
| glib4 (hand SV of the same G-form) | 5.60 | 36544 | +18 % / +28 % | hand |
| fmax_sk (upstream, hand-tuned) | 3.75 | 23978 | -21 % / -16 % | hand (11.0 correction: 5.34 was its T70, not period) |
| A2gr (LLM rewrite) | 4.00 | 19123 | -16 % / -33 % | rewrite of the architecture |

- **vs glib4**: better on both, -15 % period, -22 % area. **vs fmax_sk** (corrected in 11.0): g10s is +26 % slower (4.74 vs 3.75) and +19 % area (+4.6k um2).
  **vs A2gr**: +19 % period, +49 % area. (Batch 10 said "the G-form is now the fastest of the three non-rewritten designs": wrong, fmax_sk's 5.34 was its T70; see 11.0.)
- **All of it was lowering/buffering, none architecture.** Same G-form source throughout; plain -> g10s is
  -27 % period, -22 % area from five opt-in options: reset-prefix (9a), sub-over-select (10s) for period; pass-through
  bypass (c, -6.4k), unreset FIFO data slots (10c, -0.3k), single-ended wr_sts.ent slot (depth 0, -1.6k) for area.
  10.0 attribution decided the area moves (pass-through stages 54 % of the gap, double-ended port slots 44 %, engines
  2 %); 10.3b showed the loop picks the same five options from worst path + garea triggers without hand choice.
- **Left vs fmax_sk (+4.6k um2)**: double-ended rd_data.cmd slot (~1.4k; depth 0 refused, FW-E-NB-PORT: the ready
  would depend on five in-cycle run-lowering locals, needs their cones exported as nets in from_core `_pop0_ready`),
  10s's extra subtractors (+0.8k), remaining slot/engine state (~2.4k, not split further). External-pin port slots
  (d.r, d.axis, s.sts) not tried at depth 0.
- **Left on period**: worst path is now wr_eng issue_aw `addr -> addr` (`addr <= addr + b`, same selected b), then
  rd_addr `left -> addr`. Next period move: add-over-select (select of `addr + arm`), not in the loop's table yet.
- **What the A2gr gap needs** (not measured here): A2gr rewrites the architecture; closing it needs the planned
  front-end/architecture work (G4/G5 three-address split, buffered P-form get/put, phase 5), not more lowering options.
- **Caveats**: single score run per config; period moves ~1 ns on unchanged logic (bypass c: 5.58 -> 6.54 on the same
  issue_aw path), so period differences under ~15 % between single runs are within placement variance. 10s-first
  order not run (3 fresh evals). Loop triggers name this design's channels (rd.c/wr.c, ent/cmd); generic version
  should read channel ends from `gnames.gform_channels`. ga has no held-out run.
- **Other batch-10 results**: loop v1 noise rule + restart reaches mulNc asap7 array_bk 514 ps from the model start
  (v0: 528); fw-des pipelines without the ctl_des.py hook (zuspec-synth `_unwrap_timed`, SV byte-identical, cosim x4).

**Next action**: (1) add-over-select move (period); (2) depth 0 on rd_data.cmd by exporting the ready's cones in
from_core (area ~1.4k); (3) generic loop triggers from `gform_channels`, then run loop v1 on a second control block;
(4) A2gr gap: architecture work (G4/G5 three-address split, buffered P-form get/put).

# Batch 11

## 11.0 Noise floor of the score, and the loop under a 1 % keep rule

Detail: `explore/results/phase4/seeds_axi.md` (+ `.json`, `seeds_axi.sh`, `seeds_sum.py`).

- **The AX score flow is deterministic.** sta.sh = yosys synth + abc -D + OpenROAD repair_design/repair_timing,
  no placement, no seed; a 4.0 repeat is identical for g10s, fmax_sk, glib4, g10abc. Only perturbation: the
  target. Over 3.8-4.2 ns the period moves <= 0.2 % and the area <= 0.6 % (fmax_sk: one 4.04 outlier at 4.2).
- **Correction to batches 9-10: fmax_sk @4.0 is 3.75 ns / 23978 um2.** The 5.34 quoted since batch 9 is its
  T70 (fw-verilog-axi logs/t1/README.md), not period_min. g10s (4.74 / 28582) is **+26 % slower and +19 %
  larger** than fmax_sk (fmax_sk's best, at a 3.0 target, is 2.99 ns). 9.5 and 10.5 tables are fixed. Holds:
  g10s vs glib4 -15 % period / -22 % area; bypass c's period change (5.58 -> 6.54) is a logic change, not noise
  (g10abc is flat at 6.63-6.64 over all targets).
- **Keep rule**: `refine_axi.py` calls `refine_options(noise=0.01)` (was 0.03; area_noise 0.005 kept). The
  zuspec-synth default is unchanged (rung flow has placement, ~10 % tail noise).
- **Replay with 1 %** (`explore/results/phase4/loop11.{json,md}`; two fresh evals, both 12/12 gate + held-out
  12/12 + LI 64/64; gr095e82's earlier held-out FAIL was the full disk, rerun passes):

| it | move | period ns | area um2 | kept |
|---|---|---|---|---|
| 0 | start | 6.46 | 36539 | start |
| 1 | +fix:9a | 5.58 | 36081 | yes (period) |
| 2 | +bypass:c | 6.54 | 29731 | yes (area, same worst path) |
| 3 | +fix:10c | 6.69 | 29414 | **no** (period +2.3 %, path changed; 3 % kept it as area) |
| 4 | +depth:wr_sts.ent=0 | 5.79 | 28218 | yes (period) |
| 5 | +fix:10c | 6.64 | 27817 | no (period worse) |
| 6 | +depth:rd_data.cmd=0 | - | - | no (emit refused FW-E-NB-PORT) |
| 7 | +fix:10s | 5.30 | 28967 | yes (period) |
| 8 | +fix:10c | **4.74** | **28582** | yes (period) |
| 9 | +depth:rd_data.cmd=0 | - | - | no (refused) |

- **Same end point as 10.3b (= g10s 4.74 / 28582), same five options**, 9 iterations instead of 7. Did 3 % hide
  regressions? Yes, one: 10.3b it 3 kept 10c as an area move with a +2.3 % period loss on a different worst
  path; under 1 % it is refused there and only kept once 10s has moved the worst path (it 8, where it is a
  -10.6 % period move). It made no difference to the end point. Interesting by-product: wr_sts.ent=0 without
  10c is a period move (6.54 -> 5.79), and {9a,c,ent=0,10s} without 10c is 5.30 / 28967.


## 11.1 Add-over-select (fix 11a, kept)

- zuspec-synth `proc/subsel.py` `add_select(a, b)`: `a + sel(x, y, ..)` (either order; `a` not a selection or
  constant; selection <= 3 conds / 4 whole arms, as 10s) -> `sel(a + x, a + y, ..)`. `a` need not be an arm.
  `LowerOptions.add_select` (default off), from_core `B11_FIXES = {"11a"}`, run_lower `"11a" in q3_fix`; shares
  the 10s walk (`sub_over_select(nl, report, sub=, add=)`, report line "add over select: N adds ...").
- Tests: `pytest packages/zuspec-synth/tests/test_proc_subsel.py` (5 pass; 2 new: term shape both orders, and
  seqequiv `prove` equal on the rd_addr model with 11a alone and with 10s+11a). zuspec-synth suite = baseline
  (55 failed / 96 errors, same pre-existing files).
- axi_dma on top of g10s (`gform_emit.py .. --fix 9a --fix 10c --fix 10s --fix 11a --bypass c --depth
  wr_sts.ent=0`, tag g11a, `refine_axi_eval.sh`): gate 12/12, held-out 12/12 + LI 64/64.

| design | period ns | area um2 | worst path (G-form) |
|---|---|---|---|
| g10s | 4.74 | 28582 | wr_eng addr -> addr {issue_aw} |
| **g11a** | **4.51** (-4.9 %) | **28660** (+0.3 %) | wr_eng left[1] -> addr[15] {issue_aw} (compare -> mux; no adder after it) |

- Over the 1 % rule, so kept. Next paths: wr_eng desc slot .len -> ent_e slot .len {beat} (4.20 ns arrival),
  left -> addr[14]. vs fmax_sk (3.75 / 23978): +20 % period, +20 % area. Not yet in refine_axi.py's table (11.2).

## 11.2 Generic loop triggers (refine_axi.py `make_table`)

- The move table is now built from the plain run's emit, not from axi_dma names. The only design binding left is
  `EMITS = {"p.eng-emit": "rd", "p.wr-emit": "wr"}` (emit dir -> garea instance prefix).
  - `topo(d)`: parses the emit with gnames `parse_modules` + `gform_channels`, resolves each leaf data port's net
    up the hierarchy, and groups ends on one net into a channel. A leaf with two data ports of one type, one in
    and one out, is a pass-through: it joins the channels on its two sides and is listed in `thru`.
  - Depth moves: one `depth:<consumer module>.<port>=0` per channel with two ends (one producer, one consumer),
    fired when both ends hold a FIFO slot in garea. Bypass moves: one `bypass:<inst>` per pass-through instance
    name, fired when those instances hold > 5 % of the area. On axi_dma this gives exactly the old table
    (bypass:c, depth:wr_sts.ent=0, depth:rd_data.cmd=0).
  - New `fix:11a` move: one of the 3 worst paths runs `state y -> state x` in one process with y != x (bits
    stripped). It fires on g10s (path 3 rd_addr left -> addr) and on g11a; it does not fire on plain.
  - `--speed-first` puts fix:10s/fix:11a just after fix:9a, before the area moves (default: after them).
  - Track B entry points unchanged (`refine_options`, `keep_option`, `OptionMove` in zuspec-synth).
    Unit tests: test_explore_refine.py + test_proc_subsel.py 21 pass.
- Default order, replay from plain (1 % rule; all runs cached, g11a added to KNOWN): ends at **g11a 4.51 / 28660**
  in 11 iterations (it 10 `+fix:11a` kept on period). Its 11a fired at it 7 already (left -> addr), but 10c is
  earlier in the try order. Iterations 6, 9, 11 are depth:rd_data.cmd=0, still refused by the emit
  (FW-E-NB-PORT; that is item 11.4).

| it | move | period | area | kept |
|---|---|---|---|---|
| 0 | start (plain) | 6.46 | 36539 | start |
| 1 | +fix:9a | 5.58 | 36081 | yes (period) |
| 2 | +bypass:c | 6.54 | 29731 | yes (area, same worst path) |
| 3 | +fix:10c | 6.69 | 29414 | no (period worse) |
| 4 | +depth:wr_sts.ent=0 | 5.79 | 28218 | yes (period) |
| 5 | +fix:10c | 6.64 | 27817 | no (period worse) |
| 6 | +depth:rd_data.cmd=0 | - | - | no (refused) |
| 7 | +fix:10s | 5.30 | 28967 | yes (period) |
| 8 | +fix:10c | 4.74 | 28582 | yes (period) |
| 9 | +depth:rd_data.cmd=0 | - | - | no (refused) |
| 10 | +fix:11a | **4.51** | **28660** | yes (period) |
| 11 | +depth:rd_data.cmd=0 | - | - | no (refused) |

- Speed-first order (`refine_axi.py --speed-first`): 4 fresh evals (gr7b4ddf, gr5452ca, grb1e8e5, gr5a6e5d; each
  gate 12/12 + held-out 12/12 + LI 64/64, ~3 min each). Ends at the **same g11a 4.51 / 28660, in 8 iterations**.

| it | move | period | area | kept |
|---|---|---|---|---|
| 0 | start (plain) | 6.46 | 36539 | start |
| 1 | +fix:9a | 5.58 | 36081 | yes (period) |
| 2 | +fix:10s | 4.69 | 36928 | yes (period) |
| 3 | +bypass:c | 5.04 | 30601 | no (period worse) |
| 4 | +fix:10c | 4.94 | 35710 | yes (area, same worst path) |
| 5 | +bypass:c | 4.74 | 30091 | yes (period) |
| 6 | +depth:wr_sts.ent=0 | 4.74 | 28582 | yes (area) |
| 7 | +fix:11a | **4.51** | **28660** | yes (period) |
| 8 | +depth:rd_data.cmd=0 | - | - | no (refused) |

- Findings. (1) The end point does not depend on the order here; speed-first is 3 iterations shorter. (2) 9a+10s
  alone (no area moves) is already 4.69 ns, so the speed fixes carry the period and the area moves mainly carry
  the area (36928 -> 28660, -22 %). (3) keep_option's "area, same worst path" clause still keeps period losses
  far above the 1 % noise: +5.3 % at speed-first it 4 (10c) and +17 % at default it 2 (bypass:c). Both later pay
  off, so the end point is fine, but under the 11.0 noise numbers this clause is not "noise". Not changed here
  (Track B uses keep_option); left for the 11.5 verdict.
- Files: refine_axi.py (`topo`, `make_table`, `--speed-first`), tables loop11_2.md / loop11_2_sf.md, logs
  replay11_2{,_sf}.log (all in explore/results/phase4/).

## 11.3 Second design: the loop on the P-form axi_dma (batch-8 `mod/spec`)

Run: `refine_axi.py --design pform` (same bench, refs, gate, held-out, sky130hd @4.0). The design binding is one
`DESIGNS` entry (base emit flags `--src spec`, plain run `pfplain`, tag prefix `pf`, source dir for gpaths);
`gform_emit.py --src spec` falls back to `mod/spec` (no `src/` subdir); gpaths.py takes the source dir as arg 3.
Driver: /tmp/b11/pf_drive.sh (= sf_drive.sh with `--design pform`). Table: loop11_3_pf.md.

| it | move | check | period ns | area um2 | worst path | kept |
|---|---|---|---|---|---|---|
| 0 | plain P-form | pass (12/12, held-out 12/12 + LI 64/64) | 6.95 | 39508 | m_axi_arready -> rd_addr state addr | start |
| 1 | +bypass:c | emit refused (modtop: no joined nets in the P-form top) | - | - | - | no |
| 2 | +depth:rd_addr.ar=1 (new pin trigger) | pass | 6.28 | 39562 | rd_addr state burst -> state a | yes (-9.6 %) |
| 3 | +bypass:c | emit refused | - | - | - | no |
| 4 | +fix:11a | pass, RTL identical | 6.28 | 39562 | same | no gain |

Compare: P-form loop best 6.28 / 39562; plain G-form 6.46 / 36539; g11a 4.51 / 28660; fmax_sk 3.75 / 23978.
(Batch-8 pf_all scored 7.15 / 39776 with the older mk.py emit; today's plain emit differs only in the top wrapper.)

Findings:
1. Triggers that fired on the P-form: bypass:c (rd.c + wr.c = 8.6 % area, pass-through by topo), fix:11a (worst
   path state y -> state x in rd_addr), and the new pin trigger. Never fired: fix:9a (loop state is 447 um2, not on
   the worst path), fix:10s, fix:10c and the depth=0 moves (garea finds **no FIFO slots**: P-form buffers are
   hand-written state, e.g. `wr.s state ent__outs_qd`, not lowering-made slots).
2. G-form-only options: bypass (needs modtop engine-engine joins; the P-form top wires engines itself -> emit
   refuses), fix:10c / depth=0 (need lowering-made FIFO slots), fix:11a in practice (its add_select pattern does not
   match the P-form's `burst` min chain; emit unchanged). 9a/10s did not fire, so untested here.
3. New move the P-form asked for, added generically to `make_table`: **pin-port buffer** `depth:<module>.<port>=1`
   when one of the 3 worst paths starts/ends at a top pin of a one-ended (pin) channel; pin -> port by name (longest
   port q with pin ending q+valid/ready; guess-level, AXI-style names). P-form pin ports are depth 0 as written;
   the knob reaches them (rd_addr gets `run_ar_qd`). +54 um2 for -0.67 ns. On the G-form it does not fire (replay
   still ends 4.51 / 28660).
4. Next move the P-form would need (not built): rd_addr `burst = min(MAXB-off, left, to_4k)` then
   `a.len = (burst+off-1)>>BS` in one cycle (burst -> a): a precompute/retime of the burst min chain, i.e. the
   P-form analogue of 10s/11a. The P-form/G-form gap (6.28 vs 4.51) is mostly this and the hand-written buffers,
   which the loop's options cannot touch.
5. Loop fix: a failed emit (refine_axi_eval.sh "EMIT FAILED") is now a refusal with the error line; before, the
   driver re-asked the same NEED forever.

### 11.3b Third design: the loop on fw-des (no fw-hdl-model example ready)

fw-hdl-model `docs/design/examples-plan.md` Status (2026-12-16): E0 (= this axi_dma) done, E1 wb-dma planned (needs
Wishbone roles in its refine checker), E2-E6 not started. So the third design is fw-des: ctl_des.py's config (DES_RPC 0,
ii 1, stall global, 16 rounds unrolled, stages cut for 4 ns under sky130hd-tt-f2), rung F2 sky130hd @4000 ps, bench
ctl_des_tb.v vs the unpipelined emit (200 requests).

Scripts (phase4/): `refine_des_emit.py <out> [--fix X] [--depth m.p=N]` (emit_sv with run_q3_fix_on/run_port_depth);
`refine_des_eval.sh <tag> [flags]` (emit -> sv2v -> rung design `cdes_loop` -> bench -> F2; /tmp/b11/des/<tag>/,
~3 min); `refine_des.py [--speed-first]` imports refine_axi's `topo`/`make_table` unchanged and binds only
`EMITS = {"emit": "des"}`, `evaluate` (qor.json min_period/area, bench PASS) and `feats` (F2 1_report.log worst
Startpoint/Endpoint -> `des.u_des state <reg>`, `loop state` for run__state, pins plain). refine_axi.py: TABLE is now
built under `__main__` (importable); pin match allows `q_valid` as well as `qvalid`. Both axi_dma replays unchanged
(G-form 4.51 / 28660; P-form best 6.28 / 39562).

| it | move | check | period | area | worst path | kept |
|---|---|---|---|---|---|---|
| 0 | start (plain) | pass (200/200) | 5.47 | 113971 | pin u_des_req_valid -> state run_pl1_run_pl_w_run_lr | start |
| 1 | +depth:fw_des.req=1 | emit refused: PipelineError "fw_ii loop: the get's wait must be 'while (no item)'" | - | - | - | no |

Plain equals 9.3d `global` exactly (5470 ps / 113971 um2), so the flow is reproducible. Findings:
1. Table from topo: 6 moves (fix 9a/10c/10s/11a, pin buffers fw_des.req/rsp); no bypass or depth=0 moves (one
   instance, no internal channels). Only the pin buffer fired: its trigger is generic, but only after widening the
   pin-name match (`req_valid`; AXI pins have no `_`).
2. The pin buffer is refused by the pipeliner: a depth-1 get port changes the get's wait form, which
   `pipeline_loops` (fw_ii) does not accept. Options and pipelining do not compose here yet.
3. The worst path is 0.8 ns input delay + ~5 ns from req_valid through the global stall enable into ~1000 stage
   flops. The levers that move it are loop attributes, not channel options: stall controller (9.3d: `none` 5.31 /
   111531, `credit` 5.33 / 137208) or a registered input stage. Next moves fw-des asks for: (a) a stall-controller
   move (`stall:credit|none` when a worst path runs pin -> stage register through the stall enable), (b) port depth
   accepted by the pipeliner (buffer before the fw_ii loop). Stage cuts (`run_timing_period_ns`) would not help: the
   worst path is not stage-internal.

## 11.4 rd_data.cmd FIFO slot at depth 0 (kept: g11d)

- **Why it was refused.** With `depth:rd_data.cmd=0` the cmd port has no buffer and its `ready` is a net: the
  pop's path condition at the start of the cycle. After run lowering the pop sits under `if (run_beat_f) ...
  if (run_last)`, locals computed in the cycle (`run_last = run_out_left == 0`, `run_beat_f = f(run_run,
  run_bub, run_in_act, ...)`). `_pop0_ready` only folded the blocking assigns at the very top of the loop body,
  so it refused with FW-E-NB-PORT naming run_bub, run_in_act, run_last, run_out_left, run_run.
- **Change (zuspec-synth `proc/from_core.py`, uncommitted).** `_nb_move` leaves a marker assign
  (`__fw_pop0__<port>.<k>`) where each depth-0 pop is; `_pop0_ready` walks the loop body to each marker
  (`_pop0_walk`: blocking assigns as terms, ifs merged as `ite`, a marker after an await is refused), so
  `run_last`/`run_beat_f` become their cones. What remains may read a local only as the loop carries it
  (read before any write in the iteration = the register) and only if the code before the loop gives it a
  constant equal to its reset value (`_pop0_init`); anything else is still FW-E-NB-PORT. `_pop0_strip` removes
  the markers before the design is built. Only depth-0 ports see a change (it only lifts an error, so it is
  opt-in through the existing `--depth`/`RunLowerOptions.port_depth`). Test:
  `pytest packages/zuspec-synth/tests/test_guarded_from_core.py` (new `test_depth0_ready_through_in_cycle_locals`;
  with test_proc_handshake/test_proc_from_core 65 pass). fw-hdl-fe-sv full suite not rerun (no test there
  uses depth 0).
- **Result** (sky130hd @4.0, all 12/12 gate + LI 64/64 + held-out 12/12):

| tag | flags (on g11a) | period ns | area um2 | note |
|---|---|---|---|---|
| g11a | - | 4.51 | 28660 | start |
| **g11d** | `--depth 'wr_sts.ent=0;rd_data.cmd=0'` | **4.50** | **27329** | -1331 um2 (rd.d flops 4975 -> 3573, the 68-bit cmd slot); period flat (deterministic flow, 11.0) |
| g11e | + `rd_data.r=0` | 5.03 | 26309 | -1020 more, +12 % period: the r pins now reach the ready cone |

  `rd_data.axis=0` / `rd_data.sts=0` (put ports) stay refused, FW-E-EMIT-DEPTH "only a get std pin port has no
  buffer": a put at depth 0 would need valid/data as in-cycle cones too (not tried). g11e is not kept (period).
- **Loop rerun** (`refine_axi.py`: `REFUSED` emptied, g11d in `KNOWN`; four fresh evals gr857bd2, gr0aa9a5,
  gr02e8e4, grdf5917, all pass): default order now takes cmd=0 at it 6 (5.93 / 26584, area, same worst path) and
  ends at it 10 = g11d **4.50 / 27329**; `--speed-first` ends at it 8 (+depth:rd_data.cmd=0, area) = g11d too.
  Logs /tmp/b11/d4/replay_{def,sf}.log; driver /tmp/b11/d4/drive.sh. The loop has no trigger for
  `rd_data.r=0` (r is a pin port the topo sees as unbuffered; its `=1` speed move is listed instead).

## 11.5 Verdict (batch 11)

**axi_dma (sky130hd, target 4.0 ns; every row 12/12 gate, G-form rows also LI 64/64 + held-out 12/12):**

| design | period_min ns | area um2 | vs g11d | how |
|---|---|---|---|---|
| G-form as written (plain) | 6.46 | 36539 | +44 % / +34 % | lowered as written |
| G-form g10s (batch 10 end) | 4.74 | 28582 | +5.3 % / +4.6 % | 5 options, loop v1 |
| G-form g11a | 4.51 | 28660 | +0.2 % / +4.9 % | + add-over-select (11a) |
| **G-form g11d** | **4.50** | **27329** | — | + rd_data.cmd depth 0 (11.4); both loop orders reach it |
| P-form, loop best (11.3) | 6.28 | 39562 | +40 % / +45 % | plain P-form + rd_addr.ar pin buffer |
| glib4 (hand SV of the G-form) | 5.60 | 36544 | +24 % / +34 % | hand |
| fmax_sk (upstream, hand-tuned) | 3.75 | 23978 | -17 % / -12 % | hand |
| A2gr (LLM rewrite) | 4.00 | 19123 | -11 % / -30 % | architecture rewrite |

- **Noise (11.0)**: the AX score flow is deterministic (synth + abc + repair, no placement, no seed); a target sweep
  3.8-4.2 ns moves period <= 0.2 % and area <= 0.6 %. So every difference in the table above 1 % is logic, not
  noise; the loop's keep rule is now 1 % period / 0.5 % area. Batch 9-10's fmax_sk 5.34 was its T70 (corrected).
- **G-form**: g10s -> g11d is -5.1 % period (11a) and -4.4 % area (cmd slot at depth 0); plain -> g11d -30 % /
  -25 %, all lowering/buffering, same source. vs fmax_sk the gap is now **+20 % period, +14 % area** (+3.4k um2);
  vs A2gr +12.5 % / +43 %. vs glib4 -20 % / -25 %.
- **Does the loop generalize?** Partly. Its triggers name no design (11.2: move table from the emit's channels,
  pass-throughs, FIFO slots and pins; one `EMITS` binding per design), and it reproduces the G-form end point in
  both orders. On a second design (P-form axi_dma) it runs from the plain emit and finds one move (pin buffer,
  -9.6 %) but most options are G-form-only (bypass needs modtop joins; 10c/depth 0 need lowering-made slots; 11a
  does not match the P-form's burst min chain): 6.28 vs G-form 4.50. On fw-des (11.3b) the only fired move is
  refused by the pipeliner, and the moves fw-des needs are loop attributes (stall controller), not channel
  options. So: the mechanism is generic, the move set is G-form/channel-specific.
- **What lowering can't take** (input to the A2gr architecture batch): the P-form gap is hand-written buffers and
  the burst min chain (`burst = min(..)` then `a.len` in one cycle); the G-form's remaining ~3.4k um2 vs fmax_sk is
  slot/engine state and the 10s/11a duplicated adders; A2gr's -30 % area is an architecture change (G4/G5
  three-address split, buffered P-form get/put, phase 5). `estimation-and-refinement.md` not changed (no design
  change in batch 11: options, triggers and one from_core lift).
- **Open points**: (1) keep_option's "area, same worst path" clause keeps period losses far above noise (+17 %,
  +5.3 % in 11.2) — fine for the end point, but it is a policy, not a noise rule; Track B shares it, so not changed.
  (2) P-form burst min-chain precompute/retime (11.3 finding 4). (3) fw-des: a stall-controller move and port depth
  accepted by `pipeline_loops` (11.3b findings 2-3). (4) put ports at depth 0 (rd_data.axis/sts, FW-E-EMIT-DEPTH).
  (5) no topo trigger for `rd_data.r=0` (g11e 5.03 / 26309, a period-for-area trade).

**Next action**: plan the A2gr architecture batch (G4/G5 three-address split, buffered P-form get/put, phase 5),
using the P-form burst chain and the G-form duplicated adders as its first cases; loop side: stall-controller move
and pipeliner-accepted port depth for fw-des, then a fw-hdl-model example (E1 wb-dma) once it is ready.

# Batch 12

Time per item (T70 = period_min x cyc_p70) is the objective from here on; area is second.

## 12.0 Time per item as the loop objective

Code: zuspec-synth `refine.py` gains `keep_option_t70` (T70 move: T70 gain > noise and area <= +5 %; area move:
area gain > 0.5 % and T70 within +noise) and `refine_options(..., keep=)`; `keep_option`'s default is unchanged
(Track B shares it). `OptResult.table()` adds a T70 column when evaluate returns `t70`. Tests
`test_keep_option_t70_rules`, `test_refine_options_t70_keep` (test_explore_refine.py, 18 pass).
refine_axi.py: `evaluate` returns `t70 = period_min x cyc_p70` from the gate line (the flow's own `T70` field is
`nan`); the loop uses `keep_option_t70` at noise 1 %; `--period` restores the batch 9-11 rule (table file `_period`).

| design | period_min ns | cyc_p70 | cyc_p100 | T70 ns | area um2 | source |
|---|---|---|---|---|---|---|
| G-form plain (g_all) | 6.46 | 1.683 | 1.876 | 10.87 | 36539 | /tmp/b8/t1 flow.txt |
| g10s | 4.74 | 1.685 | 1.877 | 7.99 | 28582 | /tmp/b9/t1 flow.txt |
| g11a | 4.51 | 1.685 | 1.877 | 7.60 | 28660 | " |
| **g11d** | **4.50** | **1.679** | 1.877 | **7.56** | **27329** | " |
| P-form plain (pfplain) | 6.95 | 1.786 | 1.991 | 12.41 | 39508 | " |
| P-form best (pf1f492d) | 6.28 | 1.791 | 1.991 | 11.25 | 39562 | " |
| glib4 | 5.60 | 1.674 | 1.876 | 9.37 | 36544 | AX logs/t1 flow (check_g) |
| fmax_sk | 3.75 | 1.424 (derived) | - | 5.34 | 23978 | AX logs/t1/README.md finish line (T70 5.34 at 4 ns) |
| A2gr | 4.00 | 1.199 | - | 4.80 | 19123 | AX README A2gr_4_1 c02 |
| A2gx | 1.65 | 1.146 | - | 1.89 | 67471 | AX README A2gx_2.5_1 c16 |

fmax_sk's cyc_p70 is 5.34 / 3.75 (not rescored; logs/c0 rows.txt has 1.334, a different bench column, so not used).

Batch 11 verdict on T70: g11d is +42 % vs fmax_sk (area +14 %), +57 % vs A2gr (area +43 %), and 19 % better than
glib4. Against A2gr the gap splits into clocks x1.40 (1.679 / 1.199) and period x1.125. Every G-form lowering
point since batch 8 has cyc_p70 1.68 +- 0.005: no batch 9-11 move touched clocks.

Replay under the new rule (default order from plain, /tmp/b12/replay_def.log): +fix:9a kept (T70), then
+bypass:c (6.54 / 29731) is now refused ("T70 worse"); batch 10 kept it as "area, same worst path". The loop
therefore needs new evaluations (first NEED: `--fix 10c --fix 9a`); the full rerun is 12.2's.

## 12.1 Full-rate channels: one shared 2-entry buffer per channel

fw-hdl-model's realization (rv_if.sv RV_SHARED=1 RV_BUF=2): one 2-entry buffer per channel, room = count < 2 and
has = count > 0, both registered. In the per-module lowering this is already expressible with port depths:
**depth 2 on the producer's put port + depth 0 on the consumer's get port** (room = the put FIFO not full,
registered; has/item = its valid/data pins; ready = the consumer's pop). No zuspec-synth change was needed.

New (fw-hdl-fe-sv modtop.py, stable additions): `join_ports(top_inst)` (`<inst>_<port>` -> `<module>.<port>`),
`shared_depths(joins, ports, shared)` (port_depth entries), `emit_module_top(..., shared=[..])` (consumer ends
`<module>.<port>` or `all`, after any bypass; an explicit `run_port_depth` entry for the same port wins).
gform_emit.py `--shared all|<cons>.<port>,..`. Test: tests/e2e/test_modtop.py::test_shared_depths.
`--shared all` on g11d flags emits RTL identical to the explicit depths of g12s.

| run | flags beyond g11d | gate | cyc_p70 | cyc_p100 | period_min | T70 ns | area um2 | held-out |
|---|---|---|---|---|---|---|---|---|
| g11d | - | 12/12 | 1.679 | 1.877 | 4.50 | 7.56 | 27329 | 12/12, 64/64 |
| g12s | `--shared all` (rd_addr.cmd=2, wr_eng.ent=2) | 12/12 | 1.679 | 1.876 | 4.83 | 8.11 | 31525 | 12/12, 64/64 |
| **g12x** | `rd_data.r=0;rd_data.axis=2;wr_eng.axis=0;wr_eng.w=2` | 12/12 | **1.156** | 1.003 | 4.44 | **5.13** | 31065 | 12/12, 64/64 |

- The internal channels (cmd, ent) carry one item per descriptor, not per beat: sharing them changes no clock
  (g12s), and costs period and area. The clock gap of batches 8-11 was in the **external data ports** (r -> axis,
  axis -> w), each buffered at depth 1 on the module side: one beat per 2 clocks.
- g12x (shared-buffer form on the four data ports): clocks x0.69, T70 7.56 -> 5.13 ns, **better than fmax_sk
  (5.34)**, 7 % behind A2gr (4.80); area +14 % vs g11d (31065 vs fmax_sk 23978, A2gr 19123).
- Run dirs: explore/results/phase4/runs12/{g12s,g12x} (+ logs); also /tmp/b9/t1/g12{s,x}.

## 12.2 The loop chooses full-rate streams (rate moves) under T70

Code (refine_axi.py only; no zuspec-synth change): `rate_moves(d, ch)` builds, per module with a pin get and a pin
put, the widest of each as its item stream (widths from the emit's structs; guess-level binding) ->
`rate:<mod>.<get>><put>` = get depth 0 + put depth 2. axi_dma pairs (widest first): wr_eng axis>w, rd_data r>axis,
rd_addr desc>ar, wr_sts b>sts. Trigger: `cyc_p70 > CYC_BOUND` (1.2; evaluate now puts `cyc` and `opts` in feats).
Moves: `rate:all` (all pairs), each pair alone, each side alone, `shared:<cons>.<port>` on joined channels; area
moves `norate:<mod>` (only while rate:all is on) drop one pair. Keep rule `keep_t70_ap`: keep_option_t70 with the
area band widened to the T70 gain (area may grow by as much as T70 shrinks); `--band5` = 12.0's fixed 5 %.
flags(): `rate:`/`shared:` -> gform_emit `--depth`/`--shared`. KNOWN maps rate:all+norate:rd_addr+norate:wr_sts to g12x.

Why a joint move: one stream alone does not move clocks while the other still limits the rate (first try,
fixed 5 % band, from g11d):

| from g11d + | period | cyc_p70 | T70 | area | run |
|---|---|---|---|---|---|
| (g11d) | 4.50 | 1.679 | 7.56 | 27329 | g11d |
| wr_eng axis>w | 4.65 | 1.555 | 7.23 | 28734 (+5.1 %: refused by 5 % band) | grd6df43 |
| rd_data r>axis | 4.82 | 1.678 | 8.09 | 29955 | grd2d595 |
| rd_addr desc>ar | 4.41 | 1.680 | 7.41 | **27063** | gr42ec6d |
| g12x puts only (axis=2, w=2) | 4.59 | 1.453 | 6.67 | 33946 | g12p |
| g12x gets only (r=0, axis=0) | 5.15 | 1.696 | 8.73 | 25057 | g12g |

Puts alone give part of the clock gain (1.45) at the highest area; gets alone save area but cost period; only the
pair form gives 1.156. rd_addr desc>ar alone is a small win on both (T70 -2 %, area -1 %): its put depth 2 / get
depth 0 is cheaper than the default 1+1 there.

Loop from g11d (default order; `--speed-first` takes the same path from this start, all cached):
`refine_axi.py bypass:c depth:rd_data.cmd=0 depth:wr_sts.ent=0 fix:10c fix:10s fix:11a fix:9a` (driver runs12/d22.sh)

| it | move | period | cyc_p70 | T70 | area | kept |
|---|---|---|---|---|---|---|
| 0 | start g11d | 4.50 | 1.679 | 7.56 | 27329 | start |
| 1 | +rate:all | 4.40 | 1.156 | 5.09 | 32263 | yes (T70) |
| 2 | +norate:wr_sts | 4.40 | 1.157 | **5.09** | **30556** | yes (area) |
| 3 | +norate:rd_addr (= g12x) | 4.44 | 1.156 | 5.13 | 31065 | no (no gain) |
| 4 | +norate:rd_data | 4.74 | 1.554 | 7.37 | 28056 | no (T70 worse) |
| 5 | +norate:wr_eng | 5.13 | 1.680 | 8.62 | 29258 | no (T70 worse) |

End point **gr6c7c31** = g11d + full rate on wr_eng, rd_data, rd_addr (`--depth 'rd_data.cmd=0;wr_sts.ent=0;
wr_eng.axis=0;wr_eng.w=2;rd_data.r=0;rd_data.axis=2;rd_addr.desc=0;rd_addr.ar=2'`): 4.40 x 1.157 = **5.09 ns /
30556 um2**, gate 12/12, held-out pass. vs fmax_sk 5.34 / 23978: T70 -5 %, area +27 %; vs A2gr 4.80 / 19123: T70
+6 %, area +60 %. The `shared:` moves never fired after rate:all (cyc 1.157 < 1.2; 12.1 g12s: no gain on cmd/ent).
Worst path now wr_eng desc slot .len -> ent slot .len (12.3 input).

Not done: a from-plain rerun under T70 (12.0: bypass:c is refused under T70 from fix:9a, so the path differs
and needs ~10+ new evals). Run dirs: explore/results/phase4/runs12/ (all tags above + logs, replay_12_2.log,
refine_axi_12_2.md).

## 12.3 Critical paths: gr6c7c31 vs fmax_sk and A2gr

Inputs: `gpaths.py /tmp/b9/t1/gr6c7c31 10`, `garea.py ... g`, and `runs12/p3/hp.py <sta dir> 10` (new: worst path per
(start reg, end reg) of a hand run via its ff_map.txt, with cell count and max fanout) on AX
`logs/c0/out/sky130hd/fmax_sk_4` and `logs/t1/A2gr_4_1/c02/sta`. Outputs in `runs12/p3/` (g.txt, hand.txt, gp_gr6.txt,
ga_gr6.txt). All at the 4.0 ns target; STA is synthesis + repair without placement (no wire load from placement,
ideal clock): optimistic for every design, and most for the high-fanout enables (fmax_sk's fo 99 net, G-form fo 61).

| design | worst path (start -> end) | arrival ns | cells | what the logic is |
|---|---|---|---|---|
| G gr6c7c31 #1 | wr_eng desc slot .len -> ent slot .len {beat} | 4.145 | 23 | `ent.len = d.len - left`: one 20-bit ripple subtract (16 o21a carry cells at 0.187 ns each = 3.0 ns) |
| G #2-7,9 | wr_eng addr -> left {issue_aw} | 4.167 | 21 | `b = burst_of(addr, left)` (4K/max-burst cap from addr low bits, `left < b` compare, 6 maj3) then `left - b` in the same cycle |
| G #3 | rd_addr addr -> addr {issue_ar} | 3.901 | 24 | same burst_of chain then `addr + b` |
| G | wr_eng left -> addr {issue_aw} | 3.848 | 25 | same |
| G | wr_eng in_left -> in_left / w slot / s_axis tready | 3.853 / 3.560 / 3.145 | 12 / 8 / 9 | `need_in = in_left != 0` gating the beat (fanout 28-61) |
| fmax_sk | rd a.s2 -> a.addr_lo / a.left | 3.373 | 8 | burst split over FSM states (s2): only an enable (fo 99 inverter) and a narrow update in the cycle |
| A2gr #1 | rd state -> out_left | 3.852 | 19 | beat count from the head cmd (cmd used in place at FIFO head) |
| A2gr #2 | wr left -> len_q | 3.595 | 16 | burst size in its own cycle: `b_q` from addr low bits + `left < cap` |

How A2gr avoids the two G-form paths (its wr_eng_top.sv header and code): (a) the burst size is computed in its own
cycle into `b_q`/`len_q`, AW is presented from `(addr, len_q)`; (b) `addr + b_q`, `left - b_q`, `done_b + b_q` are
small-addend adders (add on the low MB+1 bits, +-1 on the high part); (c) `done_b` (bytes in bursts so far) is a
counter, so the status length is a register, not `d.len - left`; (d) `left_nz`, `in_nz_q`, `out_last` are
registered flags instead of `!= 0` compares. fmax_sk does (a) with more FSM states.

Area (garea): FIFO slots 16.2k of 30.6k um2 (53 %; A2gr 21 % of 19.4k): rd.d axis m0+m1 3.4k (the rate:all put
depth 2), wr.e w m0+m1 2.7k, rd.a ar m0+m1 2.0k, wr.e ent 2.2k, wr.s sts 1.7k, rd.a cmd 1.6k, wr.e desc 1.3k, wr.e aw
0.9k. A2gr has no AR/AW slot (driven from addr/len_q) and one status slot.

Ranked moves (estimates from the cell delays above; not run):

| # | move | kind | period | area | cycles |
|---|---|---|---|---|---|
| 1 | Status length as a counter: `done_b += b` at issue_aw instead of `d.len - left` at beat (kills G #1) | source fix (`--fix 12a` in gform_emit run_q3 fixes; A2gr (c)) | alone none (#2 4.17 stays); with 2: -0.3 ns | +20 flops ~ +0.5k | same |
| 2 | Burst size in its own cycle (register b/len between computing and issuing AW/AR) | lowering move "retime a long action-local expression into a state register one cycle earlier" if generic; else source fix (A2gr (a), fmax_sk) | 4.40 -> ~3.9 (next: in_left 3.85, rd addr+b ~3.3) | +~30 flops ~ +0.8k per engine | +1 cycle per burst (bursts are 16+ beats at the bench sizes: cyc_p70 + <1 %?) |
| 3 | Small-addend / prefix adders for the 20-bit `addr + b`, `left - b` (b < 2^(MB+1)) | lowering option (adder style by operand width; KS was used for mulN in 9.1a, not wired into G-form emit) | -0.3 to -0.6 ns on #2/#3 by itself | ~0 (narrow) to +1k (KS) | same |
| 4 | Registered nonzero flags for down-counters (`in_left != 0`, `left != 0`, `out_left == 0`) | lowering trigger (counter compared with 0 on a worst path) | ~-0.3 ns on the in_left paths once 1-3 are in | +3 flops | same |
| 5 | AR/AW straight from state (no ar/aw slot) | architecture (AXI: valid must not depend on ready; depth 0 on a put pin makes it do so) | ~0 | -2.9k | same |
| 6 | rd_data axis put depth 2 -> 1 (rate:all chose 2) | loop already tests it (norate) | ~0 | -1.6k | cyc up (12.2: no gain alone) |

Estimate for 1+2: period ~3.9 x cyc ~1.16-1.17 = T70 ~4.5-4.6 ns (A2gr 4.80, fmax_sk 5.34) at ~32k um2.
Recommendation for 12.4: 1 and 2 together as one source fix pair (they share `b` as a register), then 4 if a
path is still `in_left`; 3 only if the burst_of compare remains worst after 2.

## 12.4 Moves 1+2 of 12.3: burst size a cycle early, status length as a counter (source fix)

**Kind: source fix, not a lowering move.** The `--fix` mechanism only applies from_core rewrites, so the two moves are
a source-variant dir `explore/results/phase4/glib12/` = AX `mod/glib/src` with two files edited (AX stays read-only):

- `wr_eng.sv`: new action `size` (`run && !bv && left != 0`) computes `b = burst_of(addr, left)` and the AW len into
  registers `bq`/`lq` and sets `bv`; it may overlap the previous burst's W beats (needs no `!bon`). `issue_aw`
  now fires on `bv` and loads `(addr, lq)`, updates `addr += bq`, `left -= bq`, `done_b += bq`, clears `bv`.
  The entry length is `done_b` (bytes in bursts so far, 0 at `start`) instead of `d.len - left`.
- `rd_addr.sv`: same `size` action and `bq`/`lq`/`bv`; `issue_ar` fires on `bv` (an AR at most every 2nd cycle;
  bursts are 16 beats, so no rate cost).

`gform_emit.py --src <dir with a />` now takes a source dir; refine_axi.py has the move `src:glib12` (speed move,
trigger: a top-3 worst path in `issue_aw`/`issue_ar` or ending at the ent slot `.len`; gform only) and `KNOWN`
entries for gr6c7c31 and g124a. Driver `runs12/d24.sh` (loop from gr6c7c31, default then `--speed-first`);
replay `runs12/replay_12_4.log`, round log `runs12/d24.log`; run dirs `runs12/{g124a,gr0b6201,grd5673a,gre4f244}`.

| run | options (on gr6c7c31) | period_min | cyc_p70 | T70 | area um2 | held-out |
|---|---|---|---|---|---|---|
| gr6c7c31 (12.2 best) | - | 4.40 | 1.157 | 5.09 | 30556 | pass |
| **g124a** | + src:glib12 | **3.94** | 1.158 | **4.56** (4.63 at the 4.0 target) | **29693** | pass 12/12, 64/64 |
| gr0b6201 | + src:glib12 norate:rd_addr | 3.97 | | 4.60 | 30556 | pass |
| gre4f244 | + src:glib12 norate:wr_eng | 3.99 | | 6.72 | 28505 | pass |
| grd5673a | + src:glib12 norate:rd_data | 3.97 | | 6.19 | 27149 | pass |

The loop keeps src:glib12 in both orders and nothing after it: dropping a full-rate pair saves 1-2.5k um2 but costs
cycles (T70 +36-47 %). Cycles did not move (the `size` cycle overlaps the beats). Area fell 0.9k: the 20-bit
`d.len - left` subtract and the burst chain feeding three adders in one cycle are gone (+~50 flops).

New worst paths (`runs12/g124a/gpaths.txt`, at 4.0): rd_data `in_left -> in_left {start,bubble,beat}` 3.865 ns (a
19-bit down-counter, 12.3 move 4 territory) and wr_eng `in_left[17] -> w slot / strb {beat}` 3.519 ns (`need_in =
in_left != 0` gating the beat). The burst-size and status-length paths are off the top 10.
Area (`runs12/g124a/garea.txt`): FIFO slots 14.7k of 29.7k (rd.d axis m0+m1 3.2k, wr.e w m0+m1 2.4k, wr.s sts 1.7k).

vs the hand designs: A2gr 4.80 / 19123 -> g124a T70 -5 % (-3.5 % at the 4.0 target, as A2gr's 4.80 is quoted), area
+55 %; fmax_sk 5.34 / 23978 -> T70 -15 %, area +24 %. Next period move: registered nonzero flags / counter for
`in_left` (12.3 move 4, est. ~-0.3 ns); next area move: AR/AW from state without a slot (12.3 move 5).

## 12.5 Batch 12 verdict

| design | period ns | cyc_p70 | T70 ns | area um2 | source |
|---|---|---|---|---|---|
| g11d (batch 11 best) | 4.50 | 1.679 | 7.56 | 27329 | /tmp/b9/t1 |
| gr6c7c31 (12.2) | 4.40 | 1.157 | 5.09 | 30556 | runs12/gr6c7c31 |
| **g124a (12.4)** | **3.94** | **1.158** | **4.56** (4.63 at 4.0) | **29693** | runs12/g124a |
| glib4 (hand SV of the G-form) | 5.60 | 1.674 | 9.37 | 36544 | AX logs/t1 |
| fmax_sk | 3.75 | 1.424 | 5.34 | 23978 | AX logs/t1/README.md |
| A2gr | 4.00 | 1.199 | 4.80 | 19123 | AX README A2gr_4_1 c02 |
| A2gx | 1.65 | 1.146 | 1.89 | 67471 | AX README A2gx_2.5_1 c16 |

- **T70**: the G-form axi_dma went 7.56 -> 4.56 ns (-40 %) this batch and now beats every hand design in its class:
  A2gr -5 % (-3.5 % on A2gr's at-target rule), fmax_sk -15 %, glib4 -51 %. A2gx (2.4x faster, 3.5x area) is a
  different architecture (wider datapath at 2.5 ns), not reachable by lowering moves.
- **Where the gain came from**: clocks 1.679 -> 1.158 (x0.69; 12.1/12.2 full-rate shared buffers, a lowering choice
  the loop makes) and period 4.40 -> 3.94 (x0.90; 12.4 source fix). Against A2gr the old gap (clocks x1.40,
  period x1.125) is closed on both: cycles now 3 % fewer, period 1.5 % shorter.
- **Area is the gap left**: +55 % vs A2gr, +24 % vs fmax_sk (-19 % vs glib4). Half of it is FIFO slots (14.7k of
  29.7k; A2gr 21 % of 19.1k): the full-rate pairs hold two slots per stream (rd.d axis 3.2k, wr.e w 2.4k) and AR/AW
  sit in a slot where A2gr drives them from state. Dropping a pair saves 1-2.5k but costs 36-47 % T70 (12.4 loop).
- **Loop**: chose every kept option by itself from trigger + keep_t70_ap, in both orders (12.2, 12.4); only the
  12.4 change is a source variant (`src:glib12`), the rest are lowering options.

**Next** (in order): (1) area: AR/AW driven from state without a slot (12.3 move 5, -2.9k est.; AXI needs valid
independent of ready: a lowering mode "registered put without a slot" for pin ports) and a 1-slot full-rate form
(skid on ready only) for the item streams; (2) turn the 12.4 source fix into a lowering move (retime an
action-local expression into a register computed by an earlier action, guarded by a valid bit), so P-form and
other designs get it; (3) `in_left` registered nonzero flag (next worst path, 3.87 ns); (4) carry-overs: fw-des
stall-controller move, E1 wb-dma from fw-hdl-model, A2gx-class architecture batch (G4/G5 split).

# Batch 13: fmax (exploration.md §7 "Fmax steps")

## 13.0 Score at the real fmax

Same emits rescored at tighter targets (`runs13/r130.sh`: AX score.sh, run dir /tmp/b13/t1, tags `<d>_3p0`/`_2p5`;
~40 s per score). `refine_axi.py --target <ns>` now evaluates at another target (run dir /tmp/b13/t1, tag suffix
`_<N>p<M>`; `refine_axi_eval.sh` reads the target from the suffix; held-out is shared with the 4.0 run of the same SV).
All gate 12/12. T70 = period_min x cyc_p70.

| design | target | period_min | closed | cyc_p70 | T70 | area |
|---|---|---:|---|---:|---:|---:|
| g124a | 4.0 | 3.94 | 1 | 1.158 | 4.56 | 29693 |
| g124a | 3.0 | 3.78 | 0 | 1.158 | 4.38 | 30245 |
| g124a | 2.5 | 3.78 | 0 | 1.158 | 4.38 | 30876 |
| gr6c7c31 | 4.0 | 4.40 | 1 | 1.157 | 5.09 | 30556 |
| gr6c7c31 | 3.0 | 4.40 | 0 | 1.157 | 5.09 | 31070 |
| gr6c7c31 | 2.5 | 4.40 | 0 | 1.157 | 5.09 | 32397 |
| g11d | 3.0 | 4.47 | 0 | 1.679 | 7.51 | 27784 |
| g11d | 2.5 | 4.47 | 0 | 1.679 | 7.51 | 28432 |

g124a's fmax is 3.78 ns (4 % below its 4.0 score); gr6c7c31 and g11d were already at their fmax at 4.0. A tighter
target costs 2-4 % area (abc/repair work harder) for no period gain: the designs are bound by a few long cones.

Worst paths of g124a_2p5 (`runs13/gp200.txt`, gpaths; the STA report holds 40 paths), grouped by register class:

| arrival ns | paths | start -> end | class |
|---:|---:|---|---|
| 3.70 | 5 | rd_data `in_left` -> `in_left` (bits 15-18) | carry chain: 19-bit down counter, step on beat |
| 3.51 | 1 | rd_data `in_left` -> `in_act` | compare `in_left != 0` behind the counter |
| 3.40 | 4 | rd_addr `left` -> `lq` (size action) | burst_of: compare/min of `left` against the page cap |
| 3.31 | 4 | wr_eng `left` -> `lq` (size action) | same, write side |
| 2.88 | 3 | rd_addr `addr` -> `addr` | adder: `addr + burst bytes` |
| 2.82 | 3 | wr_eng `in_left` -> `in_left` | carry chain: down counter |
| 2.00 / 1.94 / 1.80 | 3 | wr_eng `in_left` -> s_axis tready; rd_data `out_left` -> rready; rd_addr `left` -> desc ready | compare against 0 to a port |
| 1.32 | 17 | rd_data axis FIFO rp -> m_axis data | FIFO head mux (fanout of rp) |

No fanout net or enable-pin path is within 2 ns of the worst path: 13.4 and 13.5 are not called for at this point.
The ranking says 13.1 (chunked counters: in_left x2, out_left, and the !=0 compares) first, then 13.2 (the burst_of
compare/min and the `addr` add), which A2gx also needed (c02/c03: 4.23 -> 2.49).

**Working target: 2.5 ns** (same target as A2gx; g124a is timing-limited there, 3.78 > 2.5, and 2.5 leaves room
below 3.0 so a move's gain is not capped by the target; area cost vs 3.0 is 2 %). Base point for 13.1-13.3:
g124a_2p5 (T70 4.38 / 30876) and gr6c7c31_2p5 (5.09 / 32397).

## 13.1 Chunked down counters (zuspec-synth fix 13c)

New lowering move `LowerOptions.chunk_counters` (zuspec-synth `proc/chunkcnt.py`, from_core fix `13c`, gform_emit
`--fix 13c`, loop move `fix:13c` in refine_axi.py: fires when a top-3 worst path runs `x[<4] -> x[>=4]` of one state
register). A register of >= 8 bits whose next value holds `r - 1` gets one flag register `r_cz<i>` = `r[4i+:4] == 0`
per 4-bit chunk; the decrement becomes per-chunk `b_i ? c_i - 1 : c_i` with borrow `b_i` = AND of the lower flags,
`r == 0` / `|r` anywhere read the flags, and each flag's next value is `next(r)[chunk] == 0` pushed onto the arms
(arm `c_i - 1` -> `c_i == 1`). Proven sequentially equal by `seqequiv.prove` in tests/test_chunkcnt.py.
In the axi_dma emits it applies to the `in_left` and `out_left` counters.

| tag (2.5 ns) | flags | period_min | area | gate / held-out | T70 (pmin x cyc_p70) |
|---|---|---|---|---|---|
| g124a_2p5 (13.0) | 12.4 best | 3.780 | 30876 | 12/12 | 4.38 |
| g131a_2p5 | g124a + 13c | **3.440** | 31264 (+1.3 %) | 12/12, 64/64 | **3.98** |
| gr6c7c31_2p5 (13.0) | 12.2 | 4.400 | 32397 | 12/12 | 5.09 |
| g131b_2p5 | gr6c7c31 + 13c | 4.420 | 32255 | 12/12, 64/64 | 5.11 |

Without the 12.4 source fix (g131b) the burst-size chain is worst, so 13c does not move the period (13.3 must
retire glib12). g131a's new worst paths (runs13/gp131a.txt): wr_eng/rd_addr `left[15..16] -> lq {size}` (3.32),
rd_addr `bq {size} -> left[19]` (3.33), and the `addr[1] -> addr[15]` add (3.14): no counter in the top 12. Next
class: the burst-size compare and the `left - b` / `addr + b` arithmetic (13.2).

## 13.2 Range-split adders and the burst-size chain (zuspec-synth fix 13a)

New lowering move `LowerOptions.range_split` (zuspec-synth `proc/rangesplit.py`, from_core fix `13a`, gform_emit
`--fix 13a`, loop move `fix:13a`). One pass, in order:
1. **Range analysis** (`Ranges`): upper bounds of every term; registers by fixpoint over their next values (init
   included unless noreset), min patterns `ite(p<q, p, q)` (also per slice), `C - x <= C` when `x <= C`.
   axi_dma: proves `bq <= MAXB` (and `b`, `min(MAXB, to4k)`); `left`, `addr` stay unbounded.
2. **Min-chain reassociation** (`reassoc_min`): `min(min(l, K), z)` -> `min(l, min(K, z))` when K is small, then
   everything computed from it is Shannon-expanded on the new compare `s = l < min(K, z)`: `lq = s ? f(l) : f(min(K,
   z))` with `f = (b - 1) >> BS`. `l` (= `left`) reaches `bq`/`lq` through one compare and one mux.
3. **Split** (`_Split`): `x +- y` with `y < 2^k` -> k-bit op + `x_hi +- 1` carry-select; `x < y` -> `x_hi == 0 &
   x_lo < y_lo` only when `x`'s high bits are register bits (`_cheap_hi`); `C - v < K` -> `v > C - K`.
4. **Zero-test sharing**: `x == 0` next to a split `x < y` -> `x_hi == 0 & x_lo == 0` (shares `x_hi == 0`).
Each step is proven sequentially equal in tests/test_rangesplit.py (`seqequiv.prove`).

| tag (2.5 ns) | 13a content | period_min | area | gate / held-out | T70 |
|---|---|---|---|---|---|
| g131a_2p5 (13.1) | none | 3.440 | 31264 | 12/12, pass | 3.98 |
| g132a_2p5 | split add/sub/ult | 3.610 | 31046 | 12/12, pass | 4.18 |
| g132b_2p5 | + narrow selections | 4.200 | 31027 | 12/12, pass | 4.86 |
| g132c_2p5 | ult split only on register operands, narrow reads only | 4.030 | 31111 | 12/12, pass | 4.67 |
| g132d_2p5 | + min reassociation, Shannon on `s`, `C - v < K` | 3.530 | 30965 | 12/12, pass | 4.09 |
| g132e_2p5 | + zero-test sharing | **3.310** | 31060 (-0.7 %) | 12/12, pass | **3.84** |

Splitting alone (a-c) removed the `addr + bq` / `left - bq` adder paths but made the burst-size chain worse (two
dependent compares + muxes before `b - 1`). The reassociation (d) fixed rd_addr (its left path left the top 12);
wr_eng then showed `left[9] -> lq` 3.40 through a serial OR chain: abc merged the `left != 0` guard (20-bit zero
test) with the split's `left[19:7] == 0`; sharing the zero test (e) cut it to 3.18-3.22.
Worst after g132e (runs13/gp132e.txt): wr_eng `left[10] -> lq` 3.22, rd_addr `addr[1] -> lq` 3.15 (to4k compare:
the `C - v < K` rewrite did not fire there because the 13-bit sub is already split into `{carry, 12-bit}` slices),
wr_eng `in_left[0] -> in_left[16..17]` 3.11 (chunked counter's flag chain).
What range analysis could not prove: bounds of `left`/`addr` (loaded from the descriptor: unbounded), and the cap
`MAXB - off` is bounded only through `C - x <= C`; the A2gx cap reformulation is not needed after reassociation.
Drivers: runs13/r132.sh, r132b.sh, r132c.sh, r132d.sh, r132e.sh.

## 13.3 Retime into an earlier action

zuspec-synth full suite after 13a: 55 failed / 96 errors, the known baseline (no new failures).

What the batch-12 source fix (glib12) still buys after 13a/13c: g133a_2p5 = g132e flags without `--src glib12`
(`runs13/r133a.sh`): **5.30 ns** / 32083 µm², gate 12/12, cyc_p70 1.156 (g132e with glib12: 3.31 / 31060).
Worst paths (`runs13/gp133a.txt`): wr_eng `addr -> addr {issue_aw}` 5.21 (`addr + burst_of(addr, left)`),
rd_addr `left -> addr {issue_ar}` 4.44, wr_eng `desc.item.len -> ent.len {beat}` 4.24 (`d.len - left`).
glib12 = a `size` action registering the burst size/len (bq/lq, valid bit bv) a cycle before issue, plus (wr) a
`done_b` counter replacing `d.len - left`. Planned move ("precompute", fix 13r): state/notes/13.3.md of the packet.

**13.3a precompute move** (zuspec-synth `passes/precompute.py: precompute(comp, blk, actions)`, applied by
`guarded_to_task(comp, precompute=None)` before its rewrite; default spec = module global
`zuspec.synth.passes.precompute.PRECOMPUTE`, e.g. `rd_addr.issue_ar,wr_eng.issue_aw`; gform_emit.py `--precompute
<spec>`; Track B: `guarded_to_task(comp)` unchanged when the global is empty). For a selected action A: block locals
assigned from state only (and load-struct fields reading them) are computed by a new first action `A_pre`
(guard `!A_pv && <A's state-only guard conjuncts>`, locals as in A then `A_q_x <= x; A_pv <= 1`); A gets `&& A_pv`,
uses the q registers; every action writing a state var those expressions read (A too) and reset clear `A_pv`.
Test `tests/test_precompute.py`. First try (g133b_2p5) registered the load field from the *old* q_b: gate 0/12.
Fixed (P recomputes the locals blocking): **g133c_2p5** (`runs13/r133b.sh`) **4.45 ns** / 31029 µm², gate 12/12,
held-out 64/64, cyc_p70 1.188 (g133a 5.30 / 32083 / 1.156; g132e with glib12 3.31 / 31060).
Worst paths (`runs13/gp133c.txt`): wr_eng `desc.item.len -> ent.len {beat}` 4.20 (`d.len - left`, next),
wr_eng `addr -> issue_aw_q_len` 3.80 and rd_addr `addr -> issue_ar_q_ar_len` 3.70 (burst_of then len in A_pre).
A_pre's guard narrowed to A's conjuncts that read only the precomputed inputs (`left != 0`; not `run`, `!bon`,
`!fin`: a later write of those inputs clears A_pv anyway), so the next burst's size is computed during the current
burst's beats: **g133d_2p5** (`runs13/r133d.sh`) **4.40 ns** / 30895 µm², gate 12/12, held-out 64/64, cyc_p70
**1.160** (g133c 1.188). zuspec-synth full suite with precompute: 55 failed / 96 errors = baseline.
Worst paths (`runs13/gp133d.txt`): wr_eng `desc.item.len -> ent.len {beat}` 4.14 (`d.len - left`); then
`addr -> issue_aw_q_len` 3.57, rd `left -> issue_ar_q_ar_len` 3.50.

**13.3b complement counter** (zuspec-synth `passes/precompute.py: complement(comp, blk, actions)`, applied by
`guarded_to_task(comp, precompute=None, compl=None)` after precompute; default spec = module global
`zuspec.synth.passes.precompute.COMPLEMENT`, e.g. `wr_eng.beat`; gform_emit.py `--compl <spec>`). In the selected
actions, `c - s` (s state, c not reading s) becomes a new register `s_cmp` when every write of s is non-blocking
`s <= c` (adds `s_cmp <= 0`) or `s <= s - k` (adds `s_cmp <= s_cmp + k`); reset sets it to 0. Valid when c holds
while s counts (here c = `desc.item.len`, popped only in finish); the spec asserts that. Tests in
`tests/test_precompute.py` (5 pass); full suite 55 failed / 96 errors = baseline.
**g133e_2p5** (`runs13/r133e.sh` = r133d + `--compl wr_eng.beat`): **3.50 ns** / 31862 µm², gate 12/12, held-out
64/64, cyc_p70 1.160 (g133d 4.40 / 30895; hand glib12 g132e 3.31 / 31060).
Worst paths (`runs13/gp133e.txt`): wr_eng `left[7] -> left_cmp[17]` 3.42 and rd_addr `left[7] -> left[18]
{issue_ar}` 3.38 (the `left - q_b` / `left_cmp + q_b` carry chains and their action enables), then rd
`left -> issue_ar_q_ar_len` 3.31.
Verdict: the batch-12 source fix is now two automatic moves; tool 3.50 vs hand 3.31 ns (+6%), area +2.6%.

**13.3c zero flags after the range split** (zuspec-synth fix **13s**, `LowerOptions.chunk_split`, runs after 13a in
`proc/lower.py`; `proc/chunkcnt.py: chunk_counters(nl, report, split=True)`). The 13.3b limiter was not the
`left - q_b` adder: 13a already split it (7-bit low subtract + borrow into `left[19:7] - 1`). The path was
`left[7..19] == 0` (the action guard `left != 0`, 20-bit compare) fanning into every `left` bit's select. 13c did not
apply because `left`'s next has no whole-register `left - 1`. 13s: a register whose next value decrements only its
high part `r[base:] - 1` gets flag registers `r[0 +: base] == 0` and per 4-bit high chunk `== 0`; `r == 0`,
`r[..base] == 0` and `r[base:] == 0` read the flags; the high decrement is chunked as in 13c; the low flag's next
uses `a - b == 0 <=> a == b`. Test `tests/test_chunkcnt.py::test_chunk_split_after_range_split` (seqequiv proof);
chunkcnt/rangesplit/precompute tests 14 pass.
**g133f_2p5** (`runs13/r133f.sh` = r133e + `--fix 13s`): **3.40 ns** / 31737 µm², gate 12/12, held-out 64/64,
cyc_p70 1.160. Worst (`runs13/gp133f.txt`): wr_eng `addr[7] -> issue_aw_q_len[3]` 3.24 (burst-length compute
in the precompute action) and `issue_aw_q_b[1] -> left_cmp[17]` 3.26 (the complement counter's `+ q_b` and its
high-part increment).
**13.3 verdict**: the batch-12 source fix is three automatic moves (precompute, complement counter, split-zero
flags); tool 3.40 ns / 31737 vs hand g132e 3.31 / 31060: +2.7 % period, +2.2 % area, gate and held-out pass. Just
outside the ~2 % bar; the remaining gap is the wr_eng `left_cmp + q_b` increment (13a split it, the chain
ending is the 13-bit `+1` select) and the burst-length compute.

## 13.6 Loop at the working target with the automatic moves; batch-13 verdict
refine_axi.py gains the 13.3 moves as loop moves (flags: `pre:<m>.<a>` -> `--precompute`, `compl:<m>.<a>` ->
`--compl`, `fix:13s`), `--auto` (drops the `src:glib12` source-fix move) and KNOWN tags for g133a/d/e/f at 2.5.
Triggers (guess-level binding to gpaths names): `pre:<m>.<a>` = a top-3 path ends at a state register of m whose
{action set} ends in a (one move per `begin : a` label in the source, `src_actions()`); `compl:<m>.<a>` = a top-3
path starts at m's held item field (`port .. .f[i]`) and ends at a channel load in {a}; `fix:13s` = 13a and 13c
are on and a top-3 path is a carry chain `x[<8] -> x(_cmp)[>=8]`. Start = g133a options (batch-12 loop result
gr6c7c31 + 13c + 13a, no source fix; 5.30 ns). Script `runs13/r136.sh`; tables `runs13/loop136.txt`
(--speed-first) and `runs13/loop136d.txt` (default order). Every run gate 12/12, held-out 64/64.

| it | move (--speed-first) | period | cyc_p70 | T70 | area | kept |
|---|---|---:|---:|---:|---:|---|
| 0 | start (g133a) | 5.30 | 1.156 | 6.13 | 32083 | start |
| 1 | +fix:13s | 4.84 | 1.156 | 5.60 | 32501 | yes |
| 2 | +pre:wr_eng.issue_aw | 4.51 | 1.156 | 5.21 | 32017 | yes |
| 3 | +compl:wr_eng.beat | 3.87 | 1.156 | 4.47 | 32564 | yes |
| 4 | +pre:rd_addr.issue_ar (= g133f) | **3.40** | 1.160 | **3.94** | 31737 | yes |
| 5-7 | +norate:rd_addr / rd_data / wr_eng | 3.53 / 3.76 / 3.38 | 1.16 / 1.55 / 1.68 | 4.09 / 5.84 / 5.69 | 32537 / 29140 / 30225 | no |

The loop finds the g133f point by itself (same options as runs13/r133f.sh), in the order the worst paths ask for.
Default order (area moves first, `loop136d.txt`): after each keep it re-tries the three `norate:` prunes (all
rejected: no gain, or cyc_p70 1.16 -> 1.56/1.68), so it hits max_iter 12 at it 12 `+compl:wr_eng.beat` = 3.87 /
32564, one move short. For an fmax objective use `--speed-first` (or raise max_iter). A from-plain run at 2.5 was
not done (it would replay batches 9-12 at the new target, ~12 more evals).
Keep rule: keep_t70_ap (T70 gain >= 1 %; area may grow by the T70 gain, >= 5 %). No kept move here grew area by
more than 1.6 %; the rule was never close to admitting a 1.5-2x area growth, so it is not tested by this batch
(A2gx-style 2-slot FIFOs everywhere would be such a case and would need an explicit area cap).

13.5 (fast 2-slot channel): dropped. In g133f's 40 STA paths the slowest channel FIFO path (rd_data axis FIFO rp
-> m_axi_rready) arrives at 1.64 ns vs 3.26 worst; FIFO head muxes 1.19 ns. No channel path to speed up.

Verdict (period ns x cyc_p70 = T70; area µm²):

| design | period | cyc_p70 | T70 | area | how |
|---|---:|---:|---:|---:|---|
| g124a @4.0 (batch-12 end) | 3.94 | 1.158 | 4.56 | 29693 | loop + glib12 source fix |
| g124a @2.5 | 3.78 | 1.158 | 4.38 | 30876 | same emit, scored at 2.5 |
| **loop 13.6 = g133f @2.5** | **3.40** | 1.160 | **3.94** | 31737 | loop, automatic moves only, no source edit |
| g132e @2.5 (hand) | 3.31 | 1.160 | 3.84 | 31060 | 13a/13c + glib12 source fix |
| A2gr (§7, @4.0) | 4.00 | 1.199 | 4.80 | - | hand RTL |
| fmax_sk (§7) | 3.75 | ~1.42 | 5.34 | - | hand RTL |
| A2gx | 1.65 | 1.146 | 1.89 | 67471 | hand RTL, 2-slot FIFOs everywhere |

Automatic result vs batch 12: T70 4.56 -> 3.94 (-14 %), area +6.9 %; vs the hand source fix g132e +2.6 % T70,
+2.2 % area; beats A2gr (-18 %) and fmax_sk (-26 %). A2gx is still 2.1x faster at 2.1x the area.
A2gx techniques now lowering moves: chunked counters with flag registers (13c, 13s), range-split arithmetic
and zero-test sharing (13a), retime into an earlier action (precompute), complement counter. Not moves: the
2-slot channel everywhere (A2gx's FIFOs; not on our critical paths at 3.4 ns, area 75 % of A2gx), and A2gx's
architecture (wider per-beat datapath split across more stages). Remaining limiter: wr_eng burst-length compute
in the precompute action (`addr -> issue_aw_q_len` 3.24) and `issue_aw_q_b -> left_cmp` (3.26).
zuspec-synth full suite after 13s: 55 failed / 96 errors = baseline (same files). Track B entry points unchanged
(refine_options, keep_option, OptionMove; guarded_to_task defaults).

# Batch 14: least area that meets a throughput threshold (exploration.md §7 "Threshold steps")

## 14.0 The batch-13 speed moves check their own preconditions and are set per run

**(b) per-run options.** zuspec-synth `proc/lower.py` `LowerOptions.precompute` / `.complement` (spec strings
`"comp.action,.."`) replace the module globals of `passes/precompute.py`. `guarded_to_task(comp, precompute=None,
compl=None, opts=None)`: explicit args win, else `opts`. fw-hdl-fe-sv `to_ir(..., lower_opts=)`,
`ElabResult.to_ir(..., lower_opts=)`, `emit_module_top(..., run_precompute=, run_compl=)`. gform_emit flags unchanged.

**(a) loan-time analysis (owner note; Anvil review "What to adopt" 1).** New zuspec-synth `passes/loans.py`:
a move declares `Loan(what, value, openers, users)`; `loans.check(blk, loan)` returns None or the refusal reason.
Write sites of the value: non-blocking writes of any state it reads (blocking local definitions expanded) and
`ch.pop()` of any channel whose held item it reads. Accepted when a set H of guard literals over state flags is
inductive for "literal true => no write since the last opener": false after reset; an action that may set it is an
opener, or fires only under a literal of H and is exclusive with every writer; each write site is exclusive with it
or clears it on its own path; openers exclusive with writers; every user fires only under a literal of H.
Exclusivity: enumerate the guards' atoms (`a != b` = `!(a == b)`; >16 atoms = not exclusive).
- `precompute.complement(comp, blk, actions, refused=None)` declares the loan of `c` (openers: the `s <= c`
  actions; users: the actions it rewrites) and appends refusal reasons to `refused`; `guarded_to_task` logs them
  as warnings (`complement refused in <comp>: ...`).
- Real case accepted: wr_eng `d.len` (desc item) held via run -> bon (start sets run; issue_aw sets bon under run
  and is exclusive with finish via `left != 0 && !fin` vs `left == 0 || fin`; finish pops and clears run).
  g133f re-emitted (/tmp/b14/r140b): all 8 cfgs identical to /tmp/b10/r/g/g133f_2p5 (files.f paths aside).
- The batch-13 unit test case was unsound and is now refused: `start` captured `desc.item.n` and popped desc in
  the same action. Tests (test_precompute.py, 7 pass): accepted case pops with the last beat; refused: pop in the
  opener, pop on every beat, `c` reading a register both actions write.
- **Left for later:** precompute does not yet declare a loan (it is safe by construction: every writer of its
  inputs clears its valid flag); the 14.3 AR/AW-from-state move must declare "address holds from request to
  acceptance"; handshake intervals (valid to acceptance) are not derived from the channel protocol, a move must
  declare them. The equivalence check stays the backstop in the gate.
- Stable entry points for Track B: `zuspec.synth.passes.loans.Loan`, `.check`; `complement(..., refused=)`.

## 14.1 Threshold objective in the loop
zuspec-synth `explore/refine.py` (new, opt-in; Track B entry points unchanged): `keep_threshold(t_star, b, c, ...)`
/ `make_keep_threshold(t_star, infeasible=keep_option_t70)` -- while the best is over T*, a candidate that meets
T* is kept whatever its area ("meets T*"), otherwise the T70 rule decides; once the best meets T*, only area
counts (kept iff area drops by > area noise and T70 stays <= T*; "misses T*" / "no gain"). `threshold_best(points,
t_star)` (least area among feasible, else least T70) and `threshold_target(t_star, cyc_p70)` (T*/cyc_p70 rounded
down to 0.05, floor 2.5). Tests: tests/test_explore_refine.py (21 pass).
refine_axi.py `--t70-max <ns>` selects it (infeasible phase = keep_t70_ap) and appends every evaluation to
`runs14/points.jsonl` (tag, opts, flags, area, T70, period, cyc_p70, scored target, t_star, target_ask). Scoring
still uses `--target`; target_ask is recorded only (scoring at it = 14.1b).
Dry run on the cached batch-13 loop (r136.sh start g133a, --target 2.5 --auto --speed-first), no new runs:
- T* 4.80 (`runs14/dry141_t4.8.txt`): +13s, +pre aw (T70); +compl 4.47 "meets T*"; +pre ar 31737 "area"
  (smaller and still feasible); norate:rd_data/wr_eng (29140 / 30225 but T70 5.84 / 5.69) "misses T*". Best = g133f.
- T* 5.30 (`runs14/dry141_t5.3.txt`): +pre aw 5.21 "meets T*" (32017); +compl rejected (bigger, no T70 bonus);
  norate:* all miss T*. Best 32017 at T70 5.21 -- the loop only adds options, so it cannot get back below the
  start's area: needs 14.2 drop moves.

## 14.1b Each point scored at the target its threshold asks for
refine_axi.py with `--t70-max`: the start point is scored once at `--target` (only for its cyc_p70; cycles per
item do not depend on the target), then every point at ASK = threshold_target(T*, cyc_p70). `keep_rederive`
re-derives ASK when a kept point's cyc_p70 is > 2 % off, **or when its own ask is tighter** (needed: cyc 1.156 ->
1.160 left ASK at 4.15, where g133f closes at 4.15 but T70 4.814 misses 4.8), and rescores the kept point at the
new ASK. Tags `<tag>_<ns p>` in /tmp/b13/t1; when the same SV was emitted at another target the loop prints
`RESCORE <tag> <score.sh cmd>` (~40 s, held-out result shared by base tag) before NEED. Driver `runs14/cyc141b.sh`.
Run (r136 start, `--target 2.5 --auto --speed-first --t70-max 4.8`; `runs14/loop141b_t4.8.txt`, 10 points in
points.jsonl): ASK 4.15 (cyc 1.156), -> 4.10 at it 3.
| it | move | target | period | T70 | area | kept |
|---|---|---|---|---|---|---|
| 0 | start g133a | 4.15 | 5.30 | 6.13 | 30986 | (2.5: 32083) |
| 1 | +fix:13s | 4.15 | 4.85 | 5.61 | 31201 | T70 |
| 2 | +pre aw | 4.15 | 4.51 | 5.21 | 30843 | T70 |
| 3 | +pre ar | 4.10 | 4.38 | 5.08 | 30414 | T70 (ASK -> 4.10) |
| 5 | +compl wr_eng.beat (= g133f) | 4.10 | 3.94 | 4.57 | 30873 | meets T* |
| 7 | +norate:rd_addr | 4.10 | 4.10 | 4.75 | 31668 | no gain |
| 8/9 | +norate:rd_data / wr_eng | 4.10 | 4.05 / 4.09 | 6.29 / 6.89 | 28291 / 29413 | misses T* (cyc 1.55 / 1.68) |
Best for T* 4.8: g133f at 4.10 ns, **30873 um2** (T70 4.57) vs 31737 scored at 2.5 (dry run 14.1): -2.7 %. The
period target buys little area here; abc lands at 3.94 for a 4.10 ask. The big area moves (norate, -8 %) miss on
cycles, not period -- the target cannot rescue them. Note the flow's own T70 column (target x cyc when closed) is
4.756 for g133f_4p1; the loop's T70 is period_min x cyc_p70 (4.57).

## 14.2 Drop moves: a looser threshold gives back the speed fixes it does not need
zuspec-synth `explore/refine.py` (opt-in; Track B entry points unchanged, `option_moves`/`refine_options`
signatures unchanged): an `OptionMove` named `drop:<opt>` removes `opt` (skipped when off); history label `-opt`
(`move_label`). Tests `test_option_moves_drop`, `test_refine_options_threshold_drops_option` (23 pass).
refine_axi.py `drop_moves(speed)`: only with `--t70-max`, placed first in the table, fire once the best meets T*
(feats `t70` <= T*). Droppable = speed-class options (fix:* path cuts, pre:/compl:), not rate:/shared:/src:/pin
depth:*=1 nor area options (bypass, fix:10c, depth:*=0, norate). Order: reverse speed-table order (guess; garea
cannot attribute a lowering fix to instances).
Run T* 5.3 (r136 start, `--target 2.5 --auto --speed-first --t70-max 5.3`; ASK 4.55 for cyc 1.156;
`runs14/loop142_t5.3.txt`, 14 points in points.jsonl):
| it | move | period | T70 | area | kept |
|---|---|---|---|---|---|
| 0 | start g133a | 5.30 | 6.13 | 30928 | start |
| 1 | +fix:13s | 4.85 | 5.61 | 31105 | T70 |
| 2 | +pre:wr_eng.issue_aw | 4.53 | 5.24 | 30790 | meets T* |
| 3 | -fix:13s | 4.54 | 5.25 | 30569 | area |
| 5 | -fix:13c | 4.55 | 5.26 | 29860 | area |
| 9 | -fix:10s | 4.54 | 5.25 | **29591** | area |
| 4/7, 8 | -fix:13a, -fix:11a | 4.52-4.55 | ~5.2 | 30768/30159, 30085 | no gain |
| 6/10, 11, 12 | -pre aw, -fix:13a, -fix:11a | 4.71-5.59 | 5.4-6.5 | 29661-30288 | misses T* |
Best for T* 5.3: **29591 um2** (T70 5.25), options `bypass:c depth:rd_data.cmd=0 depth:wr_sts.ent=0 fix:10c fix:11a
fix:13a fix:9a norate:wr_sts pre:wr_eng.issue_aw rate:all` (tag gr442cfc_4p55) vs 32017 in the dry run
(add-only, 2.5 ns) and 30986 (g133a at 4.15): -4.5 % on g133a. fix:13s was needed only to get feasible, and
pre:issue_aw then made it redundant. The loop stopped at max_iter 12 with -fix:9a untried. Not rerun: T* 4.8
(the drop moves now also fire there; 14.4 reruns every T*).

## 14.3 (b): 1-slot full-rate channel form

Move `slot1:<mod>.<put>` (refine_axi.py PRUNE, area class; fires when `rate:all` is on and the module is not
`norate:`): the pair's put port as ONE slot whose room is "not full or ready" (ready = the consumer's
combinational pop, as with the depth-0 get), instead of the shared 2-entry buffer. Lowering: depth spec
`<mod>.<put>=1p` (zuspec-synth passes/run_lower.py `port_pipes`; proc/from_core.py `task_design(pipes=)`,
`_Task.pipes`, room term in `_nb_val`). Precondition, refused with FW-E-EMIT-DEPTH and a reason: a depth-1 put
port used through room()/load(). No loan is needed: the item stays in the slot until the handshake (FIFO rule).
Stable entry points for Track B: `port_depths` accepts `=1p`; `task_design(..., pipes=frozenset())` default off.
Runs: runs14/r143.sh; FLOW rows runs14/r143_flow.txt (/tmp/b13/t1 rows 61-70). All gate 12/12 + held-out 64/64.

| tag | base | 1-slot puts | ask ns | cyc_p70 | period_min | area um2 | T70 (target x cyc) |
|---|---|---|---|---|---|---|---|
| gr99bc50_4p55 | T* 5.3 loop best (+pre:rd_addr.issue_ar) | - | 4.55 | 1.160 | 4.55 | 29436 | 5.28 |
| g143a_4p55 | gr99bc50 | rd_data.axis | 4.55 | 1.162 | 4.55 | 25925 | 5.287 |
| g143c_4p55 | gr99bc50 | rd_data.axis, rd_addr.ar | 4.55 | 1.159 | 4.54 | **24781** | 5.273 |
| g143b_4p55 | gr99bc50 | rd_data.axis, wr_eng.w | 4.55 | 1.203 | 4.54 | 22943 | 5.474 (misses) |
| g143b_4p4 | same emit | rd_data.axis, wr_eng.w | 4.40 | 1.203 | 4.47 (open) | 22961 | 5.38 (misses) |
| g133f_4p1 | T* 4.8 best (14.1b) | - | 4.10 | | | 30873 | 4.57 loop |
| g143d_4p1 | g133f | rd_data.axis, rd_addr.ar | 4.10 | 1.160 | 4.04 | **26066** | 4.756 |

Result: kept. T* 5.3 best 29591 -> 24781 um2 (-16.3 %); T* 4.8 best 30873 -> 26066 (-15.6 %), clocks unchanged.
wr_eng.w as one slot costs clocks (cyc_p70 1.16 -> 1.20; the AXI W side stalls leave a bubble) and does not
close at 4.40: only for a looser T*. Rough comparison (areas derived from batch-12 ratios, not rescored; **superseded by 14.4c**, which scores the hand
designs at matched targets): A2gr
~19.2k um2 at T70 4.80, fmax_sk ~23.9k at 5.34; g143c is within ~4 % of fmax_sk area at a better T70.
Loop status: the T* 5.3 loop (max_iter now 20 with --t70-max) found +pre:rd_addr.issue_ar (29436) and was
spending its last moves on drop: moves; slot1 points above were evaluated by hand, not yet reached by the loop
(14.4 reruns every T*: the drop moves should not run before area moves, or max_iter must grow further).
score.sh refuses after 60 FLOW rows per run dir: export T1_CAP=400 (env var, no AX edit).

## 14.3 (b) cont.: AR/AW driven from state (no channel slot)

Move `state:<mod>.<put>` (refine_axi.py PRUNE, area class, ahead of slot1; fires when `pre:<mod>.issue_*` is on,
for rd_addr.ar / wr_eng.aw): the put's valid is the action's guard without room() and its data the loaded item,
both from registers; no slot. Lowering: depth spec `<mod>.<put>=0s` (run_lower `port_states`; from_core
`task_design(states=)`, `_put0_pins`). Loan (owner rule): zuspec-synth passes/loans.py `put_from_state` declares
`Loan("<port> from state", value=[guard, item], users={action})`: the guard's and item's sources hold from request
to acceptance; refused (FW-E-EMIT-DEPTH with the reason) if another action that may fire with the guard writes
them, or the item/guard read a channel, or the load is conditional. `implied()` proves flag invariants
(rd_addr: bv => left != 0 rules out finish). guarded_to_task stores the verdicts as `fw_from_state` on the run
block. Stable entry points for Track B: `port_depths` accepts `=0s`; `task_design(..., states=frozenset())`
default off. On the axi_dma only AR and AW pass (others read a channel or load under a condition).
Unit tests: zuspec-synth tests/test_guarded_from_core.py `test_put_from_state*`; test_precompute.py `-k from_state`.

| tag | base | slots | ask ns | cyc_p70 | period_min | area um2 | T70 |
|---|---|---|---|---|---|---|---|
| g143c_4p55 | gr99bc50 | rd_data.axis 1p, rd_addr.ar 1p | 4.55 | 1.159 | 4.54 | 24781 | 5.273 |
| g143e_4p55 | gr99bc50 | rd_data.axis 1p, rd_addr.ar 0s, wr_eng.aw 0s | 4.55 | 1.175 | 4.54 | **23325** | 5.346 |
| g143e_4p5 | same emit | same | 4.50 | 1.175 | 4.50 | **23325** | 5.288 |

Gate 12/12, held-out 64/64. -1456 um2 (-5.9 %) vs g143c, -2600 (-10 %) vs g143a; cyc_p70 +1.4 % (guess, not
traced: with no slot the engine cannot compute its next address while one waits for acceptance).
T70 5.346 misses T* 5.3 by 0.9 % at the 4.55 ask; rescored at 4.5 (g143e_4p5, same emit): period_min 4.50,
area 23325 (unchanged), T70 5.288: meets T* 5.3, new best at that threshold (was 24781). Kept as a move.

## 14.3 (c): top area class and the pin-get slot move

garea on g143e_4p5 (23325 um2; /tmp/b14/garea_143e.txt): **FIFO slots 10.2k (44 %)** (seq 8648 + comb 1513), then
register state 12.1k spread over ~30 registers (largest wr.e in_left 1.1k). Slots, largest first: wr.e ent 2.05k,
wr.s sts 1.73k, rd.a cmd 1.63k, wr.e desc 1.27k, wr.e w m0+m1 2.4k, rd.d axis 0.66k.

- Lowering-controlled and small: **wr.e desc** (a pin get port; `depth:wr_eng.desc=0`, as rd_addr.desc=0 already
  is). New loop move (refine_axi.py make_table, area class): `depth:<mod>.<get>=0` for every pin get port that
  garea shows holding a slot. No precondition beyond that: a pin get at depth 0 is always legal (the engine reads
  the pin until it pops); the threshold rejects it when the pin then lands on a worst path.
- Not controlled by a lowering choice now (ideas): ent / cmd (put ports; consumer side already depth 0; put at
  depth 0 is refused unless from state, and these load under a condition); wr.s sts (put pin, loads under a
  condition); w (2-entry rate buffer; 1p costs cycles, 14.3b). Idea: a conditional from-state put (valid =
  guard & cond) would remove ent/sts/cmd (~5.4k) if the loan holds; not tried.

| tag | src | wr_eng.desc | ask ns | cyc_p70 | period_min | area um2 | T70 |
|---|---|---|---|---|---|---|---|
| g143e_4p5 | glib | slot | 4.50 | 1.175 | 4.50 | 23325 | 5.288 |
| g143f_4p5 | glib | depth 0 | 4.50 | 1.174 | 5.71 (open) | 22009 | misses |
| g143h_4p5 | glib12 | slot | 4.50 | 1.174 | 4.37 | 23575 | 5.283 |
| g143g_4p5 | glib12 | depth 0 | 4.50 | 1.171 | 4.43 | **22188** | **5.269** |

All gate 12/12, held-out 64/64 (FLOW rows 73-75 in /tmp/b13/t1; runs14/r143.sh). g143f: worst path
s_axis_write_desc_len -> ent slot .len (the `d.len - left` subtract reads the pin; -1.66 ns slack). glib12 computes
the status length as a counter (12.4), so the pin reaches no long path: -1387 um2 (-5.9 %) vs g143h, new best for
T* 5.3 (was g143e 23325). Loop order: a desc=0 rejected on glib is offered again once src:glib12 is kept
(refine.py option loop `tried` holds whole option sets, not move names).
14.4 also moves drop: moves after the area moves (make_table; were first).

## 14.4 Area/T70 front over T*
Loops: `TS=<T*> bash explore/results/phase4/runs14/cyc141b.sh <n>` (r136 start, `--target 2.5 --auto --speed-first
--t70-max <T*>`, max 20 its), tables runs14/loop144_t{4.8,4.4,4.0,3.94}.txt; every point gate 12/12 + held-out.
| T* | best tag | ask ns | period | cyc_p70 | area um2 | T70 | how |
|---|---|---|---|---|---|---|---|
| 5.3 | g143g_4p5 | 4.50 | 4.43 | 1.171 | 22188 | 5.27 | hand (r143.sh): glib12 + wr_eng.desc=0 |
| 4.8 | gr9ee96b_4p05 | 4.05 | 3.80 | 1.175 | 22956 | 4.46 | loop it 14 (loop best) |
| 4.8 | **gre192fa_3p7** | 3.70 | 3.69 | 1.217 | **20143** | 4.49 | T* 4.4 loop it 16 (rejected there); gr9ee96b + slot1:wr_eng.w |
| 4.4 | gr9ee96b_3p7 | 3.70 | 3.65 | 1.175 | 22967 | 4.29 | loop it 15 (same options as 4.8) |
| 4.0 | gre07530_3p4 | 3.45 | 3.39 | 1.158 | 30726 | 3.93 | loop it 18 (g133f options - fix:13a) |
| 3.94 | g133f_3p35 | 3.35 | 3.40 | 1.160 | 31056 | 3.944 | loop it 4; misses T* by 0.004 |
| ref | A2gr | 4.00 | 4.00 | 1.199 | ~19.2k | 4.80 | hand RTL (14.3(b) estimate) |
| ref | fmax_sk | 3.75 | 3.75 | ~1.42 | ~23.9k | 5.34 | hand RTL (14.3(b) estimate) |
Options of gr9ee96b: g133f options + depth:wr_eng.desc=0, depth:wr_sts.b=0, state:rd_addr.ar, state:wr_eng.aw,
slot1:rd_data.axis (all five area moves kept, in that order, at both T* 4.8 and 4.4; no drop move kept).
- **Loop miss (fix next)**: slot1:wr_eng.w raises cyc_p70 1.175 -> 1.217. The T* 4.8 loop scored it at its fixed
  ask 4.05 (period 4.05, T70 4.93: misses) and rejected it; the T* 4.4 loop scored the same options at ask 3.70 and
  got T70 4.49, which meets 4.8 at 20143 um2 (-12 % on the 4.8 loop best). A candidate that misses T* only because
  its own cyc_p70 rose should be rescored at ask T*/own cyc (4.8/1.217 = 3.94) before rejecting it.
- **14.4b (fixed)**: refine_axi.py `keep_rederive` now retries a "misses T*" candidate whose cyc_p70 is > 2 % above
  the best's and that closed at the ask, at its own ask floor_0.05(T*/cyc); kept there -> the loop's ask follows it.
  Per-pair `rate:` moves no longer fire while rate:all is on (they were 9 identical 23613 evals), and `--max-iter`
  (driver `MI=26`). Rerun T* 4.8 (runs14/loop144b_t4.8.txt, `MI=26 TS=4.8 cyc141b.sh`): it 13 slot1:wr_eng.w kept at
  own ask 3.90 (23613), it 20 slot1:rd_data.axis -> best **gre192fa_3p9 20102 um2, period 3.89, T70 4.75** (meets
  4.8; -12 % on the old 4.8 best 22956). Same options as gre192fa_3p7 (20143 @ 4.49): the looser ask buys only 0.2 %
  area. Retries tried and rejected: pre:rd_data.beat (own ask 3.55 / 3.40), pre:wr_eng.beat (3.20, twice).
- **Front**: 22188 @ 5.27 (hand) -> 20143 @ 4.49 -> 22967 @ 4.29 -> 30726 @ 3.93 (22188 is dominated by 20143). The 4.8 point (22956 @ 4.46) is dominated in
  practice by the 4.4 point (+11 um2, -4 % T70): area is flat ~23k from T70 5.27 to 4.29, then jumps +34 % to
  ~31k below ~4.0. At T* 4.0 every area move misses T* (best misses: slot1:wr_eng.w 27825 @ 4.08,
  slot1:rd_data.axis 27362 @ 4.15, state:rd_addr.ar 29053 @ 4.19); only -fix:13a was kept (-1 %).
- **T* 3.94**: the loop got stuck at T70 3.944 (ask drifted 3.40 -> 3.35, period stayed 3.40); drop moves only fire
  once the best meets T*, so -fix:13a (which reached 3.93 in the 4.0 run) was never tried. The 4.0 result meets
  3.94 and is the front point there. Loop does not search for a different ask once period stalls (idea, not done).
- **vs hand designs** (**superseded by 14.4c**: A2gr and fmax_sk were quoted at their 4.0-target scores, not their own
  fmax; the "faster than A2gr" claims below do not hold): at T* 4.8 (A2gr's T70) the automatic gre192fa_3p7 is 20143 vs A2gr 19123 (+5 % area, T70
  4.49 vs 4.80: 6 % faster); vs fmax_sk (~23.9k @ 5.34) it is -16 % area and 16 % faster. At T70 4.29 the front is
  22967 (+20 % on A2gr, 11 % faster than A2gr).
- **T* 5.3 by the loop** (not rerun): `--auto` excludes `src:glib12` (refine_axi.py AUTO), so a 5.3 loop could not
  reach g143g; 20143 @ 4.49 (automatic) already beats g143g for T* 5.3.
- Areas are synth-only (no placement); A2gr/fmax_sk areas are batch-12 ratio estimates, not rescored (rescored in 14.4c).

## 14.4c Hand designs at matched targets; the front
The 14.3/14.4 comparisons used A2gr at its 4.0-target score (4.00 ns, T70 4.80) and fmax_sk at 5.34, which is
fmax_sk's T70 **at the 4.0 target** (cyc_p70 1.334 = seed-1 p70 77985/58447 in AX logs/h4/fmax_sk/cycles.txt, the
score.sh metric; the "5.34 / 3.75 = 1.424" of 12.0 is wrong). Neither was scored at its own fmax, while our points
were. `runs14/r145_hand.sh` scores them at the asks our thresholds use (outputs /tmp/b14/hand; rows
`runs14/hand_flow.txt`, points `runs14/hand.txt`). A2gr: full score.sh (gate 12/12). fmax_sk: its RTL is a 13-file
dir that score.sh's flat mode cannot take (it copies 3 files), so STA only (arch/axi_dma/hand/sta.sh, the STA
score.sh runs; its gate is the logs/h4 matrix, 12/12).

| design | target | period_min | cyc_p70 | area um2 | T70 |
|---|---|---|---|---|---|
| A2gr | 4.40 / 4.00 | 4.00 | 1.199 | 19123 | 4.80 |
| A2gr | 3.65 | 3.63 | 1.199 | 19148 | 4.35 |
| A2gr | 3.30 | 3.29 | 1.199 | 19261 | 3.95 |
| A2gr | 3.00 / 2.75 | 3.22 / 3.21 (open) | 1.199 | 19380 / 19596 | 3.86 (fmax) |
| fmax_sk | 3.95 | 3.75 | 1.334 | 23978 | 5.00 |
| fmax_sk | 3.60 | 3.46 | 1.334 | 23983 | 4.62 |
| fmax_sk | 3.30 | 3.25 | 1.334 | 24012 | 4.34 |
| fmax_sk | 3.00 | 2.99 | 1.334 | 24087 | 3.99 (logs/h4 sta_def) |

**A2gr is flat at ~19.2k from T70 4.80 to 3.86**: its period has ~25 % headroom at 4.0 that costs no area.
Front over T* (ours = least-area gate-passing point in points.jsonl with T70 <= T*; T70 = period_min x cyc_p70):
| T* | ours | T70 | area | A2gr (least area meeting T*) | ours vs A2gr | fmax_sk | ours vs fmax_sk |
|---|---|---|---|---|---|---|---|
| 5.3 | gre192fa_4p05 | 4.93 | 20096 | 19123 @ 4.80 | +5.1 % | 23978 @ 5.00 | -16 % |
| 4.8 | gr07eebe_3p9 | 4.73 | 20102 | 19123 @ 4.80 | +5.1 % | 23983 @ 4.62 | -16 % |
| 4.4 | gr9ee96b_3p75 | 4.37 | 22958 | 19148 @ 4.35 | +20 % | 24012 @ 4.34 | -4 % |
| 4.0 | gre07530_3p4 | 3.93 | 30726 | 19261 @ 3.95 | +60 % | 24087 @ 3.99 | +28 % |
| 3.94 | gre07530_3p4 | 3.93 | 30726 | 19380 @ 3.86 | +59 % | (fmax 3.99: none) | - |
Plot: `runs14/front.svg` (`python3 front.py`; no matplotlib in the env, so SVG not PNG): A2gr dominates every
automatic point; fmax_sk is dominated by ours for T70 >= 4.34 and dominates ours below ~4.1.

**Why the cliff below ~4.3** (T* 4.0 loop points at ask 3.4, from points.jsonl): every area move that removes a
register at a channel costs period or cycles there (each added alone to g133f, period 3.40 at the 3.4 ask):
slot1:rd_data.axis 3.57 ns, slot1:rd_addr.ar 3.50, state:rd_addr.ar 3.61, state:wr_eng.aw 3.63, wr_sts.b=0 3.71,
wr_eng.desc=0 3.75; slot1:wr_eng.w keeps 3.40 but cycles 1.160 -> 1.200. The 2-slot buffers are what
lets the 3.4 ns point close, at ~7.7k um2 (30726 vs 22967). A2gr gets 3.29 ns at 19.3k with ~1.2 cycles/item: its
gap to us at the tight end is period per area, not cycles.
Not done in 14.4: the T* 4.8 run from the plain (g11d) start; A2gx at matched targets; 14.5 placement.

## 14.6 Batch 14 verdict
**Questions.** (1) At A2gr's throughput (T70 <= 4.80) the automatic flow reaches **20102 um2 (T70 4.73), +5.1 %
on A2gr** (19123), from 31737 at the start of the batch (-37 %); it is 16 % smaller than fmax_sk at a better T70.
(2) The front (14.4c) is within 5 % of A2gr's area only at T* >= 4.8; it is +20 % at 4.4 and +60 % at 4.0, where
fmax_sk also beats it (+28 %). A2gr dominates the whole automatic front; it reaches T70 3.86 at 19.4k, past our
best T70 (3.93, batch 13).
**Correction to batches 12-14.** "Faster than A2gr" (12.5: T70 4.56 vs 4.80; 13.6: 3.94; 14.3/14.4) compared our
fmax against A2gr at a 4.0 target. At its own fmax A2gr is 3.86, faster than every point we have, at 61 % of our
area at T70 ~3.9. Likewise fmax_sk is T70 3.99 at its fmax, not 5.34. Rule from here: a hand reference is scored
over the same target sweep as the candidates (r145_hand.sh), never quoted at one target.
**What paid at each threshold.**
- Loose (T* >= 4.4): channel realization moves: state:ar/aw (-6 %), slot1:rd_data.axis (-16 % at 5.3), pin gets at
  depth 0 (wr_eng.desc, wr_sts.b; with glib12 or the precompute), slot1:wr_eng.w at T* >= 4.8 only (+cycles). FIFO
  slots were 44 % of area (14.3c); most of the 37 % came from not building them.
- Speed fixes are kept at 4.8 too (no drop move won there); at 5.3 the loop dropped 13s/13c/10s (-4.5 %, 14.2).
- Tight (T* <= 4.0): nothing; every realization move that removes a slot puts its neighbour's logic on the worst
  path (14.4c). The slots are paying for period, which is what a register at the boundary does.
**Mechanics learned.** Score at the ask the threshold needs, and let the ask follow each candidate's own cycles
(14.4b: otherwise a -12 % point is rejected); drop moves after area moves; drops only fire once feasible, so a
loop stuck 0.1 % over T* (3.94) never tries them; `--auto` excludes src:glib12. Loan-time analysis caught an
unsound batch-13 test case and guards both from-state moves.
**What limits area now.** (a) At the loose end ~1k um2 to A2gr: the ent/sts/cmd slots (~5.4k, 14.3c) need a
conditional from-state put. (b) At the tight end, a realization move is chosen blind to timing at the port: it
removes a register without knowing whether the neighbour's path can take the extra logic, and without moving a cut
inside the neighbour to compensate. That is the case `docs/design/research/interface-realization.md` describes
(port arrival/required times; wire plus an internal cut). (c) A2gr's period per area (3.29 ns at 19.3k): not
attributed yet; garea works on our names, A2gr is hand RTL.
**Caveats.** Synth-only areas (no placement; 14.5 not run). STA times ports with a fixed 20 % input/output delay,
so pass-through ready paths at the pins (fmax_sk's skids-as-wires, our depth 0 on pins) are cheaper here than in an
SoC. fmax_sk is STA-only at the new targets.
**Next action** (batch 15, exploration.md §7): attribute A2gr's tight-end period/area against ours; realization
moves that read port timing and may add a cut in the neighbour; conditional from-state put; the two-module
experiment of interface-realization.md for generality.

# Batch 15: channel realization as a timing-aware move class (exploration.md §7 "Realization steps")

## 15.6 Batch 15 verdict
**Result.** The automatic flow now beats the hand design A2gr in area at every threshold where both meet it,
scored over the same target sweep (14.6 rule). Plot `runs15/front.svg` (`python3 runs15/front.py`):

| T* | batch 14 | batch 15 (loop best) | T70 | A2gr least area meeting T* | ours vs A2gr | fmax_sk |
|---|---|---|---|---|---|---|
| 4.8 | 20102 | **16048** (gr9f5a10_3p9, 3.82 ns) | 4.758 | 19123 @ 4.80 | -16 % | 23983 |
| 4.4 | 22958 | **18466** (3.61 ns) | 4.39 | 19148 @ 4.35 | -3.6 % | 24012 |
| 4.0 | 30726 | **18704** (3.24 ns) | 3.94 | 19261 @ 3.95 | -2.9 % | 24087 |
| 3.94 | 30726 (missed) | **18745** (grc420e3_3p2, 3.20 ns) | 3.894 | 19380 @ 3.86 | -3.3 % | none |
| 3.86 | none | 23162 (gr9ee96b at fmax, 15.0) | 3.77 | 19380 @ 3.86 | +19.5 % | none |

At T* 4.0 the batch cut area 39 % (30726 -> 18704). A2gr still reaches T70 3.86 at 19.4k; our only point
below 3.89 is 23162 @ 3.77 (15.0, not a loop result). Our fastest point is faster than A2gr's (3.77 vs 3.86).

**The gap after the moves** (garea `runs15/garea_grc420e3_3p2.txt` vs `garea_gre07530_3p4.txt`, synth um2):
FIFO slots+ptrs 15.8k -> 4.7k, state 14.3k -> 13.7k. The 15.0 split (realization ~6.1k, datapath ~5.7k over
A2gr) is now: realization ~ -5k under A2gr (no desc/aw/ar/b slots, 1 slot w/axis, sts from state; left:
rd_addr.cmd 1.6k and wr_eng.ent 1.5k slots, which 0c refuses or does not close), datapath/state unchanged at
~+5k over A2gr (32-bit beat hold regs rd 2.1k; left / in_left / left_cmp / out_left counters ~4.4k). State is 74 %
of the area now: the next lever is A2gr's datapath (split small-addend subtract, burst size registered a cycle
ahead, flags in place of counters).

**What the move class bought.** (1) `0c` conditional from-state put (15.2): wr_sts.sts kept in every loop
(-1.4k to -2k); rd_addr.cmd only at T* 4.8. (2) One table of realization moves read from per-end contracts and
emitter verdicts (15.3): kinds of one end exclusive, no per-kind tables in refine_axi.py. (3) Near-miss pairing
(15.1): moves whose port is off the worst paths and miss by < 0.25 ns are held and tried with the next move;
this is what made T* <= 4.0 work (state:ar + state:aw only fit together; slot1:wr_eng.w + b=0 only as a pair at
their own ask). 15.0 showed the tight-end "cliff" was flat-netlist synthesis variation, not port timing, so the
port-timing prediction was used to tell a move's own cost from variation; it is always optimistic
(+0.08..+0.27 ns, the STA report holds 40 paths) and was not made an IR attribute. (4) Loop fixes (15.5):
refused ends not re-offered, ask -0.05 retry on a period stall, stale tag dirs cleared.

**Generality (15.4, pc2 producer -> itm -> consumer, asap7).** The emitter's realizations work unchanged on a
second design; full rate needs put 1p/0s with a wire get (220 vs 357 cycles); depth 0 on a put is refused there
too; I/O delay only matters for `0c` on a pin. refine_axi itself was not run on pc2: its DESIGNS/EMITS, end
lists, AX score/eval scripts and gpaths/garea are axi_dma-specific; `realize_moves` is generic.

**Costs.** One T* loop is 36-60 iterations, ~3 iterations per 10-min chunk at tight T* (fresh evals ~3.5-7 min),
so 12-15 steps per loop. Synth-only areas (no placement); STA with a fixed 20 % I/O delay.

**Next** (batch 16): A2gr's datapath as lowering moves (split adder, registered burst precompute, counters ->
flags, drop 32-bit hold regs), then rerun T* 3.86-4.0; a generic driver so the loop runs on pc2 and the rungs.

## 15.0 The tight end, attributed
Inputs: ours gre07530_3p4 (30726 @ 3.39, T* 4.0 loop best), gr9ee96b (T* 4.4 best) rescored at 3.4-3.1, the
T* 4.0 loop's rejected candidates at ask 3.4; A2gr_3p30 (19261 @ 3.29). Script `runs15/r150.sh`; rows
`runs15/r150_flow.txt`; paths `runs15/gpaths_<tag>.txt` (40 paths); flops `runs15/*_flops.txt`.

**The cliff below T70 4.3 was not port timing.** Each realization move alone on g133f (closes 3.40 with
0.001 ns slack) missed 3.4, but no moved port is in the candidate's top 40 paths; the worst path is engine
arithmetic, often in another module:

| move (alone on g133f) | period | worst path in the candidate | moved port in top 40? |
|---|---|---|---|
| slot1:rd_data.axis | 3.57 (also 3.57 at asks 3.35, 3.30) | rd_addr addr -> issue_ar_q_ar_len 3.42; wr_eng addr -> left_cmp 3.49 | no |
| state:rd_addr.ar | 3.61 | wr_eng addr -> left_cmp 3.49 (3.24 in g133f; wr_eng is unchanged) | no |
| state:wr_eng.aw | 3.63 | wr_eng addr -> left_cmp 3.56 | no |
| depth:wr_sts.b=0 | 3.65 | wr_eng issue_aw_q_b -> left 3.53 | no |
| depth:wr_eng.desc=0, slot1:rd_addr.ar | 3.75 / 3.50 | wr_eng addr -> left_cmp (loop table) | not checked |

**All five moves together close at 3.30.** gr9ee96b = g133f + desc=0, b=0, slot1:rd_data.axis, state:ar,
state:aw: 3.39 @ 3.4 (23010, T70 3.995), **3.30 @ 3.3 (23066, T70 3.877)**, 3.21 open at 3.2/3.1
(23162, T70 3.77). So **T* 4.0 is met at 23010 (-25 % on 30726, +19 % on A2gr 19261) and T* 3.94, which the
loop never met, at 23066 (+19 % on A2gr 19380 @ 3.86)**; at fmax ours is T70 3.77 vs A2gr 3.86. The cost
the 14.4c loop saw was flat-netlist synthesis variation on an arithmetic path with no slack: deterministic for a
netlist, but +0.1-0.25 ns on unchanged logic when another module changes. Greedy one-move acceptance at a
fixed ask rejects every move; the T* 4.4 loop, run at a looser ask, kept them.

**Worst paths at 3.3-3.4, both designs: address/length arithmetic.** Ours: wr_eng left -> left (20-bit
decrement) 3.27, rd_addr/wr_eng addr carry 3.25, addr -> issue_*_q_len 3.24-3.29, desc.len pin -> cmd slot
out_cycles 3.12. A2gr (eng_paths): wr addr -> len_q 3.15, rd cq.mem -> out_left 2.99. A2gr's structure on the
same paths (rd_eng_top.v / wr_eng_top.v): `left - b_q` is split into a (MB+1)-bit subtract plus a conditional
decrement of the high part (rd_eng_top.v:72-76, "small-addend"); the burst size b_q, len_q and b_last are
computed one cycle ahead into registers (b_vld) and the AR/AW is presented from (addr, len_q) state;
left_nz is a flag. So A2gr's period margin is datapath (split adder, registered burst precompute), the same
paths ours sits on.

**Area gap at the tight end (ours gre07530 30606 synth / A2gr 19243 = +11.4k; flops 744 vs 454).** By
register (garea seq+comb, A2gr by flop name; approximate, comb is attributed by fanout cone):
- Realization ~6.1k: 2nd axis slot 1648, 2nd w slot 1327, ar 2 slots + ptrs 1599 (A2gr: from state), aw slot
  607 (from state), wr desc slot 1265 (A2gr: none), ent slot 1690 (A2gr: done_b, ~-0.6k); minus A2gr's
  2-entry rd cmd queue (cq 90 flops vs our 46, ~-1.4k). sts: equal (47 flops each).
- Datapath/state ~5.7k: 32-bit beat hold regs rd_data.rd + wr_eng.rd 2186; in_left/left_cmp counters and
  their cz precompute ~3.5k (A2gr keeps out_left + flags).
- Other ~0 (+-0.5k).
At gr9ee96b (23010) the realization moves above are taken except w (slot1 is cycles), so the remaining +3.8k
on A2gr is mostly the datapath/state part.

**Decision for the batch.** The tight end is not limited by realization timing; port timing (15.1) would
predict "no change" for every rejected move, which is right but does not by itself keep them. The levers are
(a) the evaluator: a move whose port is off the worst path and that misses by < ~0.25 ns should be retried
(combined with others, or at a tighter ask), not rejected; (b) A2gr's datapath (split adder, registered
burst precompute, fewer counters/hold regs), batch 16. Per the plan, 15.1 moves behind 15.2-15.4 and is
reframed: use port timing to tell a move's own cost from synthesis variation.

## 15.2 Conditional from-state put (`=0c`)

A put port at depth `=0c` has no slot: valid = the loading action's guard (without `room()`) and the `if` conditions
around its `load`, data = the item, ready = room. It extends `=0s` (14.3b) in three ways, all checked as a loan in
zuspec-synth `passes/loans.py` `put_from_state(blk, port, cond=True)`:
- the load may sit under `if`s; their tests (locals with one blocking definition expanded, `_expand`) must read
  only state, and the guard must wait for room exactly when it loads: `(D || port.room())` with D == !cond;
- valid/item may read another channel's `has`/`item` (a get) or `room` (a put) when no other action that can fire
  while valid holds pops/loads that channel;
- emission (from_core `_put0_pins`) refuses valid/data that read another port's input ready (a depth-0 or `1p`
  put's room may drop before the handshake): FW-E-EMIT-DEPTH.
Entry points: run_lower `port_states(spec, comp)` now returns `{port: "0s"|"0c"}`; task_design `states=` takes that
dict or a set (= `0s`); block attribute `fw_from_state_c` next to `fw_from_state`. Unit tests
tests/test_guarded_from_core.py `test_put_from_state_cond*` (23 pass with test_precompute.py).

Verdicts on the T* 4.8 point (runs15/verdicts152.txt):

| port | verdict |
|---|---|
| wr_sts.sts | accepted: `sts_valid = e.last & b_valid & ent_valid`, no `sts_ready` in it |
| rd_data.sts | loan accepted; emission refused while rd_data.axis is `1p` (valid reads axis_ready) |
| wr_eng.ent | refused: `start may change valid or the item while beat waits for room` |
| rd_addr.cmd (put side of rd_data.cmd) | accepted by the loan (not scored) |
| rd_data.axis, chan `o` | accepted by the loan (not scored) |

Scores (runs15/r152.sh; gr07eebe flags + the port; gate 12/12, held-out 64/64):

| tag | change | ask | area | period_min | T70 |
|---|---|---|---|---|---|
| gr07eebe_3p9 (14.4) | - | 3.9 | 20102 | 3.89 | 4.734 |
| gc152a_3p9 | + wr_sts.sts=0c | 3.9 | **18413** | 3.75 | **4.750** |
| gc152a_4p05 | + wr_sts.sts=0c | 4.05 | 18400 | 3.95 | 4.933 |
| gc152b_4p05 | + rd_data.sts=0c, axis 2-slot | 4.05 | 21640 | 3.75 | 4.925 |

At T* 4.8 the automatic flow is now **18413 um2, -8.4 % on gr07eebe and -3.7 % on A2gr (19123)**. Removing
rd_data.sts's slot is not worth giving up axis `1p` (+3.2k). Not yet in refine_axi.py as a move (15.3 builds all
buffer choices from one contract).

## 15.3a Channel realization as one move class in the loop

refine_axi.py: every buffer choice of a channel end (depth `0`, pin `1`, `1p`, `0s`, and new `0c` =
`cstate:<mod>.<port>`) is a row of `REAL` (option spelling, ends, class, trigger), generated by `realize_moves()`
and bounded per end by `CONTRACT` ("elastic" default / "fixed" / tuple of kinds). Legacy option names are kept,
so cached runs keep their tags: the T* 4.8 loop replays unchanged through it 20 (gr07eebe 20102). `0s` now applies
to any put whose action has a `pre:` on (was: ar/aw only); `0c` moves come from the 15.2 accepts
(`ACCEPT_0C`, refused wr_eng.ent / wr_eng.w not generated). Script runs15/r153a.sh, log runs15/loop153a_t4.8.txt.

| it | move | tag | area | T70 |
|---|---|---|---|---|
| 20 | slot1:rd_data.axis (old end) | gr07eebe | 20102 | 4.75 |
| 27 | cstate:wr_sts.sts | grc420e3_3p9 | 18565 | 4.746 |
| 34 | cstate:rd_data.sts | - | refused at emission (axis 1p) | - |
| 35 | cstate:rd_addr.cmd | grea46da_3p9 | **17263** | 4.758 |
| 42 | cstate:rd_data.axis | - | no-op (slot1:rd_data.axis overrides: `--depth` last wins) | - |
| 42' | (step 142: kinds of one end exclusive) | - | cstate:rd_data.axis no longer generated; replay to it 41 unchanged | - |
| 48 | -fix:13s | grc89ff0_3p9 | 16776 | 4.758 |
| 64 | -fix:13c | gr9f5a10_3p9 | **16048** | 4.758 |

All gate 12/12, held-out 64/64. **The loop alone now gives 17263 um2 at T* 4.8: -14 % on gr07eebe, -9.7 % on
A2gr (19123)**, past the hand-picked gc152a (18413). Step 142: loop at it 65 (MI raised to 80), **16048 @ T70 4.758 = -16 % on A2gr**; drops of
fixes 13s/13c now pay (guess, unchecked: the cstate puts made them redundant).
**Converged at it 80** (step 143, MI 110, loop rc 0; clean replay from runs15/points_pre153.jsonl, no NEED): its 65-80 give
no gain. +rate:wr_sts.* no gain; +shared:rd_data.cmd / wr_sts.ent and +cstate:rd_data.sts refused at emission;
+norate:rd_addr/rd_data/wr_eng 17109-17891; drops -compl:wr_eng.beat (15700 but 5.00 ns, misses T*), -pre:issue_aw/ar
(misses T*), -fix:13a (3.97, misses), -fix:11a 16113, -fix:10s 16048 (tie), -fix:9a 19334. **Final: gr9f5a10_3p9
16048 um2 @ T70 4.758 (period 3.82), -16 % on A2gr (19123).** Per-pair rate/shared/norate moves are still separate code (cycle structure, not a buffer kind).

## 15.3b Contracts and verdicts from the emitter

The 15.3a cached tables are gone from `refine_axi.py` (`CONTRACT`, `PUT_ACTION`, `ACCEPT_0C`).  The loop now
asks the emitter once per source + start fixes/bypass: `gform_emit.py ... --list-ends <file> eng wr` (~20 s,
cached in /tmp/b15/ends/<md5>.txt by `refine_axi.end_list()`) prints one `END <mod>.<port> <action> 0s:<verdict>
0c:<verdict>` line per put port and `CONTRACT <mod>.<port> <kind>` per annotated end.  Source: zuspec-synth
`guarded_to_task` now records on the run task `fw_put_action` ({port: loading action}) beside
`fw_from_state(_c)`, and `fw_contract` from an IR `Annotation(type_qname="fw_contract", values={"kind":
"fixed"|"elastic"|"0,1p"})` on the port's api endpoint (no annotation = elastic).  Ends of a bypassed instance
(rd_cmd_chan.o, wr_sts_chan.o) are dropped (not in the channel topology).  The emitter gives the same 8 puts /
6 accepted 0c ends as the 15.2 probe (runs15/verdicts152.txt).

Try order: the loop is first-improvement, so the order of moves within a class decides the trajectory.  With
sorted ends the replay diverged at it 27 (cstate:rd_addr.cmd tried before cstate:wr_sts.sts).  The 15.3a order
is kept as a policy tuple (`TRY_ORDER`, `PRE_ORDER`; ends not in it follow, sorted); it orders, it does not
decide acceptance.  An order by payoff (slot bits saved) is the open fix.  Check: clean replay of r153a.sh
(points.jsonl restored from runs15/points_pre153.jsonl) gives the same 80 `it` lines as
runs15/loop153a_t4.8.txt, no NEED.  Not yet done: a source spelling for the contract (fe-sv does not map SV
attributes onto api endpoints); tests: zuspec-synth test_guarded_to_task.py::test_put_action_and_contract.

## 15.4 The move class on a small two-module design (pc2) and on pins

Design `pc2` (runs15/pc2/src): `prod` (cmd pin -> n items base+i*step) -> one rv_if channel `itm` -> `cons`
(rotate-xor accumulate, result pin `res`). Same G-form style and emitter entry (`emit_module_top`, `run_port_depth`)
as axi_dma, no code change. Script runs15/pc2/r154.sh `[pdk ps io_pct "variants"]` (emit ~1 s, sv2v, rung F2 at
asap7, ~2 s each); qor in runs15/pc2/<v>_asap7_800_io<pct>.json. Function: runs15/pc2/tb.v (iverilog, 40 cmds,
random valid/ready stalls): every variant prints the same 40 results (md5 f2942d4d).
`--list-ends`-style verdicts (emit.py 3rd arg): prod.o put action `emit`, 0s and 0c accepted; cons.res (pin put)
0s refused ("load in take is under a condition"), 0c accepted. No contract annotation -> elastic.

| variant | depth spelling | area um2 | FF | min period ps | cycles (tb) | cyc x period (ns) |
|---|---|---|---|---|---|---|
| base (1 slot each side) | (default) = `prod.o=1`, `cons.i=1`, `prod.cmd=1`, `cons.res=1` | 264 | 300 | 886 | 357 | 316 |
| 2-slot put | `prod.o=2` | 291 | 335 | 880 | 357 | 314 |
| full-rate 1-slot put | `prod.o=1p` | 264 | 300 | 901 | 357 | 322 |
| get wire | `cons.i=0` | 241 | 265 | 884 | 357 | 316 |
| put from state | `prod.o=0s` (= `0c` here) | 240 | 265 | 871 | 357 | 311 |
| 1p put + get wire | `prod.o=1p;cons.i=0` | 241 | 265 | 891 | 220 | 196 |
| from-state put + get wire (no slot, no cut) | `prod.o=0s;cons.i=0` | 217 | 230 | 937 | 220 | 206 |
| cmd pin wire | `prod.cmd=0` | 221 | 226 | 896 | 357 | 320 |
| res pin cond. from state | `cons.res=0c` | 265 | 258 | 973 | 364 | 354 |
| refused | `prod.o=0`, `cons.res=0` | FW-E-EMIT-DEPTH "only a get std pin port has no buffer" | | | | |

- The kinds behave as on axi_dma: a slot costs ~23 um2 / 35 FF; removing both ends of the channel (0s + get wire)
  saves 47 um2 (18 %) and costs +66 ps (the itm path is now prod state -> cons adder, no register cut); 1p + get
  wire keeps the cut and is the T70-best (196 ns). Default 1-slot channels run at half rate here (357 vs 220
  cycles): only "put 1p/0s + get wire" reaches full rate, matching the axi pair finding (14.3).
- Pins, I/O delay (clk_io_pct 0 / 0.2 / 0.4 of 800 ps): WNS base -86/-86/-86, cmd wire -96/-96/-96, res 0c
  -173/-173/-294, get wire -84/-84/-84. Only `cons.res=0c` is I/O-sensitive (its output is built from state by
  logic, so the output delay adds to it); cmd wire is not (c_ready = !busy, data straight into registers).
  Note: rung F2 `min_period_ps` (report_clock_min_period) ignores I/O paths; use WNS for pin moves.
- What in refine_axi.py is axi-specific (the loop itself was not run on pc2): DESIGNS/DZ (src dir, plain run,
  tag prefix), EMITS (`p.eng-emit`/`p.wr-emit` run-dir layout, used by topo), end_list (calls gform_emit with
  cfgs `eng wr`), evals via AX score.sh/heldout.sh/refine_axi_eval.sh, gpaths/garea on AX score dirs, PAIRS
  (set from axi rate_moves). realize_moves / REAL rows / TRY_ORDER themselves are generic given topo + end_list.
  To run on pc2: a DESIGNS entry with an emit command and a score command (rung F2) in place of gform_emit/score.sh.

## 15.1 Near-miss pairing; T* 4.0 and 4.4 loops

Mechanism (refine_axi.py `--near`; `keep_near`, `port_paths`, `on_paths`): a move that misses T* by a little
and whose port is not on the worst paths of its own score is not dropped but held as "near"; it is tried again
with the next accepted move (or paired with another near move: `pair a + b`), since another cut can bring the
worst path below it. zuspec-synth refine_options honours `c["opts_kept"]`. Replay without `--near` is unchanged
(T* 4.8 vs runs15/loop153a_t4.8.txt). Driver runs15/r151.sh (`TS=<T*>`), logs runs15/loop151_t4.0.txt,
runs15/loop151_t4.4.txt.

Near events (pred = period predicted from the port's paths, err = actual - pred):

| T* | move | miss ns | pred | err | outcome |
|---|---|---|---|---|---|
| 4.0 | state:rd_addr.ar | 0.21 | 3.40 | +0.21 | paired with state:wr_eng.aw -> accepted 28459 |
| 4.0 | state:wr_eng.aw | 0.23 | 3.40 | +0.23 | (same pair) |
| 4.0 | slot1:wr_eng.w | 0.11 | 3.34 | +0.12 | held; later accepted at own ask 3.25 -> 18704 |
| 4.4 | depth:wr_sts.b=0 | 0.16 | 3.75 | +0.16 | accepted later (it 10, 27252) |
| 4.4 | cstate:rd_addr.cmd | 0.17 | 3.50 | +0.27 | never fit |
| 4.4 | cstate:rd_addr.cmd | 0.09 | 3.61 | +0.08 | never fit (3.69 / 17139) |

The path-based prediction is always optimistic (+0.08 .. +0.27 ns): removing a buffer moves logic onto paths that
the old report did not list (STA report holds 40 paths). Port timing as an IR attribute was not done.

| run | best | area | period | T70 | path |
|---|---|---|---|---|---|
| 15.0 front (gr9ee96b) | | 23010 | | 4.0 | |
| A2gr_3p30 (hand) | | 19261 | 3.29 | | |
| T* 4.0 (36 it) | it 17 slot1:wr_eng.w at own ask 3.25 | 18704 | 3.24 | 3.94 (cyc_p70 1.217) | pair state:ar+aw 28459 -> desc=0 27184 -> b=0 26603 -> slot1:rd_data.axis 23043 -> cstate:wr_sts.sts 21640 -> slot1:wr_eng.w 18704 |
| T* 4.4 (60 it) | it 42 -fix:13a | 18466 | 3.61 | 4.39 | desc=0 29439 -> state:ar 27697 -> b=0 27252 -> state:aw 26548 -> slot1:wr_eng.w 23655 -> slot1:rd_data.axis 20172 -> cstate:wr_sts.sts 18575 -> -fix:13a 18466 |

- At T* 4.0 the loop now beats the 15.0 front by 19 % (23010 -> 18704) and A2gr by 3 % in area at a slightly
  faster period (3.24 vs 3.29). At T* 4.4 it reaches 18466 (A2gr -4 %). Pairing mattered at T* 4.0: the two
  from-state address issues only fit together.
- Rejected late: cstate:rd_addr.cmd (3.76/17466 at 4.0; 3.69/17139 at 4.4), drop fix:13c (port on worst paths).
- 15.5 candidates: shared:rd_data.cmd, shared:wr_sts.ent and cstate:rd_data.sts come back "check" (no verdict)
  every iteration and are re-listed each time; a timeout-killed fresh eval leaves a tag dir without a FLOW row
  and the driver loops "tag exists" + HELDOUT forever (should detect it and rerun); at T* 4.4 a chunk of 10 min
  fits ~1 fresh eval (NEED ~7 min), so the loop took ~10 steps.

## 15.5 Loop fixes and the T* 3.94 loop

Four fixes, all behind `refine_axi.py --f155` (`F155=1` in runs14/cyc141b.sh); without the flag the 15.1 loop
replays byte-identical (notes state 15.5).
- Refused end: a move the emitter refuses (only option new vs best) goes to REFUSED_MOVES and is never offered
  again (shared:rd_data.cmd, shared:wr_sts.ent, cstate:rd_data.sts were re-tried after every new best).
- Drop at same cost: labelled "no gain (droppable)" but not kept. Keeping it (1 % band, then 0.5 %) lost the
  -fix:13s win or re-offered every move on the new set (~10 fresh evals) for no gain.
- Period stall: a move that misses T* with period - ask in (0, 0.10] and less area than best is rescored at
  ask - 0.05.
- Stale tag: cyc141b.sh removes a tag dir with no FLOW row (timeout-killed eval) before a fresh eval.

T* 4.8 check: 67 it instead of 80, same 15 kept moves, same best -fix:13c 16048 @ 3.82
(runs15/loop155_t4.8_f155.txt).

T* 3.94 (F155=1, near pairing, MI=60; runs15/r151.sh, log runs15/loop155_t3.94.txt): converged at it 44.

| it | kept | period | T70 | area |
|---|---|---|---|---|
| 4 | +pre:rd_addr.issue_ar (meets T*) | 3.40 | 3.94 | 31056 |
| 13 | +cstate:wr_sts.sts | 3.37 | 3.91 | 29177 |
| 16 | near pair state:rd_addr.ar + depth:wr_eng.desc=0 | 3.35 | 3.86 | 26059 |
| 18 | +state:wr_eng.aw | 3.34 | 3.91 | 25378 |
| 21 | +slot1:rd_data.axis | 3.35 | 3.93 | 21777 |
| 24 | near pair slot1:wr_eng.w + depth:wr_sts.b=0, own ask 3.20 | 3.20 | 3.89 | 18745 |

- Best 18745 @ 3.20 (T70 3.89, cyc_p70 1.217): 2.7 % below A2gr_3p30 (19261 @ 3.29) at a faster period, and
  level with the T* 4.0 result (18704 @ 3.24) at a tighter T*.
- Stall retry fired once (it 23, depth:wr_sts.b=0 3.40/21640, retry at 3.30 still 3.40); the move then closed
  at it 24 inside a near pair. Closest later miss cstate:rd_addr.cmd 3.76/17474 (too far for the retry).
- it 25-44 found nothing: rate/norate, pre:wr_eng.beat (3.41/18897), drops of each fix (-fix:13c 3.36/18176
  misses: port on worst paths; -fix:10s same 18745, droppable).
- Cost: ~3 it per 10-min chunk at this T* (mostly fresh evals); 44 it took ~15 chunks.
