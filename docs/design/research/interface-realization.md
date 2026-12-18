# Interface realization: scheduling freedom across module boundaries

Research note, 2026-12-17. Status: idea, not planned into a batch.

## Question

So far, every degree of freedom in the exploration loop (batches 9-14) lies
inside one module. That has three costs:

- A designer who composes logic from modules gives up the freedom to schedule
  across them.
- Whether a connection costs a cycle is fixed by how the ports happen to be
  written.
- The only way to recover the freedom seems to be to give up modules and write
  functions.

Modules are worth keeping: hardware designers know them, and they leave
structural debug information in the result.

## Direction

Keep the module boundaries. Change what an interface means: each connection
is *realized* by the engine, and each module is lowered to fit the
realizations of its ports.

Combining logic across two modules then means two things:

- the connection between them gets **wire** semantics (no register, no
  buffer);
- both sides are scheduled as one timing path.

It does not mean moving logic out of either module. The emitted hierarchy
stays 1:1 with the source.

## Model

1. **A contract per port (or per method).** The contract is the set of
   realizations the port allows. It uses the vocabulary from
   `anvil-review.md` item 2: a fixed delay, a delay until an event, or a
   delay until the next message.

   | Contract | Example | Allowed realizations |
   |---|---|---|
   | `fixed(N)` | plain signal ports, registered outputs | exactly one |
   | `range[a,b]` | `[0,1]`: "a register may be added here" | wire or register |
   | `elastic` | ready/valid (E1) | wire, half-buffer, skid, fifo(N), handshake dropped |

   "This interface may or may not introduce a cycle" is just a contract that
   leaves the latency open. The contract is a Zuspec IR attribute (as
   `exploration.md` 4.4 plans), not fw-hdl syntax. The front end fills it in
   from bundle protocols and method declarations.

2. **A realization per connection.** The interface type says what is allowed.
   `connect()` may narrow the choice, and the engine picks the realization.
   - This generalizes `posted-api.md` §2: forward vs latch is already a choice
     between 0 and 1 cycles, but made by hand.
   - §8 M5 has the user place the breaks only because nothing records which
     breaks are allowed.
   - Per `process-synthesis.md` Q6, buffering realizations appear as instances
     in the parent, named after the connection. A wire realization is a bare
     connection.

3. **Each module is lowered against its port realizations.** For example:
   - A's output connection becomes a wire, so A drops the output register or
     slot it would otherwise hold;
   - both sides are scheduled statically, so `valid` and/or `ready` is
     dropped (Anvil's port dropping; the handshake classifier's
     `scheduled` / `valid-only` labels).

   The port names stay the same. The realization appears in the emitted RTL
   as a module parameter (`#(.OUT_MODE(WIRE))`), not as a copy of the module.
   Instances in different contexts differ only in their parameters.

## What crosses the boundary instead of logic

A module scheduled alone assumes its ports are registered. Under wire
semantics it needs a summary of its neighbours, and its neighbours need one
of it:

- **Arrival and required times at ports.** For example: "the data at my
  input has already used 0.3 of the period in A". The neighbour can then cut
  inside itself, where the joint path needs it. This is `set_input_delay` /
  `set_output_delay` in SDC terms, and the timing-arc row of
  `process-synthesis.md` §9.
- **Which input→output paths are combinational.** Choosing wire on two
  connections can close a combinational loop across modules, for example
  `ready` and `valid` passing through combinationally on both sides. The loop
  check (`FW-E-COMB-LOOP`) has to work on these summaries before a
  realization is accepted.
- **Loan times.** A wire realization may require a register to hold its
  value until the handshake completes. The loan-time analysis
  (`anvil-review.md` item 1) guards realizations as it guards lowering moves.

The search alternates two steps:

1. choose realizations for connections;
2. re-schedule the affected modules under their new port timing.

The space it searches is the connection realizations plus the moves inside
modules that the loop already has.

## Evidence that this is the right unit

Batch 11 already made this move on component ports inside axi_dma
(`explore/results/phase4.md` around line 595 and line 750):

- **Accepted: `wr_sts.ent` at depth 0.** A depth-0 port realizes the
  channel as a wire: the consumer reads the producer's slot. This saved
  1597 um2.
- **Refused: `rd_data.cmd` at depth 0** (`FW-E-NB-PORT`). Its `ready`
  depends on in-cycle locals of the run lowering. The note there says it
  "needs their cones exported as nets": that is exactly the
  combinational-path summary above, missing today.
