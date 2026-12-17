# Synthesis estimates, a shareable characterization database, and architecture refinement

Status: design note, 2026-12-15. Draws together the phase 2b and 3 results of
the implementation-option exploration (`explore/results/phase2b.md`,
`explore/results/phase3.md`), a prior-art survey
(`docs/design/research/reports/Operator chain characterization prior art.md`)
and a discussion of what to do with characterization data. Related:
`characterization.md` (repo root, local planning note), `process-synthesis.md`,
`synthesis-tool-issues.md`.

**Recommendation in one paragraph.** The next step is not a more accurate
estimator: it is a **refinement loop** that takes an initial architecture in
Zuspec IR, places registers with the estimate we already have, synthesises,
reads back the real per-stage timing, and moves registers, adds stages or folds
where synthesis disagrees. Phase 3 shows the current estimate is good enough to
*start* that loop (it balances stages and beats a fixed cut rule) but not good
enough to *trust* without it (it misses the operator after a pipelined block and
ranks poorly within a stage count). Measured feedback fixes both, and the loop
is cheap (F2 ~3.5 s). The layered estimator and the published database described
below are what make the loop cheaper and more accurate over time; build them as
the loop needs them, not before.

## 1. What we learned

### 1.1 Synthesis rebuilds logic between registers; registers survive

- In the 144-config multiplier space (phase 2b) only the number and placement
  of pipeline stages moved results a lot: about 4x in delay and 2x in area.
  The single-cycle choices (partial products, reduction tree, final adder)
  moved them 2-10 %, the same size as known tool effects (pin choice by signal
  name, full-adder extraction, mapping noise; `synthesis-tool-issues.md`).
- yosys/ABC treat the logic between two registers as one function and rebuild
  it. With retiming off, they do not move registers. So **width (folding) and
  register placement are ours to decide; operator micro-architecture mostly is
  not.**
- Netlists are nearly independent of the clock period: 140/144 asap7 configs
  gave identical netlists across 200-1250 ps; on sky130 92/144, area moved
  <= 0.9 %. Upstream ORFS has since declared its synthesis clock-agnostic
  (commit b9ce1ad, 2026-09; `ABC_CLOCK_PERIOD_IN_PS` deprecated). One
  measurement per structure is enough, as long as the ABC target is not loose
  (phase 3.2 spot-check: `-D 1000`).

### 1.2 How good the estimates are today (phase 3)

| Estimate | Result |
|---|---|
| F1 (generic yosys, AIG depth) as period ranker | rho 0.93-0.94 on 144 configs; area after a 3-parameter per-node fit rho 0.99; ~2 s per run, only 1.4-2.1x cheaper than F2 |
| Operator tables re-measured through the F2 flow | mean stage error 40 % -> 26 % (sky130), 77 % -> 18 % (asap7) against the old isolated-operator models |
| Gate-level stage model + fan-out term | rho 0.84 / 0.86 across stage counts; within one stage count 0.45-0.83 (sky130), down to -0.06 (asap7) |
| Model-placed cuts vs the fixed rule | asap7: better in 68/104 pairs (median +6.2 %), fastest multipliers on both nodes (-19/-20 %); sky130: better at 1-2 stages, 1-4 % worse at 3-5 |
| Folded 32-bit MAC | area falls with fold factor as expected; period is wrong: set by the accumulate add and shift that follow the multiplier, which the stage model does not count |
| Early "nothing meets P" stop | safe only with a >= 30 % margin |

Reading: the estimate is **good enough to balance stages and to choose a
starting point**, and **not good enough to rank close alternatives or to
decide alone**. Its worst failures are structural (an operator outside the
modelled block, fan-out, a fused add), not small numeric errors, and each was
found by looking at a synthesised critical path.

### 1.3 Prior art (summary of the survey)

- Every tool with public documentation (XLS, Vitis HLS, Bambu, LegUp, CIRCT)
  characterizes operators alone, adds delays along a chain, and covers the
  error with a margin (Vitis: 27 % of the period). XLS's own asap7 multiplier
  fits miss their sample points by up to 46 %.
