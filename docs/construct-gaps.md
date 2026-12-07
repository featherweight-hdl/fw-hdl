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