- **Not tried: external-pin ports at depth 0** (`d.r`, `d.axis`, `s.sts`).
  These are the true module boundaries this note is about.

## What is given up, and what isn't

- **Kept:** the hierarchy and names, a transaction-level debug view that is
  the same for every realization of an elastic port, unchanged cycle-exact
  ports, and verification that stays local to each module.
- **Mostly not lost: balancing.** No logic moves between modules. With
  arrival times known, though, the consumer can place its cut anywhere
  inside itself, so a path through A and B is still balanced. The only
  places a cycle can go are module boundaries and cuts inside modules.
- **Lost: simplification across the boundary** (constants and don't-cares
  from A that would shrink B). Passing them in as instance parameters
  covers most of it.
- **Hard boundaries are opt-in.** Signed-off IP, black boxes and modules
  reused as they are keep `fixed` contracts (like `keep_hierarchy`).

## Relation to "functions instead of modules"

Inside the IR, a module instance is already a function, plus state, plus a
contract on its ports. What blocks a move is state that something relies on,
or a port whose latency is observable. The module boundary itself doesn't.

So users need not write functions to get the freedom. The split between
stateless parts (functions, freely combinable) and stateful parts (procs)
comes from analysis of Zuspec IR, not from the surface language, and stays
engine-neutral.

## Open questions

1. **The default contract for plain signal ports.** `fixed(0)` is the safe
   choice. Is there a common case for an opt-in `range[0,1]` on non-handshake
   ports (registered vs. combinational outputs)?
2. **Naming parameter variants.** Should the emitted SV use one module with a
   realization parameter per port, or a uniquified module name per
   combination? A parameter is more readable; uniquifying is easier for
   downstream tools that see each variant as different logic.
3. **Where port timing summaries come from.** Options: the run lowering's own
   delay model, a pass over a yosys netlist, or both. How exact must they be
   before the loop trusts a wire realization rather than checking it with a
   full synthesis run?
4. **Iteration.** Does the realize / re-schedule iteration run inside the
   refine loop as one more move class, or around it?
5. **The loop check under summaries.** Is the input→output path relation
   enough, or do the dependencies of `ready` on data (the `rd_data.cmd` case)
   need finer granularity, for example per method or per condition?

## Suggested first experiment

Two modules joined by one ready/valid channel, with the best cut point
inside the consumer:

1. Add "connection realization" as a move class in the loop. Start with
   wire vs. register on that one connection.
2. Feed A's output arrival time into B's scheduling.
3. Compare wire + an internal cut in B against a registered boundary, on area
   at the T70 threshold.

On axi_dma, the next step after that is the external-pin ports never tried at
depth 0, plus the `_pop0_ready` cone export that `rd_data.cmd` needs.

## Measured (batch 15, 2026-12-18)

Results in `explore/results/phase4.md` "# Batch 15" (verdict "## 15.6").

- **Realization as one move class works and pays.** On the G-form axi_dma
  the refine loop picks each channel end's realization (2-slot, 1-slot,
  depth 0, from state, conditional from state `0c`) from one table built
  from per-end contracts and the emitter's accept/refuse verdicts
  (question 4: inside the loop, as one more move class). Area at a T70
  threshold beats the hand design A2gr at every threshold both meet
  (-16 % at T70 4.76, -3 % at 3.89-3.94). FIFO slots went from ~50 % of
  area to ~25 %; what is left over A2gr is datapath, not realization.
- **Port timing was not the limit; the prediction from it is optimistic.**
  At the tight end, removing a boundary register did not lengthen the
  port's own path; the worst path moved by synthesis variation elsewhere
  in a flat netlist. A prediction from the last STA's port paths was
  always optimistic by 0.08-0.27 ns (the report lists 40 paths), so the
  loop still checks each realization with a full synthesis run (question
  3). It is used only to tell a move's own cost from variation: a move
  whose port is off the worst paths and that misses by a little is kept
  and paired with the next move. Two such pairs were what closed T* 4.0.
  Port timing was not made an IR attribute.
- **Wire + internal cut** (the suggested first experiment, on a two-module
  producer/consumer in asap7): the realizations emit unchanged; full rate
  needs a 1p or 0s put with a wire get; depth 0 on a put is refused; the
  pin I/O delay only matters for `0c`. The comparison against a registered
  boundary at a threshold was made by hand, not by the loop: the loop
  driver is still axi_dma-specific.
- **`ready` depending on data** (question 5): `0c` is refused where the
  item may change before acceptance (wr_eng.ent) or ready reads a
  slot (rd_data.sts while axis is 1p): per-condition granularity is needed.
