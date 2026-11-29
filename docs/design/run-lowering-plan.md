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
- Open for the owner: §3 decisions D1-D3.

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
| P0 | Spec: R1 for `run()` and its lowering rules into processes.md "Lowering"; `FW-E-EMIT-RUN` becomes a subset error that names the construct (unbounded container, string, dynamic object); `tick(this,n)` legal in a lowered `run()`, `fw_time` stays `FW-E-EMIT-TIME`; diagnostics.md, SKILL.md, api docs. rt-sv: T1 → R1, conformance scenarios for both orders | doc S, rt-sv M | not started |
| P1 | Fix `StmtMapper`'s `for` mapping; test in `step()` and `run()` | S (~100) | not started |
| P2 | Converter: TASK `ProcBlock` → `proc.ir` (fields and locals → `Var`; crossing ports → in/out `Var`; `get` → ready, `Await(valid)`, latch, clear; `put` likewise; `tick` → `Await(None)`; functions inlined). Test: the accumulator through `AsWritten` + `proc.lower` + `emit` + Verilator | M (400-600) | not started |
| P3 | Integration: project proc's netlist back to core-IR step/comb blocks of the same component, so the crossings go internal and be-sv emits one module (not a leaf Verilog instance outside the IR) | M (300-500) | not started |
| P4 | Reset: domain polarity and async; registers reset per D2; first-edge co-sim check | S-M | not started |
| P5 | std `fw_get_if`/`fw_put_if` API ports in `run()` lower to ready/valid pins. First consumer: fw-des's `fw_des` lowered as written | M | not started |
| P6 | Calls through a port into another component's API task: inline the callee's task code down to its crossings. Consumer: fw-picorv32 (after its port to the canonical API) | L | not started |
| P7 | Shape control: SV attributes on loops → core-IR annotations → proc `Loop.attrs`; engine choice as a lowering option. Engines that read `fw_ii`/unroll/pipeline are new work beyond this | S plumbing | not started |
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

## §6 Consumers

- **fw-des** (`featherweight-ip/fw-des/des-plan.md` step 4, blocked on
  "`run()` is simulation only"): needs P0-P5. As written gives one
  long comb path per block (§2e); a competitive shape needs P7 plus an
  engine. Its option A (hand-written `step()` shapes) becomes the QoR
  yardstick, not the deliverable.
- **fw-picorv32** (lowers today through the legacy front end): needs a
  port to the canonical API, then P0-P4 and P6. Its open F1 (double
  retire) is in the legacy lowering's output; re-check it on the new path.

## §7 Risks

- Skipping D1/P0 silently miscompiles against simulation.
- proc's IR as a second IR (D3).
- The `for` bug (P1) affects `step()` code now.
- QoR: as-written lowering proves the path, not PPA; §5's engines decide
  PPA.
