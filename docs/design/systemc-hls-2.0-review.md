# Review: Accellera SystemC HLS Standard 2.0 (public review draft), compared with fw-hdl

Source: `systemc-hls-std-2.0-public-review.md` (November 2026 draft, 103 pp.)
at the repo root. Reviewed 2026-11-28.

Status labels used for fw-hdl below: **Impl** (on `main`, in the canonical
packages), **Spec** (normative in `packages/fw-hdl-spec/semantics/`, covered by
conformance), **Designed** (design doc only), **Legacy** (existed only in the
frozen front end on branch `legacy`).

## 1. What the draft is

Two documents in one:

1. **A synthesizable subset (§§4–17, ~85% of the pages).** It takes C++17 and
   IEEE 1666 SystemC and sorts each construct as *Supported*, *Ignored*,
   *Not Supported* or *Supported with Restrictions*. Most of the text is C++
   minutiae: pointers must be statically resolvable, `virtual` calls are
   allowed only when the dynamic type is static, recursion needs a static
   bound, there are no unions, bit-fields, exceptions or `goto`, and `float`
   is out. Integer widths and promotions also get a lot of space. The
   hardware-relevant parts are short:
   - **Processes (§6).**
     - `SC_METHOD` is either all-combinational (with a complete static
       sensitivity list) or all-sequential (written as an `if (rst) … else …`
       body).
     - `SC_THREAD`/`SC_CTHREAD` are sensitive to exactly one clock edge,
       with at least one `reset_signal_is` or `async_reset_signal_is`.
     - **Reset is positional.** Everything before the first `wait()` is reset
       behaviour. The first `wait()` must be statically determinable, and
       reset values must be static constants.
     - The only waits allowed are `wait()` and `wait(N)` with a static `N`.
       The only infinite loops allowed are five fixed forms.
   - **Communication (§7).**
     - Inside a module, only `sc_signal` (single writer), structs of
       signals, or arrays mapped to memories. Between modules, only
       `sc_in`/`sc_out` or shared memories.
     - `sc_port`/`sc_export` (method-level interfaces across a module
       boundary) are **Not Supported**, as are `sc_inout`, `sc_fifo`,
       `sc_event` and resolved types.
   - **Modular ports (§7.4).**
     - A struct (optionally an `sc_module`) groups basic ports and carries
       protocol member functions (`put`, `get`, `reset`) that the calling
       process runs inline.
     - Generated RTL ports are named `<member>_<port>` from the C++
       identifiers, never from runtime names. Arrays become
       `<array>_<index>`, outermost dimension first.
   - **Memories (§7.5).**
     - A memory is a `std::array` or C array plus a *tool-specific
       directive*.
     - The tool infers read/write ports from the accesses and inserts port
       muxes when processes or modules share a port.
     - A memory is shared between modules by passing an `std::array&`
       through constructors.
   - **Types (§8).** Fundamental integers, `sc_int`/`sc_uint` up to 64 bits,
     `sc_bigint`, `sc_fixed`/`sc_ufixed` (most overflow and quantization
     modes), `sc_bv`, and `sc_lv` without X/Z.

2. **An HLS library, `sc_hls::msg_lib` (§18).** This part is new in 2.0, and it
   is the part that overlaps with us.
   - **Channels:**
     - `msg_in`/`msg_out`/`msg_channel`: vld/rdy/dat with back-pressure.
     - `msg_dv_*`: vld/dat, no back-pressure. The consumer holds one beat,
       and a new beat overwrites it.
     - `sync_in`/`sync_out`/`sync_channel`: a rendezvous with no data.
     - `msg_fifo_module`/`msg_fifo_channel`: a FIFO of depth `Depth`.
   - **API:** `reset_pop`/`reset_push` (mandatory, called in the reset
     state), blocking `push`/`pop`, and non-blocking
     `push_nb`/`pop_nb`/`peek_nb`.
   - **Ordering rule (§18.1).**
     - Simulation keeps program order across all of a process's endpoints.
     - Synthesis may overlap or reorder them (for example, by pipelining a
       loop) provided two things hold: each endpoint transfers the same
       sequence of values, and the process's data dependencies are kept.
     - A rendezvous is a full barrier, and no transaction moves across it.
   - **Views (§18.2, §18.9).** A trailing `ViewTag` template parameter selects
     one of three:
     - `sim_view_tag`, throughput-accurate;
     - a vendor's synthesis view, chosen by
       `__SYNTHESIS__`/`SC_HLS_DEFAULT_SYNTH_VIEW_TAG`;
     - `tlm_view_tag`, fast, backed by `tlm_fifo`, default depth 16.
   - **Direct port access (§18.7).** `enable_port_access()` gives up the API
     and lets the process drive vld/rdy/dat by hand.
   - **Simulation-only verification features (§18.8).**
     - `trace_hierarchy` (VCD of every channel).
     - `channel_logs` (a text log of every push/pop, written with
       `operator<<`).
     - `set_latency_capacity(lat, cap)` on writer endpoints, plus
       annotation files in text or JSON.
     - `rand_stall::set(top)`: random back-pressure on every flow-controlled
       channel, seeded from `SC_HLS_RAND_SEED`.
   - **Clock discovery (§18.10)**, with `add_clock_alias` for clocks that
     aren't `sc_clock`.
   - **Diagnostics (§18.11).** IDs such as `SC_HLS-101` (an op without its
     reset call) and `SC_HLS-102` (two writers, or an endpoint used from a
     process other than the one that reset it).

