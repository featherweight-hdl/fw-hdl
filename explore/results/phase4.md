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
| fmax_sk (upstream, hand-tuned) | 5.34 | 23978 | -4 % / -34 % | hand |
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
