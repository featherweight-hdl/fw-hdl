# Lowering `run()` to RTL in the canonical path

Plan, 2026-11-29. A first slice under `process-synthesis.md` (single
process, as-written engine), ahead of its S0.

## User benefit

A consumer project writes its design as process code in `task run()`:
loops, `get`/`put` on crossings and API ports, `tick(this)` where it wants
a cycle boundary. fe-sv lowers it to RTL that matches the class model
edge for edge, with no rewrite into `step()`/`comb()`. One `run()` source
can give several shapes later, through annotations rather than edits.
fw-des and fw-picorv32 are the first two consumers; the skill and spec
say plainly that `run()` lowers.

## §0 Status

- 2026-11-29: draft from a sizing pass (code reading plus one scratch
  experiment). Owner: the end goal is that consumer projects see that they
  can implement in `run()` and get RTL. Nothing in code yet.
- ~~Open for the owner: §3 decisions D1-D3.~~ Decided 2026-11-29 (owner,
  via the fw-des Q2 brief): D1 the fallback, D2 and D3 as proposed (§3).
- 2026-11-29: P1 done (consumer: fw-des ppa-plan Q1). Package functions
  and `localparam` tables called from `step()`/`comb()` now lower too
  (`DataTypeComponent.proc_funcs`/`proc_consts`; be-sv `proc_emit`).
  fw-des `syn/results-q1.md` has the QoR.
- 2026-11-29: **P0-min, P2, P3 done** (consumer: fw-des ppa-plan Q2). A
  `run()` within the D1 subset lowers into its component's module, edge for
  edge with rt-sv (§8). Uncommitted in zuspec-ir-core, zuspec-fe-sv,
  zuspec-synth, zuspec-be-sv, fw-hdl-fe-sv, fw-hdl-spec, fw-hdl. **Next:**
  P5 (std `fw_get_if`/`fw_put_if` ports to pins; then fw_des itself), P4,
  the rest of P0 (TODO in the P0 row).