**What the draft deliberately leaves out:**
- Directives and pragmas (implementation-defined).
- Choosing the top module.
- Any timing relation between the SystemC model and the RTL. §5 says only that
  the result "shall have the same functionality as the input model, but may
  have different sequential timed behavior".
- A conformance suite. §1.4 says the examples are *not* one.

## 2. Construct-by-construct comparison

| Concern | SystemC HLS 2.0 | fw-hdl / Zuspec |
|---|---|---|
| Input | C++17 + SystemC subset, defined by exclusion | SV classes on `fw_hdl_pkg`, or Python zdc, into Zuspec IR. Subset rules are spread across `processes.md:415-434`, `core-layer1.md:1395-1460` and the fe-sv mappers. **No single subset document.** |
| Comb / seq | `SC_METHOD` with a sensitivity list; the seq form is coded by template | `comb()` / `step()`. The kind follows from who writes the signal, with no sensitivity list (Spec, `processes.md:12-15,53-62`) |
| Thread | `SC_(C)THREAD` with `wait()`; synthesizable | `run()` task. On `main` it is synthesizable only when it just hands off. Full proc synthesis is **Designed** (`posted-api.md:185-213`) and was **Legacy** before |
| Clock | Declared per process (`sensitive << clk.pos()`); the library must discover `sc_clock` | Inferred from the domain of the interfaces written. Domains are typed and inherited (Spec, `domains.md`) |
| Reset | Positional (code before the first `wait()`); explicit `reset_pop`/`reset_push` calls | `reset_state()` or `in_reset()`. `run()` is killed and restarted by reset (R1–R3). Crossings need no reset call (Spec, `processes.md:193-223`) |
| Method interface across modules | **Not supported** (`sc_port`/`sc_export`) | `fw_port`/`fw_export`/`fw_socket` typed by protocol API. They become pins through a transactor derived from the protocol (Spec + Impl, `protocols.md`) |
| Grouped pins | Modular port: struct + member functions | `fw_bundle`/`fw_mirror`/`fw_monitor`, nested and arrayed (Spec, `bundles.md`) |
| RTL port names | `<member>_<port>`, arrays `<array>_<i>`, outermost first | `<path>` joined with `_`. Arrays: the spec says `in[0]_valid` (`bundles.md:28`), but `struct_flatten.py:16-18` emits `u_0`. **Inconsistent.** |
| vld/rdy channel | `msg_in`/`msg_out`, `push`/`pop`/`*_nb`/`peek_nb` | `fw_to_sync`/`fw_from_sync` crossings: `put`/`get`/`try_*` on the process side; `valid`/`peek`/`take` and `ready`/`waiting`/`give` on the sync side. Lowered to `x_valid`/`x_data`/`x_ready` (Spec + Impl). std `fw_rv_proto` (Impl) |
| valid-only | `msg_dv`: pull API over a lossy one-entry buffer | `fw_sync_notify`: push to subscribers at the edge, nothing buffered (Spec + Impl) |
| Rendezvous | `sync_*`, a full ordering barrier | Depth-1 `put` returns at the taking edge (X6). **No barrier semantics.** |
| FIFO | `msg_fifo_*` | Connection realizations (slice, skid, `fifo(N)`, `split(N)`) chosen by an engine (**Designed**, `process-synthesis.md:237-321`) |
| Ordering / reorder | Per-endpoint value sequence + data dependencies; rendezvous barrier | Relations E0–E3 plus ordering between related streams (aligned, causal, hazard) (**Designed**, `process-synthesis.md:213-233,488-517`) |
| Views | `ViewTag` template parameter + macro; vendor synthesis view | One source: class runtime, lowered RTL, mixed. Conformance requires the same trace (Spec + Impl, `conformance/README.md:125-151`). Factory override "not observable" (Spec, `processes.md:177-191`) |
| Memories | Array + directive; ports inferred; auto muxing | Only `fw_mem_if` on `main`. Primitives and storage realization were **Legacy**; promotion **Designed** (`project-architecture.md:292-330`) |
| Fixed point | `sc_fixed`/`sc_ufixed`, full mode tables | **None** |
| Tracing | `trace_hierarchy` | `+fw_trace` (Impl, `fw_rt_kern.svh`) |
| Transaction log | `channel_logs` (text) | Generated `_txn_listener` + typed transaction classes (Impl, GenKit) |
| Random stall | `rand_stall::set`, seeded | Only `fw_inbox.stall` under test control. **No built-in injector.** |
| Latency back-annotation | `set_latency_capacity` + annotation files | Engines write `iface.latency`/`ii` facts into IR overlays (Impl, `zuspec-ir-core/.../results/`). **Not fed back into simulation.** |
| Diagnostics | Five IDs | Stable `FW-<E\|W\|I>-AREA-WHAT` IDs with object paths, compared in conformance (Spec) |
| Testbench side | Out of scope | Transactors, shells, and bridges for fw-hdl, plain/UVM and cocotb, plus `gen_tb` (Impl, `examples/wb_xtor`) |
| Semantics / conformance | Defined by reference to SystemC simulation; no suite | Normative prose semantics, with 125 scenarios run against two implementations (Spec) |
| Engines | One tool per flow; the vendor view is opaque | `Engine` interface (`accepts`/`build`/overlay); XLS is one peer engine (Impl, `zuspec-ir-core/.../engine.py`) |

