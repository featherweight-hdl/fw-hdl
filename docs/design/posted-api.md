# Method networks: connections with derived semantics

Revises the function side of `sync-fn-crossing.md` (plan step 10 of
`protocol-docs-rewrite.md`). Draft, 2026-11-28.

## User benefit

A monitor, a filter, a coverage counter and a scoreboard connect to each
other the way components connect signals: in `connect()`, by naming ports.
The user writes plain functions and says, on the API, how its methods may
be connected (forwarded, latched, latched and evaluated, queued); the
typed glue that does it is generated. Results never depend on who
connected first, and the front end checks the network (loops, signal
access, drivers, domains) statically.

Such a network evaluates faster than comb signals: one pass per cycle in a
schedule fixed at elaboration, only where calls arrived, a whole
transaction per call. Choosing which connections are latched spreads a
computation over several cycles. A chain of pure functions lowers to RTL
with its producer; whatever the producer is (class code, lowered RTL
behind a bridge, cocotb), the consumer's code is the same.

## §0 Status

- 2026-11-28: draft. Owner's direction, in order:
  - method calls are the equivalent of comb evaluation over wires; a
    notify port has the role of a signal;
  - the notify/task boundary is a library of components with different
    implementations;
  - a void function with only inputs is what makes a call postable; in
    simulation, small typed latches between function connections post the
    call and queue the target for evaluation, generated rather than
    hand-written;
  - functions with a return that don't mutate the provider (queries) are
    allowed; a `step` may call one and observes the provider's resolved
    state; a query from a `step` or task code is synchronized to the
    reading edge, and everything it depends on must be resolved;
  - component fields are written only by `step`; task code uses class
    variables freely provided they aren't shared with `step`/`comb`;
  - queries may read signals; APIs may mix kinds of method;
  - queries across clock domains are prohibited (a domain crossing, likely
    a FIFO, instead);
  - semantics are per method and come from the export's implementation of
    that method (the connection), not from the API; we could hand-author
    any implementation, but usually an API is marked with the
    implementations that make sense and the glue is derived; the aim is
    networks of complex computation, faster than comb-signal evaluation,
    that can be broken into several cycles under rules.
- 2026-11-28: owner accepted the recommendations: cycle breaks placed by
  the user first (§8); the marking inside the interface class (§2); the
  implementation chosen at connect time among the marked ones (§2). Queue
  semantics (lost or duplicated items while settling) discussed: a queue is
  a latch appended at commit (§6).