- **ISDC** (Ye et al., 2024; open source in XLS `xls/fdo/`) is the one
  documented step beyond: it synthesises register-bounded cones of the current
  schedule with yosys + OpenSTA on sky130, writes the measured delays into a
  pairwise table and reschedules. 28.5 % fewer registers on 17 designs, at
  ~41x scheduling time. It has no cache, only ever lowers an estimate, and
  its algorithm does not depend on XLS IR.
- **No published work caches synthesized-cone timing by structural hash**,
  explores fold factors on an open ASIC flow, or models arrival-time overlap
  for standard cells. Those are open.
- Learned models: the best data-efficient ASIC result (RTL-Timer, 2024) uses
  gradient-boosted trees on per-register-bit arrival labels, ~12 % error from
  21 designs, better than a GNN on the same data.
- XLS pipelining objective worth copying: minimum period first, then fewest
  pipeline-register bits (SDC formulation).

## 2. The layered estimator

Each layer falls back to the one below; each answer carries its source and an
uncertainty, so a caller can decide when to spend a synthesis run.

| Layer | What | Status | Prior art says |
|---|---|---|---|
| 1. Operator tables | delay/area per operator and width, measured through the F2 flow | done in phase 3.2 (`charact` target `orfs`, `proc/models/*-tt-f2.json`, uncommitted) | borrow XLS's cross-validated fits, constant/identical-operand specialisations, multi-flop load |
| 2. Fused patterns + fan-out | a short list of patterns synthesis merges (multiply-accumulate, add-compare, partial-product accumulate, multi-operand add) plus one fan-out term per node | patterns measured (`mac`, `addult`, `pp4`, `pp8`); fan-out fitted (171 ps vs 7 ps per doubling, sky130 vs asap7) | prefer named fused patterns over generic pairwise terms: pairwise terms break on add trees and on chains split by a mux |
| 3. Per-bit arrival | arrival time per output bit, for ripple-mapped adds and cuts inside an operator | not started | no validated model exists; read per-bit arrival from OpenSTA on cached cones rather than modelling it |
| 4. Cone cache | register-to-register cones synthesised on demand, keyed by canonical structure | not started | ISDC without the cache; let a measurement replace the estimate in both directions (ours can be optimistic by up to 58 %) |
| 5. Learned correction | gradient-boosted trees correcting layers 1-2, trained on cache entries with per-bit labels | not started | use to rank and correct, not to accept a schedule; expect 12-18 % error |

## 3. A shareable characterization database

### 3.1 What can be published, and what stays local

| Content | Public (open PDKs) | Why not all of it |
|---|---|---|
| Operator tables, fused patterns, fan-out terms | yes, the core | - |
| Noise bands, flow fingerprint, provenance of each entry | yes | - |
| Cones from open designs | yes, a seed set | - |
| Cones from user designs | no | they describe proprietary structure |
| Learned correction model | yes, trained on public data only | a model trained on private cones can leak them |
| Commercial PDKs | never | same format, private database only |

### 3.2 Augmentation is required, not optional

The cone cache (layer 4) only fills from the designs a user runs, so every
user extends the database. Other cases:
1. Different flow settings (yosys version, ABC script, `ADDER_MAP_FILE`):
   a different database, never a correction to ours.
2. New operator kinds: custom functions, memories, hard macros, vendor IP.
3. Calibration from better tools (placed, routed, commercial results).
4. Private PDKs and corners.

### 3.3 Layering

Lookup goes from most specific to least: **session -> project -> organisation
-> published base**; the first layer with an entry under the same key wins.
Entries from different flow fingerprints never mix. Each layer is a separately
shippable SQLite file plus model JSON; the published base is read-only and
versioned. The explore DB already keys evaluations by `rtl_sha256`,
`fidelity`, `platform`, `liberty_sha256` and a flow hash; the published
database is a cleaned export of it with a stable public format.

### 3.4 Get these right early

- **Stable keys.** Version the canonical-structure hash and put the version in
  the key, or every zuspec-synth release invalidates every cached cone.
- **Every estimate carries uncertainty and a source** (measured cone k = 3,
  fused pattern, operator fallback, older flow with a widened band).
  Graceful degradation matters more than coverage.
- **Private by default.** Nothing moves from a local layer to a shared one
  without an explicit export. A hash-plus-result export shares timings without
  structure (but cannot train layer 5); contributions of open designs include
  structure.
- **Self-check.** The published base ships reference designs and the flow
  fingerprint; if a user's run of them falls outside the noise band, their
  flow differs and the base is not trustworthy for them.