## 3. What the draft does well, and what we should take from it

1. **One written subset with explicit categories.** The
   Supported/Ignored/Not Supported/Restricted scheme is dull, but users can
   look things up in it. Our subset is spread across a lowering section, the
   parameterized-emission rules, the statement mapper's dispatch table and
   the ZDS rule IDs. `lean-positioning.md:540` already says "each front end
   declares its subset".
   → **Action:** write `packages/fw-hdl-spec/semantics/subset.md` in the
   same four categories, one table per front end, with each Not Supported row
   pointing at its diagnostic ID. While doing it, check that `case` is really
   missing from `stmt_mapper.py:91-135`; if it is, that is a real gap.

2. **Array port naming is pinned down.** The draft fixes `<array>_<index>`,
   outermost first, taken from declarations and never from runtime names. Our
   spec and our implementation disagree: `bundles.md:28` says `in[0]_valid`,
   while `struct_flatten.py` emits `u_0`.
   → **Action:** adopt `<array>_<index>`, outermost first, in
   `bundles.md`. That is what the code already does, and it matches the
   industry form, so plain-SV integrators see the names they expect.

3. **Rendezvous as an explicit barrier.** Once `run()` becomes synthesizable
   and reorderable (`posted-api.md` R4, `process-synthesis.md` E2/E3), users
   need a cheap way to say "nothing moves past here". The draft's `sync` is
   exactly that, and its rule is simple: no transaction crosses it in sim or
   synth.
   → **Action:** add a barrier primitive, or barrier semantics on a
   zero-data crossing, to the `run()` synthesis design before E2/E3
   reordering is implemented.

4. **Random stall injection, switched on for a whole hierarchy.** One call
   stresses every flow-controlled channel, and a seed reproduces the run. It
   costs little and finds many bugs, and we have nothing like it built in.
   → **Action:** add a stall policy to fw-hdl-dv for the std ready/valid
   transactors and to the task-sync crossings in the class runtime. Select
   the channels by type or handle, never by path string (see the
   runtime-type-keys rule), and seed it from the run seed.

5. **Latency/capacity back-annotation into the fast model.** The draft treats
   timing divergence between model and RTL as normal and gives the user a way
   to model it in simulation. We already compute the facts (`iface.latency`,
   `iface.ii`) and drop them.
   → **Action (design):** let a crossing or connection in the class runtime
   take latency and capacity from the engine overlay. Anchor them on IR
   objects, not annotation files keyed by name. Then the class model runs at
   the pipelined block's real timing without a factory override to RTL.