- 2026-11-28: owner:
  - posted calls are allowed from `comb`: posting is what prevents
    recursive evaluation (P2);
  - valid-notify (renamed from latch-notify) writes the latest value to a
    queue once per cycle, in the equivalent of a `step`, before task code
    proceeds (§6);
  - `run()` wakes at reading-edge clock boundaries and schedules the next:
    it sees the values valid at *k* and starts activity at *k*+1 (§3a);
  - `run()` is a proc, as in Google XLS: synthesizable, not
    simulation-only (§3a). (XLS is one engine that can lower it; the
    semantics are Zuspec's.)
  Applied with the recommendations: latest call in a cycle wins, one
  writer per connection (P6); task code may post, valid from *k*+1 (P2).
- 2026-11-28: owner: state is classified by the combination of writer
  and reader. State written from `comb`/forward code can only be read by
  `step` or `run`; state read from `comb`/forward code can only be written
  by `step`/`run`. Users should be able to implement their own crossings
  with variables; the pre-built structures only provide convenience.
  Comb-to-comb through data is a signal: a value-changed evaluator
  registered on data a forwarded method writes; it is valid only because
  the evaluator exists (§4). Applied with the recommendations: a wire is
  assigned on every evaluation path; a writing forward follows its
  caller's timing; one writer per register and per wire.
- 2026-11-28: owner: a write to a wire with evaluators is a deferred,
  scheduled update (S8); that open point is closed.
- 2026-11-28: owner: the comb evaluator is a library element: multiple
  entities may trigger it during settle; it activates once per round.
  Combinational code may read a variable another combinational writer
  writes only when it runs as an activation of an evaluator the writer
  triggers (S2, replacing the inferred-sensitivity form; S8 is now one
  implementation). Decisions: optimized activation is desirable, but the
  system must tolerate duplicate activation; a path that writes without
  triggering is an error; evaluators are component members, in many cases
  inserted for the user (notify-on-write as a wrapping override).
- 2026-11-28: prior-art survey in `posted-api-prior-art.md` (Bluespec,
  Kôika, PyMTL3, LSE, SystemC HLS 2.0, SR languages, fast simulators):
  each mechanism has precedent; the per-method, connect-time combination
  that lowers to RTL appears new. Its warnings table lists follow-ups.
- 2026-11-29: §11 now carries a proposed answer per point (two added:
  convergence, path summaries), awaiting the owner; S2 states the
  convergence guarantee and §9 path summaries, the lowering report and
  equivalence tests, all marked proposed. §12 rewritten as vertical
  slices: A (valid-notify and latch on `fw_rv_monitor`), A′ (C simulator
  benchmark against Verilator), B (queries, queues, `run()`), C
  (multi-cycle, kit stage). Next: owner confirms §11, then A1.
- Nothing in code yet. `sync-fn-crossing.md` steps 1-5 (committed and
  pushed 2026-11-29) are the starting point; §10 lists what is kept and
  what is reworked.

## §1 The model

| Signals | Method connections |
|---|---|
| `step` writes a wire | `step` calls a method on a port |
| comb blocks re-evaluate when an input changes | a consumer runs when a call reaches it at this edge |
| comb outputs drive other wires | a consumer calls methods on its own ports |
| settle; a loop is an error | settle, one pass in dataflow order when acyclic; a loop is an error unless latched (§8) |
| one writer per wire; the last write wins | one writer per connection; the latest call in a cycle wins (P6) |
| a register | a latched connection |
| a proc's activation (`run`) | reads what is valid at *k*, acts for *k*+1 (§3a) |
| reading a wire | a forwarded query |
| a FIFO written at the edge | a queue connection, sampled once per cycle (§6) |

The lowering already treats it this way: a notify crossing lowers to
`x_valid`/`x_data`, a signal pair.

## §2 Connections: the signature limits, the implementation decides

An API is a bundle of methods. Each method is an independent connection
between a port and the export(s) it is connected to. What a call means is
set by the **connection implementation** of that method; the method's
signature only limits which implementations are possible.

| Implementation | What it does | Eligible methods | Exports per port |
|---|---|---|---|
| **forward** | calls straight through, at the caller's reading edge (§3) | any function; any task | one |
| **latch** | holds the last call; the consumer reads it in its `step` (pull) | `void` function, `input` arguments only | any number |
| **valid-notify** | holds the latest call with a valid bit and evaluates the consumer as part of settling (push) | `void` function, `input` arguments only | any number |
| **queue** | holds every call for task code (§6) | `void` function, `input` arguments only | any number, one caller |
| **crossing** | ready/valid handshake | task | one |

- **Posted** is the name for a call through latch, valid-notify or queue:
  nothing flows back, so the caller can't observe when or how it is
  carried out, and it may fan out. **Query** is a function through forward
  (§3). A task through forward is today's API call.
- **Marking.** The interface class says which implementations make sense,
  for all its methods or per method, with a declaration inside the class
  that the front end and the kit stage read (a macro in `_macros.svh`
  expanding to a localparam; exact form in step 1). The front end checks
  each marked implementation against the method's signature. Unmarked:
  valid-notify for a void, input-only function, forward otherwise
  (§11 point 1).
- **Choice at connect time.** `connect` takes an optional implementation,
  one of those the API marks; omitted, the API's first. Cycle breaks (§8)
  are placed this way.
- **Hand-written.** An export whose component implements the method
  itself, as today, is a forward connection to that code; it can do
  anything the rules for its callers allow. Marking makes the usual cases
  free; it doesn't forbid the unusual ones.
- **Fan-out** is per method and per implementation (the table's last
  column). A method nobody calls constrains nothing.
- **Convention.** Grouping functions in one API and tasks in another is
  sensible for modeling; nothing enforces it or gives it meaning.

Ports and exports are the existing `fw_port` / `fw_export`.

## §3 Forward connections of functions (queries)

- **Q1 Combinational.** A forwarded function is combinational code (§4):
  it may write wires (S5), read registers and signals, make posted calls
  and other forwarded calls, and calls no task. A **query** is a
  forwarded function that writes nothing; reading a wire it doesn't write
  needs an evaluator (S2). The front end checks the body; a hand-written
  export (§2) is checked the same way when its method is a function.
- **Q2 Synchronized to the reading edge.** A query happens at an edge of
  the caller's clock, the reading edge, and everything it reads must be
  resolved there:
  - from a `step` or from `run()` at edge *k* (§3a): the values valid at
    *k*, the state before *k*'s update (registers and fields as they were,
    wires as settled before the edge);
  - from `comb` and valid-notify consumers: the state after *k*'s update,
    as they settle toward *k*+1.
