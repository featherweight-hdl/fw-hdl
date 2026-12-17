# Review: Anvil (timing-safe HDL) — what to adopt

Source: `flexible_latency_channels.pdf` in this directory. Yu, Jha, Mathur,
Carlson, Saxena (NUS), "Anvil: A General-Purpose Timing-Safe Hardware
Description Language", ASPLOS 2026, arXiv 2503.19447. Compiler:
https://github.com/jasonyu1996/anvil. The `.md` beside the PDF is a lossy
conversion (two columns interleaved, Table 1 garbled); read the PDF.
Reviewed 2026-12-17. Earlier mention: `../posted-api-prior-art.md`.

## What Anvil does

- **Channel timing contracts.** Each message on a channel declares its data
  type and when the data stops being guaranteed stable:
  - a fixed number of cycles: `logic[8]@#1`;
  - an event: `@rd_req`, the next time `rd_req` is exchanged.
- **Sync modes per message and per side** (`left-right`):
  - `@dyn`: a real valid/ack handshake;
  - `@#N`: ready within N cycles of the last exchange;
  - `@#msg+N`: a fixed offset from another message.

  Codegen drops `valid` (sender side) or `ack` (receiver side) when that
  side is not `@dyn`; with neither side dynamic, only data remains.
- **Type system.**
  - Every value has a lifetime, an interval between two events.
  - Every register has a loan time, during which a live value depends on it.
  - The checker proves three things:
    1. a value is used only within its lifetime;
    2. a register is never written during its loan time;
    3. a send covers the contract's lifetime, and sends of the same message
       don't overlap.
  - Events can map to different cycles at run time, so the contracts express
    dynamic timing (unlike Filament, which handles static timing only).
- **Compiler.** The IR is an event graph.
  - Optimizations: merge events that always coincide, remove unbalanced
    joins, shift and remove branch joins.
  - Each event becomes a one-bit "reached" wire plus state for joins and
    cycle counters.
  - There is no run-time checking logic.
- **Results** (22 nm commercial process, synthesis only):
  - Area against hand-written SystemVerilog: +4.5 % on average, up to +12 %
    on small designs (a fixed control cost), with no added cycles.
  - fmax is about the same.
  - Designs:
    - common_cells FIFO, spill register and passthrough stream FIFO;
    - CVA6 TLB and page-table walker;
    - OpenTitan AES cipher core;
    - AXI-Lite mux and demux;
    - two Filament pipelines.

## What to adopt

1. **A loan-time analysis to validate lowering moves** (highest value; batch
   14 step 14.0).
   - Several lowering moves depend on a register holding its value:
     - complement counter: c must hold while s counts;
     - precompute: the precomputed value is correct only while its inputs
       hold;
     - issuing AR/AW from state without a slot (14.3): the address must
       hold from request to acceptance.
   - Each of these is Anvil's rule 2: no register write during the loan
     time.
   - Proposal: one Zuspec IR analysis in zuspec-synth.
     - For each register, compute the intervals in which some consumer relies
       on it; at minimum the cycles between a handshake's valid and its
       acceptance, plus any interval a move declares.
     - Check that the register's write sites cannot fire inside those
       intervals.
     - Moves declare their hold requirement, and the analysis accepts or
       refuses the move with a reason.
   - It is cheaper than proving equivalence for each application, and it
     works for all three moves.
   - The equivalence proof stays as the backstop in the gate.
2. **Timing contracts as a Zuspec IR attribute on ports and methods.**
   - `../posted-api.md` M5 says a break changes the timing contract, but we
     have no way to write one down. `exploration.md` 4.4 plans a "region
     interface contract as an IR attribute".
   - Anvil's three forms (fixed delay, until event, until next message) are
     a small, proven vocabulary for it.
   - With them, the loop can tell which latency-changing moves an interface
     permits: allowed where the contract is dynamic, refused where it is a
     fixed number of cycles.
   - It is an IR attribute, not new fw-hdl surface syntax; the front end can
     fill it in from method declarations later.
3. **A finer handshake classifier.**
   - Our labels (`elastic` / `valid-only` / `scheduled`) are per channel and
     already match Anvil's port dropping.
   - Anvil adds a choice per message and per side, plus a bounded `@#N`
     ("ready within N") mode that lets a sender skip ready.
   - Adopt this when the classifier is next touched.
4. **A second test set for batch 15.**
   - Anvil's designs come with both the original SystemVerilog and Anvil
     versions.
   - The AXI-Lite mux/demux and the CVA6 page-table walker are close to the
     axi_dma domain.
   - They address the "tuned on one design" weakness from batch 13.

## Not adopting

- **The surface language** (`proc`, threads, `recursive`, `>>`/`;` terms).
  fw-hdl remains SystemVerilog classes; the value is in the IR analysis.
- **The event-graph optimizations.** They are generic FSM clean-ups;
  revisit them only if `garea.py` ranks control FSMs among the top area
  classes (14.3).
- **The evaluation method** (area at half of the lower fmax). Our T70 at a
  threshold is the better measure.

## Caveat

Anvil checks timing that a person wrote. In our flow the timing comes from
automatic moves, so the analysis matters most as a guard on moves (item 1),
not as a check on users. Its results are synthesis only, as ours are.