6. **Memory as "an array plus inferred ports".** For users this is the
   smallest specification there is: declare the storage, use it, and the tool
   counts ports and inserts muxes. It fits minimal-user-spec better than
   asking users to instantiate `fw_sp_mem`. The draft leaves the "this is a
   memory" directive tool-specific, which is a portability hole we should
   *not* copy.
   → **Action:** in the memory-primitive design (`project-architecture.md`
   §§292-330), make inferring storage from an array the user path, with
   realization (registers, BRAM, SRAM macro) as an IR attribute that an
   engine or a per-instance override chooses. Keep the explicit primitive for
   people who want it.

7. **Fixed point.** `sc_fixed` and `ac_fixed` are why DSP teams use HLS. If
   Featherweight IP ever covers DSP blocks, Zuspec needs a fixed-point type
   with explicit overflow and quantization modes. Taking SystemC's
   `o_mode`/`q_mode` taxonomy unchanged would save a design cycle and give a
   lossless mapping if we ever ingest SystemC (§5).

8. **`peek` on the process side.** The draft has `peek_nb` on the consumer
   side. Our `fw_from_sync` offers only `get`/`try_get` to the process;
   `peek` exists only on the sync side of `fw_to_sync`. Decide on purpose
   whether a `run()` consumer may peek. It matters for arbitration-style
   procs.

9. **Endpoint ownership diagnostic.** `SC_HLS-102` covers an endpoint used
   from a process other than the one that reset it. Check that we diagnose a
   crossing endpoint used from two `run()` threads (fork/join branches). If
   not, add an `FW-E-XING-*` rule.

## 4. Where the draft is weak, and where we have something to offer

These are candidate comments for the Accellera public review as well as
positioning points. Sending comments to `swg@lists.accellera.org` is
outward-facing, so that decision is yours.

1. **No defined relation between model timing and RTL timing.** "Same
   functionality, may differ in sequential timed behavior" is all the
   standard promises. Users can't tell which tests stay valid after
   synthesis. Our E0–E3 relations name the contracts that matter:
   - E0: cycle-exact.
   - E1: latency-tolerant, in order.
   - E2: in order on each interface.
   - E3: reordering the protocol allows.

   §18.1 already describes E2 in effect without naming it.
   **Offer:** a named, per-endpoint relation, so a design or a tool can state
   which one it guarantees.

2. **The reorder rule ignores dependencies that run through the
   environment.** "Per-endpoint value sequence + the process's data
   dependencies" allows pipelining a loop `x = in.pop(); out.push(f(x));`. If
   the environment sends input *i+1* only after it sees output *i*, and the
   pipeline stalls globally, the pipelined design deadlocks while the model
   doesn't. The only escape the standard gives is the rendezvous, which
   serializes everything.
   **Offer:** our related-stream ordering (aligned, causal, hazard;
   `process-synthesis.md:488-517`) lets the user state a causal link between
   two endpoints without a full barrier. At the least, the standard should
   say whether a conforming tool must preserve freedom from deadlock against
   a closed-loop environment.

3. **The standard gives up on method-level interfaces across modules.**
   `sc_port`/`sc_export` are Not Supported because "there are no well-defined
   rules for translation to pin-level interfaces". The fix is a modular port
   whose member functions are inlined into the caller's FSM, and the library
   hard-codes one protocol family (vld/rdy/dat).
   **Offer:** this is our core idea. A port typed by a protocol, whose pin
   mapping is defined by a transactor registered with the protocol. Users
   then get, from one declaration:
   - user-defined protocols (Wishbone, AXI) as kits;
   - pin maps;
   - monitors and transaction classes;
   - the testbench-side transactor and its bridges.

   In the draft, every one of those is hand-written or vendor-specific.

4. **Views are equal by vendor promise, and the TLM view isn't equal at
   all.**
   - The synthesis view is vendor-private code chosen by macro. Nothing
     checks that it behaves like `sim_view_tag`.
   - `tlm_view_tag` swaps every channel for a depth-16 `tlm_fifo`. That
     adds buffering, which can hide a deadlock or expose a different
     interleaving.

   **Offer:**
   - Our rule that a factory replacement "is not observable"
     (`processes.md:177-191`).
   - Our conformance approach: the same scenarios run on the class runtime
     and on the lowered RTL, comparing traces and (diagnostic ID, path)
     pairs (`conformance/README.md`).

   The standard should at least say which properties each view keeps:
   per-endpoint value sequences, absence of deadlock, cycle counts.