- **Licensing.** sky130 Apache-2.0, asap7 BSD-3; measured timing should be
  publishable; check before the first release.
- **Distribution.** One package per PDK and flow release (ivpm/PyPI or a
  release asset).

Open: who contributes beyond our projects (decides whether there is an
upstream path or only local layers); operator kinds open-ended (IR op plus a
user namespace; recommended) or limited to Zuspec IR's.

## 4. When to do this: refinement first

### 4.1 What "good enough" means for us

The goal is to **insert registers and pipeline behaviour around an initial
architecture with confidence, then refine it**. That needs:
- a starting estimate that puts cuts roughly where they belong (have it);
- a way to find out quickly and reliably where it is wrong (synthesis: F2 at
  ~3.5 s gives per-stage slack and the critical path);
- a way to act on that: move a cut, add a stage, fold or unfold, include the
  next operator in the block (the macN fix).

Accuracy then shows up as **how many synthesis iterations a decision takes**,
not as a correlation figure. An estimate that is 20 % off but converges in two
or three F2 runs is good enough; a perfect estimator is not needed.

### 4.2 The refinement loop

1. Start from an initial architecture in Zuspec IR (hand-written or from
   intent), with a throughput/latency target.
2. Place registers with layers 1-2 (`proc` already has `DelayEngine.place`,
   `timing.py` arrival times and a scheduler under `proc/sched/`); objective as
   in XLS: minimum period, then fewest register bits.
3. Emit RTL, run F2, read per-stage worst slack and the critical path from
   OpenSTA.
4. **Map the critical path back to IR operations** (register and signal names
   that survive synthesis; see `research/readable-generated-rtl.md`).
5. Record the measured stage delay against the IR cone (the first, minimal
   form of the layer 4 cache, in the explore DB), replacing the estimate in
   both directions.
6. Transform: move the cut, add a stage, fold or unfold, or move an operator
   across a boundary; re-place with the corrected delays; repeat until the
   target is met or no move helps.
7. Record iterations used, so we can see when the estimator, not the loop,
   becomes the bottleneck.

Retiming stays off throughout: the loop, not ABC, decides where registers go.

What batch 9 (2026-12-16) showed about step 6: on datapaths (mulNc, macN) the
moves are cut moves and the model placement is usually already optimal; on a
control-heavy block (G-form axi_dma) the worst path was a *lowering artifact*
(reset-state mux on every state read), so the move set must include
lowering/emit options (`LowerOptions` fixes, operator rewrites such as
sub-over-select), not only cuts. Handshake controller changes (`none`,
`credit`) are moves only for a fixed-rate pipelined loop that the handshake
classifier labels static; on axi_dma no channel is, and its handshake nets have
~2.3 ns of slack. Results: `explore/results/phase4.md` 9.1-9.5.

Batch 10 (2026-12-16) added the other half: area attribution by G-form name
(per register, combinational cells split over their forward cone) names the
area moves, and loop v1 treats lowering options as moves with triggers read
from the worst path and that attribution (`refine_options`). Its keep rule
lets an area move through when the worst path is the same registers even if
the period moved (placement variance ~1 ns seen). On axi_dma it chose five
options by itself, 6.46 ns/36.5k um2 -> 4.74/28.6k, past the hand SV of the
same G-form, without changing the architecture. Results: phase4.md 10.0-10.5.

Batch 12 (2026-12-17) changed the objective and added two kinds of move. The
loop now minimizes **time per item** (T70 = period x cycles per item at the
70th percentile), not the period: on axi_dma the period was already near the
hand designs while cycles per item were 1.68 vs 1.20. (a) **Full-rate
channels** are a lowering choice: a channel can be lowered as one shared
2-entry buffer (put side depth 2, get side depth 0), which moves one item per
clock; the loop picks it per stream (`rate:all`, then drops pairs for area),
taking cycles 1.68 -> 1.16. (b) The remaining period gap was **20-bit
arithmetic in one action** (burst size, then three adders on it; a status
length computed as a subtract). The fix registers the burst size one cycle
earlier in its own action (overlapping the previous burst, so no cycle cost)
and keeps the status length as a counter: 4.40 -> 3.94 ns and less area. It is
a *source* rewrite here (a variant of the G-form source the loop can choose),
not yet a lowering move; as a lowering move it is "retime an action-local
expression into a state register computed by an earlier action", legal in
G-form because the action has no declared rate. Result: T70 4.56 ns vs 4.80
(A2gr at a 4.0 ns target; at its own fmax A2gr is 3.86, see batch 14) and 5.34 (fmax_sk), at +55 % / +24 %
area. Results: phase4.md 12.0-12.5.

