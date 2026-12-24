# Construct-gap register

Constructs an IP needed that fw-hdl lacks (in the spec, the rt-sv simulator,
fe-sv lowering, or a software-model back end), the workaround each IP used,
and what it cost. The record lets a gap that several IPs hit be ranked by
evidence rather than by the latest request.

To add an entry: during an IP's construct assessment (fw-ip-onboard §4), add a
row per gap, or add the IP to an existing row with its own workaround and cost.
Keep the cost measured or say "estimate". Update Status when the gap is built
(link the commit or design doc) or dropped (say why).

| Gap | IPs that hit it | Workaround used (per IP) | Measured cost | Asked | Status / link |
|---|---|---|---|---|---|
| P6: `run()` calling an API task through a bound `fw_port` (also blocks lowering fw-proto-wb `wb_target`) | wb_dma | wb_dma: engine extends `wb_initiator` and uses std put/get crossings | estimate: engine welded to its bus master; kit target replaced by a hand-written `step()` slave | build now | done 2026-12-06 in-line from fw-wb-dma (uncommitted); [design/run-lowering-plan.md](design/run-lowering-plan.md) row P6. `wb_target` with its port unbound is FW-E-RUN-UNBOUND-API |
| Shared state read by reference with a hold obligation: `run()` reading an `fw_input` its producer holds stable while the consumer is busy (`FW-E-TASK-SIGNAL` today) | wb_dma | wb_dma: the engine copies the whole channel config (addresses, masks, sizes, pointer, mode bits; 171 bits) into a `fw_from_sync` start record at each start | measured: after lowering the record exists 3x in eng_c (crossing queue 171 + run() local 98 + event 76 = 345 of 809 flops, eng_c 42.2k um2 sky130hd); the reference reads the channel registers live | ask owner | open |
| SystemRDL register block generation | wb_dma | wb_dma: hand-written `step()` register file from docs/regs/*.rdl | estimate: most of the L1 code and its tests written by hand | request (L), later | open |
| Std arbiter element (priority + round-robin) | wb_dma | wb_dma: package function called from `step()` | estimate: small; no reuse across IPs | request (S), later | open |
| fw-hdl-dv evidence ledger | wb_dma | wb_dma: table in docs | estimate: verification bookkeeping by hand | record only | open |
| C/Python software-model back end | wb_dma | wb_dma: deferred | none yet | record only | open |
| fe-sv G-form: `load`/`pop` declared as `task` in the channel library are not lowered (fe-sv wraps a task call in an await; from_core: "'x.load()' is not lowered yet"). fw-hdl's own conformance/gform/lib/rv_if.sv declares them as tasks; fw-verilog-axi's rv_if.sv as functions | fw-ic-chi | fw-ic-chi: build fe-sv runs against fw-verilog-axi's rv_if.sv (the UVM/yosys flows keep the conformance one) | measured: one step of bisecting; two rv_if copies to keep in step | record only | open; fw-ic-chi docs/gpform/fe-assessment.md section 3 |
| fe-sv G-form: `case` not lowered | fw-ic-chi | fw-ic-chi: echo leaf: one guarded action per case arm (4 actions for 1); HN-F ctl not rewritten | estimate: ctl has dozens of case statements; the rewrite multiplies actions and guards | record only | open; fw-ic-chi docs/gpform/fe-assessment.md section 2 |
| fe-sv: enum types (DataTypeEnum) in flit structs not lowered | fw-ic-chi | fw-ic-chi: script turns each enum of chi_types_pkg into a vector typedef plus localparams (a converted copy) | measured: 8 enums; a second copy of the protocol package | record only | open; fw-ic-chi docs/gpform/fe-assessment.md section 3 |
| fe-sv: parameter tables — an unpacked-array typedef read at a variable index is an internal TypeAliasType error; a packed 2-D localparam table reads 0 (silently wrong) | fw-ic-chi | fw-ic-chi: flat localparam vector read with `+:` | estimate: small per table; the packed case is a wrong-result bug, not a reject | record only | open; fw-ic-chi docs/gpform/fe-assessment.md section 2 |
| fe-sv G-form: two ops on one channel counted per action text, not per path (LRM: per cycle); a `load` under a condition inside an action, or with its room read outside the guard, not lowered | fw-ic-chi | fw-ic-chi: one action per exclusive path, each guard naming the rooms it needs | estimate: echo 1 action -> 4; ctl's multi-output actions would split further | record only | open; fw-ic-chi docs/gpform/fe-assessment.md section 3 |
| fe-sv: statements and expressions — empty statement (`default: ;`, 22 in HN-F ctl); cast of a channel item field `int'(ch.item.f)` (HierarchicalValue); write of a nested field `s.f.x = v`; output/inout function arguments | fw-ic-chi | fw-ic-chi: nested field built in a local then assigned whole; uncast item reads; others not rewritten | estimate: small each, many sites in the ctl | record only | open; fw-ic-chi docs/gpform/fe-assessment.md sections 2-3 |
| fe-sv: `rv_vec_if` (vector channel) instance rejected by modtop's top-shape check; P-form leaf with enum fields and function calls not lowered | fw-ic-chi | fw-ic-chi: none (crossbar and tx leaf not run through fe-sv) | none yet | record only | open; fw-ic-chi docs/gpform/fe-assessment.md section 1 |