5. **A valid-only channel with a pull API.** `msg_dv_in::pop()` over a
   one-entry buffer that loses data, with loss reported only as
   "implementation-defined" (`SC_HLS-401`), mixes up a wire with a queue.
   **Offer:** our `fw_sync_notify` pushes to subscribers at the edge and
   buffers nothing. Loss cannot happen by construction, because the consumer
   is a sync block that sees every beat.

6. **Boilerplate the tool could derive.**
   - Mandatory `reset_pop`/`reset_push` calls, with a fatal diagnostic when
     one is missing.
   - Positional reset (whatever comes before the first `wait()`).
   - A clock edge declared per process, then rediscovered by the library
     through `add_clock_alias`.

   **Offer:**
   - Reset is a declared `reset_state()`, or restarts `run()` (R1–R3).
   - Crossings reset with their domain.
   - Clock and reset come from the domain of what a block writes.

   Fewer things for the user to write, and fewer things to get wrong.

7. **No IR, so tools can't work together.** The standard defines the source
   only. Back-annotation goes through text or JSON files keyed by hierarchical
   names, and each flow is one vendor's tool from end to end.
   **Offer:** Zuspec IR as a neutral layer under any front end, with the
   `Engine` interface (`accepts`/`build`/overlay facts anchored on IR
   objects). Several synthesis engines become peers, and results such as
   latency, II and channel flops flow back in a standard form. A
   standardized "results overlay" would be a natural follow-on to
   `set_latency_capacity`.

8. **No semantics apart from "what the SystemC simulator does".**
   Determinism has to be stated after the fact. §7.5.2 warns that memory
   shared between processes is non-deterministic, and leaves it to the user.
   **Offer:** single-writer rules checked statically, unobservable block
   order, and a written semantics with two implementations checked against
   it. The longer-term Lean translation-validation direction
   (`lean-positioning.md`) is something no HLS standard has.

## 5. Where they are ahead of us

The draft does work we can't do on `main` today:
- **Synthesis of untimed and threaded code.** Ours is Designed, or Legacy.
- **FIFOs and channel realizations.** Designed.
- **Memories with inferred ports.** Legacy, or Designed.
- **Fixed point.** None.
- **A written subset.**

Commercially it sits on C++, which HLS teams already use (Catapult, Stratus,
Vitis), it has a reference implementation, and it is backed by Accellera. Our
input languages, SV classes and Python, suit verification-heavy and
IP-library teams better than algorithm teams.

A strategic option this raises is **a SystemC-HLS front end into Zuspec.**
§18 maps almost one-to-one onto things we already have:

| SystemC HLS | Zuspec equivalent |
|---|---|
| `msg_in`/`msg_out` | rv crossings/proto |
| `msg_dv` | notify |
| `sync` | a barrier (§3.3 above) |
| `msg_fifo` | a `fifo(N)` realization |
| modular ports | bundles |
| `SC_CTHREAD` | `run()` |

That would make Zuspec the neutral IR under the Accellera standard, rather
than a competitor to it. It also tests the claim that Zuspec can represent
anything a mainstream HLS input expresses. The cost is a C++ front end
(clang-based) and the synthesis of untimed and threaded code we still owe.
This is an idea to keep, not a recommendation for now.

Follow-on: `systemc-hls-interop.md` develops this into three levels: an
SC-HLS *profile* inside fw-hdl, a SystemC emitter engine, and a front end.

## 6. Suggested next steps, in order

1. Fix the array-naming disagreement in `bundles.md` (§3.2). It is small, and
   the spec is wrong today.
2. Write `semantics/subset.md` in the four categories (§3.1).
3. Fold barrier semantics, process-side `peek`, and causal ordering between
   related streams into the `run()` synthesis design before E2/E3 is built
   (§3.3, §3.8, §4.2).
4. Add a stall injector to fw-hdl-dv (§3.4).
5. Design latency back-annotation from the engine overlay into the class
   runtime (§3.5).
6. Use array inference as the user path in the memory-primitive design
   (§3.6). Fixed point when DSP IP comes up (§3.7).
7. Optional: send §4 as public-review comments (your call; outward-facing).