Batch 13 (2026-12-17) scored at the design's real fmax (target 2.5 ns) and
turned the period techniques of the fastest hand design (A2gx) and the
batch-12 source fix into **lowering moves** the loop picks from worst-path
names: chunked down counters with zero-flag registers (13c; 13s for counters
whose high part is decremented after a range split), range-split adders with
zero-test sharing (13a), **precompute** (retime an action's state-only locals
into registers filled by a new earlier action, which overlaps the previous
burst), and a **complement counter** (`c - s` held as its own register while
`c` is constant). An fmax objective needs the speed-first move order: the
default order (area prunes retried after every keep) hit max_iter one move
short. Result without any source edit: T70 4.56 -> 3.94 ns (period 3.40,
+6.9 % area), within 2.6 % of the hand source fix; A2gx stays 2.1x faster at
2.1x the area through 2-slot channels everywhere and a different datapath
architecture, neither of which is on our critical paths. Results: phase4.md
13.0-13.6.

Batch 14 (2026-12-17) changed the objective again, to what is usually wanted:
the **least area that meets a throughput threshold** T* on T70, and the
area/T70 front across thresholds. While a point misses T* the loop reduces T70;
once it meets T* only area counts. Each point is synthesized at the period its
threshold asks for (T* / its own cycles per item), not at the fastest period,
so synthesis does not spend area on period the threshold does not need; the
asked period follows each candidate's cycles, or a move that trades a cycle
for area is wrongly rejected. The loop can now drop options (speed fixes that a
looser threshold does not need) as well as add them. The area came from **how
channels are realized**: a 1-slot buffer instead of the shared 2-slot one, a
put driven straight from registers (guarded by a loan-time check that the
value holds until accepted), a pin read in place at depth 0. FIFO slots had
been 44 % of area. Result at A2gr's throughput: 20.1k um2, +5 % on A2gr and
-37 % on the batch start. Below T70 ~4.3 every such move puts the neighbour's
logic on the worst path and is rejected, so area jumps +34 %; a realization
move needs the timing at its port and the option of a compensating cut
(`research/interface-realization.md`). Scoring the hand designs over the same
targets showed A2gr dominates the whole automatic front (flat ~19.2k down to
T70 3.86): the batch-12 and -13 statements above that the loop is faster than
A2gr compared our fmax with A2gr at a 4.0 ns target and do not hold. Hand
references are now scored over the same target sweep. Results: phase4.md
14.0-14.6.

### 4.3 Order of work

| When | What | Why then |
|---|---|---|
| Now | Refinement loop (4.2) on 2-3 designs (mulN, the folded MAC, one control-heavy block) with layers 1-2 and the minimal cone record; fix the known miss (count the operator after a pipelined block) | delivers the actual goal; feedback covers the estimator's structural misses |
| Now, small | Area estimate per config (FF count with a per-node weight, as F1 showed) | phase 3: without it, model ranking cannot recover the period/area front |
| When iterations per decision or the number of designs grows | Layer 4 proper: canonical cone hash, cache across designs, ISDC-style cone extraction | the loop is then dominated by repeat syntheses |
| When the loop works on >= 3 designs and the flow fingerprint is stable | Publish the base database for sky130hd and asap7 (section 3) | publishing earlier freezes a format we are still learning |
| Later | Layer 3 (per-bit arrival from cached cones), layer 5 (learned correction) | need cache volume; prior art says modest gains |

### 4.4 What this changes in the exploration plan

The plan's phase 4 ("structural options as an option tree", exhaustive or
searched) assumed many alternatives evaluated in parallel. The evidence
favours **refining one architecture with synthesis feedback**: alternatives
inside a stage are mostly erased by synthesis, while register and width
decisions are cheap to check and correct one at a time. Proposal: make the next
batch "architecture refinement from synthesis feedback" (section 4.2-4.3), and
keep the option tree for choices synthesis cannot undo (fold factor, memory
vs registers, sharing).