- 2026-11-29: **P5 and P4 done** (consumer: fw-des ppa-plan Q2, which now
  lowers `fw_des` and checks it edge for edge against rt-sv; §9). std get
  and put ports become `<port>_valid`/`_ready`/`_data` pins with the pin
  endpoints' timing; packed structs; a param `run()` reads folds (one
  module per value); the reset's style comes from the domain. Uncommitted,
  in the same packages as above plus zuspec-synth `domains/ports.py`.
  **Next:** the rest of P0 (D1's real fix), P7; the open items of §9. (P6 done; see §4.)
- 2026-11-29: **Lowering QoR for the iterative shape** (consumer: fw-des
  ppa-plan Q3; §10). The loop index's step goes ahead of the tick, and its
  constant start ahead of a preceding wait. A table read at an index
  computed from a few bits folds into a table on those bits. Values of the
  index alone get registers of their own. A get port on pins has no queue,
  and a put's item is read from the registers that hold it. A private
  register holds where its value is never read. fw_des with
  `rounds_per_cycle` 1 goes from 1423 LUT4 / 318 FF / 75.6 MHz to 845 /
  136 / 111.3 MHz, edge for edge with rt-sv. That meets fw-des's
  area_opt target. Uncommitted in zuspec-synth (`proc/from_core.py`,
  `proc/lower.py`, `proc/ir.py`), fw-hdl-fe-sv (tests).

## §1 Where we are

- **fe-sv already maps `run()`.** `ProcMapper` builds a `ProcKind.TASK`
  block (`zuspec-fe-sv proc_mapper.py:597-626`): blocking calls are
  `ExprAwait`, with `xing_uses` and `port_calls` recorded. `FW-E-EMIT-RUN`
  (`:606-613`) is only a scan of writes, reads and time. `sync_xing_lower`
  (`zuspec-synth sync_xing_lower.py:543-553`) moves TASK blocks aside and
  lowers each crossing to ready/valid ports. Scratch experiment: an
  accumulator (`get`, add, `for`, `put`) with the gate bypassed lowers to
  a module with `inq_*`/`outq_*` ports and a faithful task body. Lowering
  `run()` is synthesizing the far side of those ports.
- **The engine exists: `zuspec.synth.proc`** (own term IR, `proc/ir.py`:
  `Var`, `Assign`, `If`, `Loop`, `Await`, `Region`, `Proc`, `Design`;
  `proc.sched` → `proc.lower` → `optimize` → `emit`). It lowered
  fw_picorv32, fed by the legacy front end's interpreter
  (`legacy-fe-final:python/fw/hdl/fe/elab/translate.py`). `proc/to_core.py`
  converts the other way. `zuspec.synth.spl` is a toy (flat `forever` of
  beats) and is not the route.
- **The spec says otherwise.** processes.md "Lowering", diagnostics.md
  (`FW-E-EMIT-RUN`) and the skill (SKILL.md 95, 277, 326) call `run()`
  simulation only. posted-api.md §0 (owner, 2026-11-28): `run()` is a
  proc, synthesizable, and it sees values valid at *k* and acts for
  *k*+1 (R1).
- **Bug found on the way:** `zuspec-fe-sv stmt_mapper.py:341-360` maps
  every SV `for` to a placeholder `for i in range`, dropping bounds and
  loop variable. It can miscompile `step()` code today.

## §2 Semantics: canonical rules onto proc

Fits: proc's "code between awaits is one cycle; writes visible next
cycle" is R1; proc's reset puts each process at its first statement, as
processes.md R2/R3 (killed, restarted from the top); crossings already
follow R1.

Conflicts, resolved by §3:
- (a) **Read timing.** processes.md T1 has task code see state after the
  edge's update; RTL gives R1. Unresolved, rt-sv and the RTL differ by a
  cycle on any `step`-written state `run()` reads.
- (b) **Field reset.** Fields keep their value unless `reset_state()`
  sets them; proc resets every register to its initial value.
- (c) **Reset style.** proc: synchronous, active high only; domains can be
  asynchronous or active low.
- (d) **First edge** after reset: needs a co-simulation check.
- (e) **Loops without waits** (DES's 16 rounds) lower as written: one
  cycle, one long comb path. Correct, not competitive; shape is §5.

## §3 Decisions for the owner

Decided 2026-11-29: **D1 the fallback** (the rt-sv T1 → R1 change is not
part of P2/P3; `proc/from_core.py` rejects a read of a field a step or comb
block writes, and a field both write); **D2 as proposed** (the process
state, crossing queues and locals reset with the process; a field only if
`reset_state()` sets it, its statement moved into the lowered block);
**D3 as proposed** (noted in process-synthesis.md §14 gap 4).

- **D1 Read timing.** Proposed: R1 in the spec and rt-sv (the owner's
  posted-api decision), done in P0 before any `run()` lowers. Fallback: a
  first slice that only lets `run()` read crossings, locals and its own
  fields, so T1 and R1 can't differ.
- **D2 Field reset.** Proposed: a lowered register resets only if
  `reset_state()` sets it (as `step` fields today); the others have no
  reset, as in the class model.
- **D3 Second IR.** proc's IR stays beside zuspec-ir-core for now,
  converted at the boundary per process (P2, P3). Proposed: accept as
  debt, recorded in process-synthesis.md §14 gap 4; core IR stays the
  front end's output and be-sv's input.

## §4 Steps

Each step tested with Verilator against rt-sv (edge for edge) where it
produces RTL. Sizes are rough lines of code.

| # | Step | Size | State |
|---|---|---|---|
| P0 | Spec: R1 for `run()` and its lowering rules into processes.md "Lowering"; `FW-E-EMIT-RUN` becomes a subset error that names the construct (unbounded container, string, dynamic object); `tick(this,n)` legal in a lowered `run()`, `fw_time` stays `FW-E-EMIT-TIME`; diagnostics.md, SKILL.md, api docs. rt-sv: T1 → R1, conformance scenarios for both orders | doc S, rt-sv M | **min done** 2026-11-29: fe-sv option `to_ir(lower_run=True)` (zuspec-fe-sv `ProcMapper(lower_run=)` sets `ProcBlock.lower`; `_run_subset` names `fw_time`, other domain waits, API-port calls; unmapped code is an error, not FW-W-TASK-MAP); `tick(this[, n])`, `wait_reset_done(this)` legal; short notes in processes.md "Lowering", diagnostics.md, SKILL.md. **TODO:** R1 in the spec and rt-sv (D1's real fix, then lift the D1 check), conformance scenarios, api docs, a subset section listing every construct |
| P1 | Fix `StmtMapper`'s `for` mapping; test in `step()` and `run()` | S (~100) | done 2026-11-29 (fw-des Q1): counted `for` → `StmtFor` over `range(a, stop, k)`, other forms an error; zuspec-fe-sv `tests/unit/test_proc_for.py`. With it, package functions and tables in step/comb blocks (`proc_funcs`, `proc_consts`; be-sv emits them) |
| P2 | Converter: TASK `ProcBlock` → `proc.ir` (fields and locals → `Var`; crossing ports → in/out `Var`; `get` → ready, `Await(valid)`, latch, clear; `put` likewise; `tick` → `Await(None)`; functions inlined). Test: the accumulator through `AsWritten` + `proc.lower` + `emit` + Verilator | M (400-600) | **done** 2026-11-29: zuspec-synth `proc/from_core.py` (§8); `tests/test_proc_from_core.py` (12) |
| P3 | Integration: project proc's netlist back to core-IR step/comb blocks of the same component, so the crossings go internal and be-sv emits one module (not a leaf Verilog instance outside the IR) | M (300-500) | **done** 2026-11-29: zuspec-synth `passes/run_lower.py`, called from `sync_xing_lower`; be-sv `proc_emit` gains reductions and `$signed`; fw-hdl-fe-sv `tests/e2e/test_run_lower.py` (22; 12 Verilator-vs-rt-sv runs with identical transfer traces: no tick, tick, `tick(this, 2)`, tick every n, table functions, `reset_state()`, a mid-run reset) |
| P4 | Reset: domain polarity and async; registers reset per D2; first-edge co-sim check | S-M | **done** 2026-11-29 (§9): a process block's reset style is its reset domain's `style` (zuspec-synth `domains/ports.py` `domain_style`, over every instance of the class), so SYNC gives `always_ff @(posedge clk)`; polarity stays the class's (domains.md "Emission": active high, the parent's inverted net). fw-hdl-fe-sv `test_run_lower.py`: SYNC, ASYNC, an active-low pin, each with the reset changed at the falling edge (`+rstneg`: the first rising edge after deassert) and a mid-run reset, Verilator against rt-sv |
| P5 | std `fw_get_if`/`fw_put_if` API ports in `run()` lower to ready/valid pins. First consumer: fw-des's `fw_des` lowered as written | M | **done** 2026-11-29 (§9): zuspec-fe-sv `_run_subset` lets std get/put through; zuspec-synth `from_core` (`api_port`, `Types`: packed structs and member reads/writes), `run_lower._add_pins`, `sync_xing_lower` lifts the pins; fw-hdl-fe-sv `ir_map` folds `params.*` reads (`_fold_params`; a specialization, FW-I-EMIT-SPEC), dfm `Elaborate` `lower_run`, `EmitSV` `run_optimize`. Tests: `test_run_lower.py` (an accumulator on std ports with struct payloads, 10 Verilator-vs-rt-sv runs), zuspec-synth `test_proc_from_core.py` (+4), zuspec-fe-sv `test_proc_run_lower.py` (+2). fw-des: `fw_des` lowered for rounds_per_cycle 0, 1, 2, 4, 8, lockstep with rt-sv |
| P6 | Calls through a port into another component's API task: inline the callee's task code down to its crossings. Consumer: fw-picorv32 (after its port to the canonical API) | L | **done** (fw-des zuspec-fe-sv e66e758, branch `fw-des-join`; applied uncommitted in fw-hdl-gpform 2026-12-16 for the G/P-form front end, which uses its library `rv_slot` channel): fw-hdl-fe-sv `tests/e2e/test_run_lower_p6.py` (2) pass; open: `test_run_lower::test_tick_every_n_passes` expects `logic [2:0] run_i`, emitted `[1:0]` (width text only, sims pass) |
| P7 | Shape control: SV attributes on loops → core-IR annotations → proc `Loop.attrs`; engine choice as a lowering option. Engines that read `fw_ii`/unroll/pipeline are new work beyond this | S plumbing | done (synthesis-algorithms C1.2: EmitSV `run_loop_attrs` too; `fw_ii`/`fw_latency` read by zuspec-synth `proc/pipeline.py`, C1) |
| P8 | Consumer visibility: skill and spec docs show a lowered `run()` example; an `examples/` entry in fw-hdl (the accumulator or a small streaming block) with its RTL and the equivalence test | S | not started |

## §5 Shape and timing control

- Default **as written**: crossing waits and `tick(this)` are the only
  cycle boundaries. `tick` is a canonical domain operation, so the legacy
  "tick in the loop" convention needs nothing special.
- `fw_ii`, unroll and pipeline are Zuspec-IR annotations, written as SV
  attributes on the loop or applied from outside (process-synthesis.md
  §8, Q3), so one `run()` gives several shapes.
- Preferred long term: derive them from a clock-period goal through the
  delay engine (minimal user specification).
- Engines that place edges against a period: `delay` (greedy) and `sdc`
  (synthesis-algorithms B3: difference constraints, fewest register bits;
  `sdc:period=<ns>,keep=1,untimed=1` schedules a `run()` with no ticks and
  keeps a fixed-trip loop rolled with a chosen unroll). zuspec-synth
  `docs/scheduling.rst`.

## §6 Consumers

- **fw-des** (`featherweight-ip/fw-des/des-plan.md` step 4, blocked on
  "`run()` is simulation only"): needs P0-P5. As written gives one
  long comb path per block (§2e); a competitive shape needs P7 plus an
  engine. Its option A (hand-written `step()` shapes) is dropped: the
  freecores cores are the QoR yardstick (fw-des `ppa-plan.md`,
  `des-abstraction.md`). Its shape knob `rounds_per_cycle` places `tick`s,
  so the iterative shape needs only P0-P5.
- **fw-picorv32** (lowers today through the legacy front end): needs a
  port to the canonical API, then P0-P4 and P6. Its open F1 (double
  retire) is in the legacy lowering's output; re-check it on the new path.

## §7 Risks

- Skipping D1/P0 silently miscompiles against simulation.
- proc's IR as a second IR (D3).
- The `for` bug (P1) affects `step()` code now.
- QoR: as-written lowering proves the path, not PPA; §5's engines decide
  PPA.

## §8 How P2/P3 lower (2026-11-29)

Path: fe-sv `ElabResult.to_ir(lower_run=True)` marks `run()`
(`ProcBlock.lower`) → `emit_sv` → `lower_sync_xings` lowers the crossings
to port fields, then `passes/run_lower.lower_runs`: `proc.from_core.
task_design` → `proc.sched.schedule(..., "as-written")` → `proc.lower.lower`
→ `project` (netlist → a step block `run` and a comb block `run_xing` in the
same component; shared terms become block locals) → the crossings' port
fields become nets, their records are dropped (nothing lifted) → be-sv.

**Timing (the mapping that makes it edge for edge).** The cycle that ends
at edge *k* is the task code the class model runs *at* edge *k* (T1): it
reads the crossings after *k*'s update, i.e. the step side's take/give
signals, which are combinational before the edge, applied to the
crossing's queue at the start of the cycle; its writes register at *k*
(X3). So `lower_runs` holds std's crossing endpoint inside the module: per
`fw_from_sync` a 1-deep queue and a "get waits" flag (`x_ready = !qv`,
`x_wait = w & !qv`), per `fw_to_sync` a 1-deep queue (`x_valid = qv`).
Every edge is `Await(None)` + that update, so a wait for a condition is a
loop over edges and the update runs once a cycle.

- **get** shares its cycle with the code after it when the item is there
  (queued, or given at this edge): item at edge *k* → its result can be
  registered at *k*. **put** registers its item and returns at the edge
  where it is taken (≥ 1 edge); the next `get` then starts to wait
  (`waiting()`, so a `ready = waiting()` pin side raises ready the cycle
  after). Accumulator at full rate: 2 cycles an item (I 6, O 7, I 8, ...).
  For fw_des with a tick after rounds 0..14 this gives get+round 0 at *a*,
  rounds 1..15 at *a*+1..*a*+15 (put), taken at *a*+16, next get at
  *a*+17: **17 cycles a block**, if P5's pin side is std's
  (`fw_rv_get_ep`/`fw_rv_initiator`: ready while a get waits, valid while
  a put waits).
- **Scheduler, as written.** A `for` over constant bounds whose body
  doesn't wait is kept (`Loop.trip`) and `AsWritten` unrolls it (constants
  folded): **one combinational cycle** (16 rounds: 3 states total, no index
  register). With a tick in the body it is a loop over cycles: **one
  round's datapath and a counter** (the index narrowed to the bits it
  needs: 5 bits for 0..16), one state more, one cycle per pass.
  fw_des's form, a tick under a condition on the index (`if ((i + 1) % n
  == 0 && i != 15) tick`), is a loop with a path round it that doesn't
  wait, which `proc.lower` rejects ("a loop that never waits for the
  clock"); `from_core._segmented` folds the condition per index value and,
  when the ticks fall every *n* passes but the last, makes a loop over
  cycles of *n* body copies that leaves before the last tick: *n* rounds of
  datapath, not 16 (tested for n = 1, 2, 4). Other patterns of conditional
  waits in a counted loop still hit the lowering error (open).
- Functions (`proc_funcs`) are evaluated symbolically (guarded
  assignments, early `return`, `for` unrolled); tables (`proc_consts`) fold
  at a constant index, a mux at a run-time one. SV sizing is recomputed
  (fe-sv drops implicit conversions).
- Reset: the netlist's own registers reset (state, queues, flags, locals),
  fields per D2. The block's reset style comes from the domain wiring; a
  child that inherits its reset gets an async `always_ff` today (P4).

**What P5 needs** (fw_des's `fw_port #(fw_get_if #(T))`): in
`from_core`, an `ExprAwait` call on a port path (`ExprHierarchical([req])`,
now rejected) becomes, for std's get/put APIs, the same queue-less
handshake on new pins of the component (valid/ready/data, as
`fw_rv_get_ep`'s timing: ready = a get waits; for put, valid = a put
waits), the pins added as ports by `run_lower` instead of internal nets;
and the elaboration must accept the unbound port at a lowering top
(lower_check's hand-off rule). Also for fw_des: struct types (`des_req_t`,
`y.data = ...`: `_int_type` accepts only `DataTypeInt`), a component param
read in `run()` (`params.rounds_per_cycle`; `n` must fold to a constant
for `_segmented`), locals of API type (`gi = req.get_if()`, already
aliased by the mapper). `/` and `%` fold, or lower by a constant power of
two.