- **Q3 Parallel evaluation.** A step's query depends on the provider's
  state resolved at the edge, not on the provider's step at *k*; the steps
  of one edge stay independent of each other.
- **Q4 Loops.** Fields and registers can't form a loop; a query that reads
  a wire, called from a `comb` block that drives what the wire depends on,
  can. The comb-loop check (`FW-E-COMB-LOOP`) follows queries into their
  bodies.
- **Q5 One provider.** A forwarded call goes through a port connected to
  one export.
- **Q6 Task code.** Task code may call queries, including ones that read
  signals. That is not task code touching a signal (`FW-E-TASK-SIGNAL`) or
  sharing a field (§4): the provider reads its own state at the reading
  edge. A front end and rt-sv exempt a query's body from those checks; Q1
  still applies.
- **Q7 One clock domain.** A query whose caller and provider are in
  different clock domains is an error (e.g. `FW-E-QUERY-DOM`, on the
  caller's port), whatever the domains' relation and with no waiver. Data
  crosses domains through a domain crossing (a FIFO).

## §3a `run()` and `step`: one timing

`run()` is a **proc**: a sequential process that wakes at reading-edge
clock boundaries, reads what is valid there, and schedules what happens
next. It is synthesizable, lowered to a state machine whose states are its
waiting points and whose channels are its crossings and posted
connections (Google XLS procs have these semantics; XLS is one engine that
can lower it, and the semantics live in Zuspec IR). It is not
simulation-only.

- **R1 See at *k*, act for *k*+1.** `run()` woken at edge *k* observes
  exactly what a `step` at *k* observes: registers and fields before *k*'s
  update, wires as settled before the edge, and the handshakes and posted
  calls steps make at *k* (the lowering computes those combinationally
  before the edge). Everything it does (a `put`, a posted call, a write of
  its own state) takes effect from *k*+1. `run()` differs from `step`
  only in that it can wait across edges.
- **R2 What it can observe.** `run()` reads registers and wires as a
  `step` does (§4), signals through queries (Q6), and crossings. Both give the view of R1: a query from `run()` reads the same
  pre-update shadows as one from a `step`; crossings already follow it
  (`fw_from_sync` hands a `give` at *k* to a `get` waiting at *k*, X5; a
  `put` at *k* is taken by the owner's `step` at *k*+1 at the earliest).
  So the kernel's order (steps, update, settle, release) can stay; the
  pre-update view comes from the shadows.
- **R3 Its state.** The registers `run()` writes are the proc's state.
- **R4 Synthesizable subset.** What lowers is what a proc can be: bounded
  state, waits on clock edges and crossings, no unbounded containers or
  dynamic objects. Task code outside it (a bench's checker with an
  unbounded queue, strings) still simulates; the front end reports it as
  not lowerable when asked to lower (replacing `FW-E-EMIT-RUN`, which
  today refuses any `run()` that does more than hand off).

This replaces processes.md's T1 ("task code at edge *k* sees the state
after *k*'s update") and its "simulation-only" for `run()`.

## §4 State: registers, wires and evaluators

Code comes in two families:

- **sequential:** `step` and `run()`. Both run at an edge, see the values
  valid at *k* and act for *k*+1 (R1).
- **combinational:** `comb`, forwarded functions and valid-notify
  consumers. They evaluate between edges and may run several times while
  settling.

State is classified by which family writes it:

| State | Written by | Read by | Like |
|---|---|---|---|
| **register** | one `step` or `run()` | any code; `step`/`run()` see the value valid at *k*, combinational code the value after *k*'s update | a flop |
| **wire** | one combinational writer | `step`/`run()` (sampled at the edge), and combinational code activated by an evaluator the writer triggers (S2) | a comb output |

- **S1 Families meet at an edge.** A field written by combinational code
  and read by combinational code outside an evaluator activation the writer triggers (S2),
  or written by both families, is an error (diagnostic code to be named,
  e.g. `FW-E-FIELD-SHARED`), on the component, found from ProcMapper's
  reads and writes per block. Every handoff between the families crosses
  an edge, which is where parallel evaluation synchronizes.
- **S2 Comb evaluators.** A **comb evaluator** is a library element
  wrapping one combinational function. Any number of entities may trigger
  it during settle; it activates at most once per round, after the round
  it was triggered in, and so sees everything that round wrote. It is a
  component member, created in `build()` (as a crossing), and triggered by
  a method call (`e.trigger()`) the front end sees.

  Combinational code R may read a variable v that combinational code W
  writes only when:
  1. R runs only as, or from, the activation of an evaluator E;
  2. W triggers E on every path on which it writes v (a path that writes
     v without triggering E is an error, as the comb latch of S4);
  3. v has one writer (S3).

  R then never reads v before W's write and never interleaves with it,
  and it sees W's final value of the round: if W runs again in a later
  round it triggers E again. Several writers of different variables
  triggering one E give one activation that sees them all: joins come
  free. A sequential reader (`step`/`run()`, sampling at the edge) needs
  nothing.

  - **Duplicate activation is tolerated.** Triggering only on a change is
    a desirable optimization, the writer's choice, never required for
    correctness: an activation with unchanged inputs must change nothing.
    The rules make that hold by construction: its wire writes overwrite
    (S3, S4), its posted calls are latest-wins (P6), its triggers are
    themselves idempotent, and queues sample at the edge (§6).
  - **Loops** are cycles in the trigger graph (W triggers E, E's function
    writes and triggers E′, ... back to W): `FW-E-COMB-LOOP`, found
    statically; rt-sv also bounds the rounds.
  - **Convergence (proposed).** A trigger graph with no cycle, except
    cycles through a latch (P4, M2), *is* the guarantee that settling
    converges, and in a fixed number of rounds. Withdrawal (P2) is not
    monotonic, so a settle with feedback could oscillate; that is why
    the cycle is refused rather than iterated (Esterel's constructiveness
    and PyMTL3's ban on method blocks in a loop make the same choice,
    `posted-api-prior-art.md`). rt-sv's round bound is a backstop against
    a checker gap, never part of the semantics: reaching it is an
    internal error, not a result.
  - **Everything is built from it.** A signal is data plus the evaluators
    triggered when it is written; the valid-notify latch is a call's
    arguments plus an evaluator triggered by the post; `comb` is an
    evaluator triggered by the signals it reads.
  - **Inserted for the user.** Most evaluators and triggers are
    generated, not written. Notify-on-write, for instance, is a wrapping
    override of the writing function:

    ```systemverilog
    virtual function void f();
        T old_val = this.curr_val;
        super.f();
        if (old_val != this.curr_val) e.trigger();
    endfunction
    ```

    (the factory-override mechanism already used to inject optimized
    execution).
- **S3 One writer.** One block writes each register and each wire (as
  `FW-E-WRITE-MULTI`); several writes in one evaluation, the last wins.
  Two call sites in different blocks that reach a forward writing the
  same wire are two writers.
- **S4 A wire is assigned on every evaluation.** A combinational writer
  assigns its wires on every path, so a wire's value is that of the last
  settle, not a held value (the latch inference of RTL); checked
  statically.
- **S5 A writing forward follows its caller.** Called from combinational
  code, its writes are wire writes; called from `step`/`run()`, they are
  register writes, visible from *k*+1.
- **S6 Within a block.** A `step` or `run()` sees its own writes at once
  (`k = k + 1; if (k == 3) ...`), as the lowering does; others see them
  per the table. rt-sv writes class variables in place, so it keeps a
  generated shadow of the registers other sequential code reads, refreshed
  at the update (the pre-update view of R1 and Q2).
- **S8 Writes, and when they apply.** With S2 the data write itself can
  be immediate: the deferral is in the reader's activation, which comes
  after the writer's round. Every kind of state differs only in when its
  readers see a write:

  | What | Written by | Readers see it |
  |---|---|---|
  | register | `step`/`run()` | others: after the edge's update (S6) |
  | wire | combinational code | `step`/`run()`: sampled at the edge; combinational readers: in the activation of an evaluator the write triggered (S2) |
  | posted call (latch) | any caller | as a wire; the post triggers the consumer's evaluator |

  A deferred, scheduled update (the writer records the value, the
  scheduler applies it, compares, and triggers on a change) is one way to
  implement a wire with evaluators; the notify-on-write override of S2 is
  another.
- **S7 Clock domains.** A register or wire read by code in another clock
  domain is a domain crossing, under `check_crossings` as a signal is
  (Q7 for queries).

**Crossings are library code.** The std crossings and connection
implementations are expressible in S1-S7; they add convenience, not
semantics:

- `fw_from_sync`: the giving `step` owns a `gave` toggle and the data,
  `run()` owns a `got` toggle; full is `gave ^ got`; `run()` waits for an
  edge with full set and flips `got`. Same-edge handoff (X5) is the giver
  driving `valid`/`data` as wires before the edge, sampled by `run()` at
  *k*: what `sync_xing_lower` already does when it slices a `give` into
  comb logic.
- `fw_to_sync`: `run()` owns `put_t` and the data, the `step` owns
  `took`; valid is `put_t ^ took`.
- A bounded queue: the writing side owns the tail pointer and the
  storage, `run()` owns the head pointer; its input is a valid/data wire
  sampled at the edge.

The generated shell interface already builds crossings this way ("every
variable has one writer"). The primitives that remain are wire data with
evaluators (signals, latches) and unbounded containers (simulation-only,
R4), whose push and pop make one object with two writers.

## §5 Latched connections (posted calls)

- **P1 Posting.** A posted call returns at once; the caller sees no effect
  of it.
- **P2 Callers.** A posted call may be made from a `step` (valid at *k*,
  as the step's other handshakes), from `comb` or a valid-notify consumer
  (valid as settled), or from `run()` (valid from *k*+1, R1). Posting is
  what keeps evaluation from recursing: the consumer is scheduled, never
  called from inside the caller, so a call that would come back to its
  caller is a loop (P4), not recursion.
  - A `comb` block or consumer may run several times while settling. Its
    calls are driven like a wire: before each run, the calls it made on
    its previous run are withdrawn; what remains after settling is the
    final run's calls.
- **P3 Delivery.** Through valid-notify, a consumer evaluates as part of
  settling, when a call reaches its latch: comb logic sensitive to the
  latch. Through latch, the consumer's `step` (or `run()`) reads the call
  valid at the edge, as a wire sampled by a register.
- **P4 Dataflow order.** A valid-notify consumer sees for each input
  method the call of this cycle or none. When the network has no cycle,
  the kernel runs each consumer once, in a dataflow order fixed at
  elaboration (the fast path, §7); otherwise it settles. A cycle of valid-notify
  connections is an error (as `FW-E-COMB-LOOP`); a cycle through a latch
  is sequential and allowed (§8). Results don't depend on connection order.
- **P5 State.** A valid-notify consumer is combinational code (§4): it
  may write wires, which `step`/`run()` sample at the edge or evaluators
  read, and read registers and signals as after the edge. Its register
  state is updated by a `step` or `run()`.
- **P6 One writer; the latest call wins.** As signal writes: several
  calls of one method on one connection by one block in one cycle are one
  writer, and the latest call wins. Two blocks calling one connection is
  a multiple-writer error (as `FW-E-WRITE-MULTI`), replacing
  `FW-E-NOTIFY-MULTI`. A block that needs two items in one cycle uses two
  connections or a wider item.
- **P7 Reset.** A call made at an edge where the caller's reset is
  asserted is dropped.
- **P8 Connection.** Connections are made in `connect()`, as signals are,
  so the network is static.
- **P9 One clock domain.** A posted call whose caller and consumer are in
  different clock domains is an error, as Q7 (§11 point 4).

## §6 Queue connections (to task code)

A queue holds every call for task code. The risk is losing or duplicating
items: `comb` and valid-notify consumers may run several times while
settling, and a queue that appended on every call would keep every
intermediate value.

So a queue is a **sync element**: its connection is a valid-notify latch,
and at each edge, in the equivalent of a `step`, the queue appends the
latch's latest call if it is valid. Then task code released at that edge
proceeds and sees it (R1). One append per method, connection and edge, of
the settled value, however evaluation ran: a hardware FIFO, whose write
enable is `<m>_valid` sampled at the clock.

- **Timing.** A call valid at *k* (made by a `step` at *k*, or settled
  before *k* from `comb` or a consumer) is appended at *k* and seen by
  `run()` at *k*, which acts for *k*+1. A call from `run()` at *k* is
  valid from *k*+1 and appended then.
- **One caller** (P6). Fan-in would need a defined order; a merge with a
  stated order can be a library component later. Fan-out (one port,
  several queues) is allowed: each gets every call.
- **Policies** (library implementations): unbounded (default; nothing lost
  when task code falls behind; simulation only, R4); bounded, with a
  diagnostic and a drop on overflow (the caller can't check for room, P1;
  lowers as a FIFO); keep-last, overruns counted.
- **Task side:** `get` (blocks), `try_get`; for a multi-method API the
  item is the tagged latched call.

A latch read by a `step` that skips edges loses the overwritten calls by
design: a latch is state, not a stream. Where every item matters, the
connection is a queue.

## §7 Simulation: generated glue, and why it is fast

The kit stage (fe-sv GenKit, which already generates proxies and
listeners from std) generates, per API in use and per marked
implementation: latch classes (per method a pending bit and the
arguments), queue items, forward stubs, and the query shadows of §4.
They are typed by the API's argument lists, tedious by hand and
mechanical to generate; users never write them.

The kernel runs the valid-notify consumers that have a pending input as
part of settling, in a dataflow order computed once at elaboration when
the network has no cycle; queues sample at the edge. Compared with comb
signals:

- one pass per cycle on the fast path, no settle iterations or delta
  cycles;
- only consumers that received a call run;
- a call carries a transaction, not a signal change per field;
- the schedule and glue are generated code, open to specialization.

Latches give the evaluation its two phases (post, then evaluate), so a
consumer with two inputs sees both of this edge's calls together: joins
come free. A latch is also the lowering's image of a call: pending bit and
arguments are `<m>_valid` and the packed arguments.

## §8 Multi-cycle networks

A latch connection is a pipeline register: the consumer sees the call one
edge later. Choosing latch instead of valid-notify for a connection (at
connect time, §2) moves the rest of the computation into the next cycle.
The user places these breaks first; automatic placement (retiming under
these rules) can come later.

- **M1 Reconvergence.** Paths from one source that meet again (a join)
  have equal latency, or the join states how it aligns them. Unequal
  latency without alignment is an error: the join would pair items from
  different edges.
- **M2 Loops.** A cycle with at least one latch connection is sequential
  logic and allowed; a cycle of valid-notify connections only is an error
  (P4).
- **M3 Throughput.** A latch stage carries one call per method per edge.
  A stage that can't accept one per edge needs a queue and a way to stall;
  stalling needs a value back, which makes the connection a task.
- **M4 Queries across a stage.** A query made behind a latch reads state
  one edge later than the data it is paired with. It is either declared
  tolerant of that skew or an error across a stage (§11 point 5).
- **M5 Latency is visible.** Task code and the bench see results later
  with each break; a break changes the timing contract, which is why the
  user places breaks for now.

## §9 Lowering and bridges

- A valid-notify or latch connection lowers to `<m>_valid` plus packed
  arguments per method, no ready (generalizing the notify lowering); a
  latch adds the register.
- A valid-notify consumer is comb logic over those wires (P5); a query is
  comb logic over its arguments and the provider's registers and signals.
  A bounded queue lowers as a FIFO; an unbounded one is simulation-only.
- `run()` lowers as a proc (§3a): a state machine over its waits, its
  crossings and posted connections as channels.
- When the producer is RTL, a **sampler** stands in for it: generic in the
  API, it samples `<m>_valid` and the arguments at the edge and makes the
  calls. `fw_sync_notify_ep` is this for `fw_notify_if` in a mixed
  simulation; the shell's interface and bridges get a std sampler instead
  of generated delivery code. Consumers connect to the sampler's port as
  to the producer's.
- **Path summaries (proposed).** Per component, the front end records
  which method arguments reach which query results, posted calls and
  evaluator triggers combinationally. Loop (P4, M2, S2) and
  reconvergence (M1) checks compose these summaries instead of flattening
  the design, so a lowered or pre-built component is checked from its
  summary alone (Bluespec's modularity trouble, prior-art warnings).
- **Lowering report (proposed).** Lists the generated evaluators and
  latches and the combinational paths through methods, longest first:
  generated wires must not hide a long comb path.
- **Equivalence tests.** Every connection implementation keeps a mixed
  test (lowered side against the class model, edge for edge), as
  `test_sync_xing_mixed.py` does today: method-level timing must not
  drift from the RTL.

## §10 What happens to sync-fn-crossing.md steps 1-5

Kept:
- the lowering to valid/data (zuspec-synth `sync_xing_lower`, IR
  `SyncXingDir.NOTIFY`), generalized per method;
- rt-sv's delivery phase, which becomes the valid-notify settle and the
  queues' sampling at the edge;
- `FW-E-NOTIFY-MULTI` (renamed), the static N8 check, the static
  `FW-E-TASK-SIGNAL` scan of consumers;
- `fw_sync_notify_ep` as the mixed-simulation sampler;
- the conformance scenarios, reworked to connections;
- the tests of same-edge delivery (mixed, shell, cocotb).

Reworked:
- `fw_sync_notify` → a port whose method is connected valid-notify,
  called from `step`;
- `subscribe`/`unsubscribe`, N3, N7 → static connections, dataflow order;
- `fw_rv_monitor`: `pre_x`/`post_x` become ports; `add_listener` becomes
  connecting a listener export;
- step 5's generated bridge delivery → std samplers and generated glue;
- the bridge-naming question is moot: consumers connect to a port.

## §11 Open points

Each point has a proposed answer for the owner to confirm (2026-11-29).
"Slice" marks the points slice A (§12) needs settled first.

1. **Defaults when unmarked** (slice). Proposed: valid-notify for a void,
   input-only function; forward otherwise (today's behaviour for tasks and
   other functions).
2. **Consumers as methods** (slice). A consumer is the component behind an
   `fw_export` (as today), or, with S2, any function an evaluator wraps.
   Proposed: both; the export form generates its evaluator. Slice A uses
   the export form only.
3. **Run-time connection.** Is there a use for connecting at run time (a
   test attaching a checker mid-run)? Proposed: not to the network; if a
   use appears, it attaches to a queue's task side (§6), which needs no
   change to the static schedule. Deferred until a use appears.
4. **Posted calls across clock domains (P9)** (slice). Proposed:
   prohibited, as queries (Q7); cross with a FIFO crossing component.
5. **Queries across a pipeline stage (M4).** Proposed: an error for now;
   a skew-tolerant marking later if a design needs it.
6. **Task code and the domain rules.** Task code has no clock domain of
   its own. Proposed: apply Q7/P9 by the calling component's clock
   domain, so the check stays static.
7. **Lowering `run()`.** Decided (owner, §0): `run()` is a proc and
   lowers. The lowering exists in Zuspec (`zuspec.synth.spl`, with the
   `zuspec.synth.proc` scheduler); it lowered fw_picorv32's process-level
   core through the legacy front end. What is missing is the canonical
   path: fe-sv mapping `run()` bodies to the IR that lowering takes, then
   retiring `FW-E-EMIT-RUN` and the spec's "simulation only" wording. Open
   only in R4's exact subset.
8. **Where glue is generated.** Proposed: the kit stage runs per package
   that declares a marked API (std at its build, user packages at
   theirs), not only for std. Slice A hand-writes its glue.
9. **Convergence** (slice; S2). Proposed: an acyclic trigger graph, loops
   only through a latch, is the convergence guarantee; rt-sv's round bound
   is a backstop that reports an internal error.
10. **Path summaries and the lowering report** (§9). Proposed: the front
    end keeps a per-component path summary and composes checks from it;
    the lowering report lists generated evaluators and comb paths through
    methods. Slice A computes the summary; composition across pre-built
    components follows in slice B.

## §12 Steps

Built as vertical slices: each runs spec to RTL on a small subset, and is
done only when the existing benches still pass. The earlier plan (the
whole spec first) is replaced; its scenario list is spread across the
slices below.

### Slice A: valid-notify and latch, on `fw_rv_monitor`

The subset: void, input-only methods; the valid-notify and latch
implementations; marking and connect-time choice; the comb evaluator as
the export form generates it; no queries, queues, `run()` changes or
multi-cycle rules beyond M2.

A1. Spec (`processes.md`, replacing N1-N8 for these cases): marking and
    connect-time choice (§2), P1-P6, P9, S2 with convergence, M2;
    diagnostics (`FW-E-COMB-LOOP`, the renamed `FW-E-NOTIFY-MULTI`,
    ineligible implementation, cross-domain post); conformance scenarios:
    fan-out, dataflow order independent of connection order, a join, a
    valid-notify loop refused and a latched loop accepted, a latch read in
    `step` at the next edge, an ineligible marking refused, a
    cross-domain post refused. Existing `notify_*` scenarios reworked to
    connections.
A2. rt-sv: the two implementations with hand-written glue; valid-notify
    settling in a static dataflow order (fast path) and the bounded settle
    as backstop; reuses the notify delivery phase (§10).
A3. std: `fw_rv_monitor`'s `pre_x`/`post_x` as ports; listeners as
    exports; `add_listener` replaced by `connect` (§10).
A4. fe-sv / Zuspec: connections and their implementation in the IR
    (generalizing `SyncXingDir.NOTIFY`); static checks: eligibility, P4/M2
    loops over the trigger graph, P6, P9; the per-component path summary;
    lowering per method to `<m>_valid` plus packed arguments, a latch
    adding the register.
A5. Shell, bridges, cocotb: step 5's notify support moved onto the
    sampler (`fw_sync_notify_ep` generalized, §9).
A6. Done when: the A1 scenarios pass on rt-sv and fe-sv; `rv_b2b`,
    `pin_bridge_rv`, `rv_mon_mixed`, the notify mixed/shell/cocotb tests
    and `wb_xtor` pass, rewritten onto connections, with the same edge
    counts; a mixed equivalence test per implementation (§9); Sphinx
    clean; docs and skill updated.

### Slice A′: simulator benchmark

Hand-written C for one comb-heavy and one control-heavy network built
from slice A's implementations, against Verilator on the lowered RTL of
the same networks, single-threaded, with activity varied. Records
evaluator overhead per activation. Decides how much the kit stage
invests in a C target. Results in a section of this file.

### Slice B: queries, queues and `run()`

Forward queries (Q1-Q7, query shadows, the Q6 context and its exemption
in `check_task_signal`), queues (§6) with std policies, the R1 view for
`run()`, S1/S3/S4 field rules; their scenarios: a step's query seeing the
pre-edge value with both orders of the steps, a shared field, a mutating
query, a query through a fanned-out port, a queue with two callers
refused, a queue keeping one entry per edge when its caller is a `comb`
block that settles in several passes, a call from `step` at *k* seen by
`run()` at *k*, a call from `run()` seen at *k*+1, a comb-written field
read by comb without an evaluator refused; path summaries composed across
pre-built components; the lowering report. Needs §11 point 7's design
note for lowering `run()`.

### Slice C: multi-cycle and the kit stage

M1, M3-M5 (unequal reconvergent latency refused); glue generated by the
kit stage per package (§11 point 8); a hand-built `fw_from_sync` from
toggles and wires giving std's trace; evaluators as a user-facing
library element (S2's function form, notify-on-write as a wrapping
override).