## 5. G-form as the source: why the loop can beat hand design

G-form (fw-verilog-axi `docs/elastic-rtl-logical-style.md`) captures guarded
actions over elastic (ready/valid) channels, with the same module footprint as
the implementation, and leaves cycleization open: an action without a declared
rate may take any number of cycles. That makes it the right input for the loop:

- **The legal moves are explicit.** Anything that keeps channel semantics and
  declared rates is allowed: cut an action's body into stages, buffer a
  channel, fold a wide action over several cycles, collapse a handshake to
  fixed latency where rates allow. The loop changes the architecture freely
  inside those bounds, and only inside them.
- **Correctness is checked, not trusted.** Each step is a transformation with
  a per-module equivalence check against the logical model (the style's one
  hard constraint keeps formal per-module; `proc` has `equiv`/`seqequiv`/
  `miter`). A hand designer re-verifies by simulation after each change.
- **Iterations are cheap.** A hand designer closes timing in a few iterations
  and then freezes the RTL; the loop can take tens of 3.5 s F2 runs per
  decision and revisit every stage, on every node.
- **Estimates only need to start the loop.** Where they are wrong (the macN
  accumulate, fan-out, a fused add), synthesis says so, and the loop moves the
  architecture rather than the estimate having to be right.

Where hand design still wins, and what to watch:
- **Algorithmic restructuring** is not a register move, and only some of it
  survives synthesis. Rewrites *inside* one cycle (Booth, Wallace vs Dadda,
  prefix-adder type) were a dead end in phase 2b: ABC rebuilds them, and
  hand-built gate structure that does survive is usually worse (phase 3.3:
  gate-level ripple RTL 14.9 ns vs 5.8-6.3 ns for `+`). Inside a cycle, write
  operators in the form yosys recognises (`+`, `*`, one sum-of-products
  expression for `alumacc`/`$macc`) and let the tools choose. Rewrites that
  **change what is held in registers or computed per cycle** do survive,
  because ABC never moves or re-encodes state: carry-save (redundant)
  accumulators, sharing and unsharing, reassociating a sum across cycles,
  changing word width or precision. Offer only that second kind to the loop,
  as named rewrite patterns. First test: a carry-save accumulator for the
  folded MAC, whose critical path (phase 3.6) is the 64-bit accumulate add.
- **Elastic overhead.** Handshakes cost area and timing (long ready chains).
  The loop must reach fixed-latency, handshake-free stages where declared
  rates allow (`process-synthesis.md` §5.5 controller choice), or hand RTL
  keeps an edge on datapaths.
- **Control is often the critical path** (guards, conflict priority, the
  axi_dma inversion). No operator table covers it; the loop sees it only
  through synthesis, so mapping the critical path back to guards and actions
  matters as much as to datapath operators.
- **Convergence.** Moving a cut moves the critical path; use a monotone
  strategy (fix the worst stage, never undo a measured improvement) and stop
  within the noise band (2-8 % at F2).
- **F2 has no wires.** Confirm finalists at F3, as the exploration rules
  already say.

**The claim is testable.** fw-verilog-axi's T1 designs have upstream hand RTL
for the same function (e.g. axi_dma). Benchmark: G-form source, refined by the
loop, against the upstream RTL, on sky130hd and asap7, at F3: period, area,
and iterations used. The commercial-tool reference suite (`reference-suite.md`)
gives a second check.

**Dependency.** There is no G-form front end to Zuspec IR yet
(`docs/gform-lowering-plan.md` in fw-verilog-axi is on hold). G-form is a view
of `run()`, and run() lowering P0-P5 is done here (`run-lowering-plan.md`), so
the path exists. Until it lands, build and test the loop on `run()`-lowered
designs and generators, so the loop is ready when G-form arrives.

## 6. Open questions

- What does the loop need from the IR to map a critical path back to
  operations reliably, and what does synthesis rename?
- Which transformations come first: cut moves and stage insertion (exist in
  part in `proc`), folding (planned, not end to end: phase 3.4b)?
- How does the loop handle control logic (handshakes, state), which no
  operator table covers and which caused the axi_dma inversion?
- Stopping rule: when is a stage "close enough" given the noise band
  (2-8 % at F2 per phase 0)?