**What P4 needs**: sync vs async from the domain for the lowered block
(proc's semantics are synchronous; `reset_async` defaults to True for a
child's inherited reset), active low, and a co-sim check of the first edge
after an asynchronous deassert.

**Open.** Depth > 1 crossings, `try_get`/`try_put`, `continue` in a `for`,
`fork`, `return` are rejected with their names. `optimize` (proc's netlist
optimizer) is off by default (`RunLowerOptions.optimize`); yosys does the
rest. A crossing used by `run()` with no step-side user is driven idle (0).

## §9 How P5 and P4 lower (2026-11-29)

**P5, std ports to pins.** fe-sv's `_run_subset` accepts a call of
`fw_hdl_std_pkg::fw_get_if::get` or `fw_put_if::put` through a port (other
port calls stay `FW-E-EMIT-RUN`, named). In `from_core`, a call through
`ExprHierarchical([p])` where `p` is no crossing looks `p` up in
`api_endpoints` (kind `port`, std's get or put API): it is lowered as a
depth-1 crossing whose step side is std's pin endpoint, inside the
design. For a get port (`fw_rv_get_ep`): `p_ready = w && !qv` (a get
waits), and the queue loads at `p_valid && p_ready`; for a put port
(`fw_rv_initiator`): `p_valid = qv`, `p_data = qd`, and the item is taken at
`p_valid && p_ready`. So the timing is §8's, edge for edge with the class
model behind those endpoints. `TaskDesign.pins` lists them; `run_lower.
_add_pins` adds them as `FieldInOut` ports of the component (data of the
item's type, the struct's `DataTypeRef`), the outputs driven by the comb
block `run_xing`, and drops the ports from `api_endpoints`;
`sync_xing_lower` lifts them to the top as crossing ports are
(`u_des_req_valid`, ...). The port must be unbound at a lowering top
(`lower_check`'s hand-off rule already lets it be).

- **Names.** `<port>_valid`, `<port>_ready`, `<port>_data`, after the
  crossing convention and `fw_rv_if`'s members (a bundle `inp` lowers to
  `inp_valid`/`inp_ready`/`inp_data`). A consumer that wants other pin
  names renames in a shim (fw-des `src/rtl/fw_des_rtl.sv`).
- **Packed structs.** `from_core.Types` resolves a `DataTypeRef` in
  `type_m` (an API's unqualified `T` by its last name): a struct is an
  unsigned vector of its packed width, the first field most significant;
  `x.f` reads and writes are slices (`Exprs.member`, `_target`). Unpacked
  structs are rejected.
- **Params.** fe-sv maps a component whose lowered `run()` reads `params.*`
  concretely (`NotParam` from `_general`, FW-I-EMIT-SPEC "one module per
  value") and `_fold_params` replaces each read with its elaborated value,
  after `fw_param_override`. A local holding only that value is then a
  constant in `from_core`, so `_segmented` sees fw_des's tick condition
  fold. A tick whose condition folds to false for every index (fw_des with
  `rounds_per_cycle` 0) is no wait: the loop unrolls into one cycle.
- **Optimizer.** `emit_sv(run_optimize=True)` (dfm `EmitSV run_optimize`)
  runs `proc.lower.optimize`: 2 s on fw_des rpc 1 (a smaller netlist,
  correct in lockstep); on rpc 0 (16 rounds in one cycle) it did not finish
  in 25 minutes.

**P4, reset.** `DomainPorts.domain_style(t, s)` is the `style` parameter
of the domain a class's reset symbol resolves to: a domain the class
declares, else, for an inherited one, the styles over every parent's
instance (`parents`), when they agree. `wiring` uses it for
`ProcBlock.reset_async` (before, the net's pin attributes, whose `ANY`
default made every inherited reset asynchronous). Polarity is unchanged and
already right: a class whose sinks expect no polarity has an active-high
reset port, and a parent whose net is active low connects it through
`<net>_inv` (domains.md "Emission"). Process code's reset is per edge in
the class model, so the RTL matches it at every rising edge in either
style, including the first one after a deassert that falls between edges
(tested).

**Open.**
- ~~The get port's queue is redundant.~~ Done 2026-11-29 (§10): a pin get
  port has no queue.
- Only an unbound port lowers to pins: one the design binds (a call into
  another component's task, P6) is `FW-E-EMIT-RUN` from `sync_xing_lower`,
  naming the port (`test_api_port_bound_is_not_lowered`).
- Mixed styles over instances fall back to the pin attributes (async).
- ~~The as-written netlist muxes every register among the process's
  states.~~ Mostly done 2026-11-29 (§10, hold where a value is never read).

## §10 Lowering QoR for the iterative shape (2026-11-29)

Consumer: fw-des ppa-plan Q3. `fw_des::run()` with `rounds_per_cycle` 1
(get, 16 rounds with a conditional tick, put) has to match freecores'
area_opt. Q2's as-written lowering was 1.38× its LUT4 at 0.66× its Fmax
(fw-des `syn/results-q2.md`). The source is unchanged. These are lowering
changes, each general, each exact (edge for edge with rt-sv: fw-des
`rtl-eq`, fe-sv `tests/e2e/test_run_lower.py::test_api_iterative_lowering`),
in zuspec-synth:

Since fw-des G1 (2026-11-30) the hand fixes 1a, 1b, 3a and 3c below (step
ahead, narrow table read, start ahead, hold where unread) are off by
default: general passes do their work (`retime_iv`, `narrow_tables`,
`hold_unread` + `merge_arms`), and `RunLowerOptions.q3_fix` / EmitSV
`run_q3_fix_on` turn them back on. 2 (no pin-get queue) and 3b (index
values in registers) stay on (fw-des `syn/results-algo.md` "G1").

- **The index's step ahead of the tick** (`from_core._for`,
  `_segmented`, `_step_ahead`). In a counted loop whose body ends with a
  wait, `i = i + 1` moves ahead of that wait, when the code after it
  neither reads the index nor leaves the loop. The register then holds the
  next pass's index, and a cycle no longer starts with an adder.
- **A table read at a narrow computed index** (`Exprs._table_read`,
  `_NARROW_INDEX` = 6). When the index's leaves total 6 bits or fewer
  (`SHIFT_T[16 - i]` on a 5-bit `i`), the read is a table on those bits,
  with the index arithmetic folded into it.
- **The index's constant start ahead of a wait** (`_hoist_inits`). `i = 0`
  after a get moves ahead of the get's wait loop. Round 1, in the get's
  cycle, then reads the register like the other rounds, with no mux
  between the constant and the register where the paths join.
- **Values of the index alone in registers** (`_shadow_indices`). A
  subterm that reads only a waiting loop's index and is narrower than it
  (`i == 0`, a 2-bit table read, `i == 15`) becomes a register. It is set
  next to every assignment of the index, from the same value, and its reset
  value is the function at the index's reset value. A cycle reads it from a
  flop. For fw_des that means 4 one-bit registers, and the shift amount no
  longer sits in front of the rotate.
- **No queue on a pin get port** (`qvars`, `get`). `ready` is the wait flag,
  and the item is taken from the pins at the first edge with `valid` after
  the get is reached. This matches the queue form, whose queue is empty at
  every edge: it loads only while a get waits and is taken at once.
- **A put's item read from registers** (`_forward_puts`, `_forward`). When a
  pin put port has one put, its item is traced back through the
  assignments just before it. An assignment is substituted only when what
  it reads is stable up to the put. If the result reads only registers that
  nothing writes while the put waits, the data pin is that term (fw_des:
  FP of `lr`, wires) and the item register goes. `data` then differs from
  std's endpoint only while `valid` is low, where it is undefined.
- **Hold where a value is never read** (`lower.LowerOptions.hold_free`,
  default on; `_dead_private`'s `free`). On a path into an await where a
  private register is not live, its next value is the register itself.
  Locals' first-edge zeros and dead loads stop adding select arms, so `cd`
  becomes load-or-step and the hold maps to clock enables.
  - A net with `attrs["fw_observed_at_awaits"]` counts as observed only at
    the awaits whose `Await.observe` lists its term (new in `proc.ir`). The
    forwarded put data pin is one, so `lr` is live in the put's wait only.

Result (fw-des `syn/results-q3.md`): 845 LUT4, 136 FF, 111.3 / 144.6 MHz
(speed 6 / 8). area_opt wrapped is 1033 LUT4, 255 FF, 115.1 / 149.1 MHz.
With `run_optimize`: 761 LUT4, 118.2 / 155.5 MHz.

**Open.**
- `optimize` still doesn't scale to the 16-rounds-in-a-cycle netlist
  (rpc 0).
- The get cycle's source select (round 1 on the pins) heads the critical
  path. Splitting the shared round would double it.
- Shadows are limited to a waiting loop's index. A general retiming of
  narrow functions of registers would be an engine pass.
