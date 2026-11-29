# SystemC HLS interoperability: profile, emitter, front end

Builds on `systemc-hls-2.0-review.md` (review of the Accellera SystemC HLS 2.0
public review draft). Status: **analysis / proposal**, nothing built.

## User benefit

- A team can write a block in fw-hdl SV that keeps exactly to SystemC HLS 2.0
  semantics. The block simulates in our runtime and gets our generated
  transactors and testbench. It can still go to any conforming HLS tool,
  because the profile is exactly what lowers to SystemC with nothing lost.
- A team with existing SystemC-HLS IP can bring it into an fw-hdl system and
  get fw-hdl's verification (transactors, UVM/cocotb bridges) without
  rewriting it.
- fw-hdl blocks can use commercial HLS scheduling for untimed code, through an
  engine, until or instead of our own.
- Going beyond the standard (protocol-typed ports, domains, crossings, posted
  calls) stays possible. The profile is a subset users can stay inside for
  portability, not a limit on the language.

## 0. Status

Proposal. It depends on `run()` as a synthesizable proc (`posted-api.md` §3a,
Designed). Q1 is decided: a proc's reset section is the code before its
first wait, for all procs. Q2–Q4 are still open (§5). Parameterization and
the factory are compared in §4a.

## 1. Three levels, one idea

| Level | Direction | What it is |
|---|---|---|
| **P: profile** | SV → SV | A named subset of fw-hdl, plus an `sc_hls` library written in fw-hdl, whose semantics are exactly those of SystemC HLS 2.0 |
| **B: emitter** | Zuspec → SystemC | An HLS-tool engine behind the `Engine` interface. It emits the SystemC HLS subset and takes back RTL plus facts (latency, II) |
| **A: front end** | SystemC → Zuspec | Reads SystemC-HLS designs. The first step reads only the elaborated hierarchy and the `msg_*` ports and wraps the block. Translating the process bodies comes later |

They fit together like this:

- **P is the image of B.** Profile code lowers through B with nothing lost.
- **A's output lands in P.** A translated design is profile code, so it can be
  read, simulated and verified like anything else written in fw-hdl.
- **Code outside P** uses our extensions. It goes through our own engines, or
  B lowers the extensions into profile constructs first (for example, a
  protocol-typed port becomes its transactor plus `msg_*` ports).
- **The architecture rule holds.** Zuspec stays the centre; SystemC is one
  front end and one engine. SystemC-specific rules are made explicit inside
  the adapters and never become Zuspec IR concepts: positional reset, C++
  promotions, the view macros.

## 2. The key observation

SC_CTHREAD semantics are what `posted-api.md` §3a already designs for `run()`:

- A thread woken at a clock edge reads signal values from before the update.
- Its `sc_signal` writes are registers, visible from the next edge.
- That is R1 ("see at *k*, act for *k*+1") and R3 (the registers `run()`
  writes are its state).

The msg_lib channels are not new primitives either. They are vld/rdy/dat
signals plus API code that runs *inside the calling thread* (a modular port,
§7.4). Once a `run()` proc can read and write registers, the whole of `msg_lib`
can be written **as fw-hdl library code**: a bundle, plus task methods that
operate on it from `run()`.

So most of P is either already exact or falls out of building §3a. It does not
need parallel semantics.

## 3. Construct mapping

**Already exact (Spec + Impl):**
- **Combinational `SC_METHOD` → `comb()`.** Our implicit sensitivity to every
  input is what the standard requires users to spell out by hand.
- **Sequential `SC_METHOD` → `step()`.** Reset is handled through
  `reset_state()` or `in_reset()`. Sync or async reset is the domain's
  `style`.
- **`sc_signal` with one writer → `fw_signal`.** The writer rules match. "A
  signal written by a thread is a register, one written by a method is a
  wire" matches our rule that the writing block decides a signal's kind.
- **`sc_in`/`sc_out` → `fw_input`/`fw_output`.** `sc_inout` and resolved
  types are Not Supported there too.
- **Modular port → `fw_bundle`/`fw_mirror`.** The naming rule
  `<member>_<port>` is already ours. For arrays, adopt `<array>_<index>`,
  outermost first; this is review §3.2, and `struct_flatten.py` already does
  it.
- **Several clocks per module.** Each block's domain is inferred from what it
  writes. The SC form `SC_CTHREAD(f, clk.pos())` is a declaration we can
  check against the inferred domain rather than require.

**Exact once `run()` is a proc (posted-api §3a, Designed):**
- **`SC_CTHREAD`/`SC_THREAD` → `run()`.**
  - `wait()` is one tick of the domain, and `wait(N)` is N ticks.
  - Only the five SC infinite-loop forms are allowed. Breaking out of the
    loop, or returning from it, is Not Supported in the profile.
- **Reset section → a derived `reset_state()`** (adopted for all procs, §5
  Q1). The SC rule: code before the
  first `wait()` is reset behaviour, its values must be static constants, and
  the first `wait()` must be statically determinable. Those restrictions are
  what make the reset section *derivable*. The front end evaluates the prefix
  statically and produces the reset values. A loop body before its first
  `wait()` counts as both reset and operational behaviour, so the front end
  duplicates it. **This differs from our R1** ("`run()` starts after reset"):
  see §5 Q1.

**Library to write: `sc_hls` in fw-hdl, dogfooding fw-hdl-dv and GenKit:**

| SC HLS | fw-hdl library realization | Gaps it exposes |
|---|---|---|
| `msg_in`/`msg_out` | Bundle `sc_hls_rv_if #(T)` with members named `vld`/`rdy`/`dat` (giving RTL names `in1_vld` and so on), plus task methods `push`/`pop`/`push_nb`/`pop_nb`/`peek_nb`, and no-op `reset_push`/`reset_pop` | Process-side `peek` (review §3.8). Proc code driving bundle members (§3a R2/R3 must allow outputs, not only internal registers) |
| `msg_channel` (portless, between two threads) | Local `sc_hls_rv_if` signals between two `run()` procs in one component | No new primitive: they are plain registered handshakes. Two registered FSMs meeting on vld&&rdy give one item per cycle |
| `msg_dv_*` | Bundle with vld/dat. The consumer has a one-entry buffer that is overwritten, with an `SC_HLS-401`-style warning | Lossy by definition. Keep `fw_sync_notify` as *our* valid-only primitive; this one exists only to be exact |
| `sync_*` | vld/rdy bundle with no data. `sync()` blocks until the edge where vld&&rdy | **Barrier semantics** for synthesis-time reordering (review §3.3): an IR op that engines must respect |
| `msg_fifo_module`/`_channel` | A `step()` FIFO component with `msg_in`/`msg_out`-shaped bundles | None. It is the first concrete fifo realization (`process-synthesis.md` D-steps) |
| Direct port access | Allowed directly: the bundle members are ordinary signals. Using the API and the pins on one endpoint is reported, like SC_HLS | A profile check |
| `trace_hierarchy` | `+fw_trace` | None |
| `channel_logs` | Register `sc_hls_rv` as a **protocol kit**, so GenKit generates `_txn_listener`, transactions, monitors and the testbench transactors | None. This is also what makes SC HLS designs verifiable with fw-hdl tools for free |
| `rand_stall::set(top)` | A stall policy on the kit's transactors and channels, selected by type or handle and seeded from the run seed | To build (review §3.4) |
| `set_latency_capacity` | Latency and capacity on a channel, taken from engine overlay facts or set by the user | To build (review §3.5) |
| `add_clock_alias`, clock discovery | Not needed: domains | None |
| Diagnostics `SC_HLS-101/102` | 101 has no equivalent (reset is automatic). 102 ≈ `FW-E-WRITE-MULTI`, plus an "endpoint used from two procs" rule | Check the proc-ownership rule (review §3.9) |

**Views:**
- **`sim_view_tag`:** our class runtime running the library.
- **Synthesis view:** our lowering, or B.
- **`tlm_view_tag`:** a queued connection realization (`posted-api.md`
  forward/latched/queued), selected *explicitly*. It changes buffering, so it
  is observable and must not be offered under the factory-override "not
  observable" contract. The profile should mark it as a differently-timed
  view, which is more honest than the standard is.

**Ordering contract for synthesis:**
- The standard's rule, "each endpoint transfers the same value sequence, and
  the process's data dependencies are kept", is our E2, with rendezvous as a
  barrier. Record it in Zuspec IR as the relation on each endpoint plus
  barrier ops, so any engine (ours, XLS, B) is held to the same rule.
- Our causal ordering between related streams is the extension, and it
  addresses the deadlock gap (review §4.2).

**Memories:**
- The SC model: an array, ports inferred, port muxes inserted. That is
  derivable, so adopt it as the user path (review §3.6).
- **Not a match:** sharing an array across modules by passing a reference in
  a constructor. fw-hdl communicates only through ports. The profile
  equivalent is a memory owned by the parent, with an inference pass that
  generates a `fw_mem_if`-style bundle for each user child and puts the mux in
  the parent. It is the same effect, derived, with no reference to break the
  hierarchy.
- SC leaves multi-process access non-deterministic (§7.5.2). The profile
  should be stricter: report it, or require an arbitration we define. Being
  exact here would mean copying a defect.

**Types:**
- In P, arithmetic is SystemVerilog's, because the host language is SV. That
  is fine: SystemC HLS semantics are about processes, communication and
  timing, not C++ integer promotions. Promotions matter only at A and B, where
  the adapters make them explicit casts.
- **Fixed point is the real gap.** It needs a Zuspec fixed-point type, with
  SystemC's `o_mode`/`q_mode` taxonomy taken unchanged (review §3.7), and an
  SV library type (a class parameterized by `W`, `I`, `Q`, `O`, or packed type
  plus functions).

## 4. Work, in dependency order

1. **`run()` as proc** (posted-api §3a, R1–R4, lowered to an FSM). This is on
   our critical path anyway. Make sure R2/R3 allow a proc to drive outputs and
   bundle members, not only internal registers.
2. **Reset-prefix rule** (Q1), and process-side `peek`.
3. **`sc_hls` library + protocol kit**: rv, dv, sync, fifo, channel, with
   conformance scenarios.
   - The sim-view timing must be checked against the reference
     implementation.
   - The standard does not define how many cycles `push`/`pop` take or how
     consecutive operations overlap in the sim view ("throughput-accurate" is
     left undefined), so "exact" means "matches the reference implementation"
     until the standard says more. That gap is worth a review comment.
4. **Profile checker**: `--profile sc-hls`, reporting constructs outside P
   with stable IDs, in the style of the ZDS checkers.
5. **Barrier op and E2 relation in Zuspec IR.**
6. **B emitter**, verified by co-simulating the emitted SystemC
   (`/tools/systemc/3.0.0` + reference msg_lib) against the class runtime.
   First tool target: an open-source SystemC synthesizer if one is usable
   (for example, Intel's ICSC; check its current state). Commercial tools
   come when available. The installed Vitis HLS is believed to have dropped
   SystemC input.
7. Memory inference, then fixed point.
8. **A**: first the hierarchy and port reader that wraps the block, then body
   translation if there is demand.

## 4a. Parameterization and the factory: SC HLS has neither in our sense

This is fw-hdl's clearest advantage over the standard, and the place where
the profile is "beyond" without being incompatible.

### What SC HLS 2.0 offers

- **Compile-time templates only.** Supported:
  - templated modules (§5.1), with type, non-type and template-template
    arguments (§16.3);
  - `constexpr` and `if constexpr` ("template-based hardware generation",
    §12.4.1);
  - static loops in constructors (§5.4);
  - `sc_vector` sized by a constant (§7.6).

  Every value that varies is a template argument, so every distinct value is
  a distinct C++ type.
- **No elaboration-time values.** §5.4 lists the supported constructor forms:
  `SC_CTOR`, `(const sc_module_name&)`, and `(const sc_module_name&, array
  references)`. A constructor that takes a depth or a mode is outside the
  list, so it isn't portable. Control flow in a constructor must use
  constant expressions.
  - `before_end_of_elaboration` and `end_of_elaboration` are Not Supported
    (§5.6), so there are no build/connect phases.
  - A parent configures a child only through template arguments.
- **No factory.** The things a factory needs are outside the subset:
  - a run-time registry (`std::map`, `std::string` and `std::function` are
    not in §17.1, which lists only console I/O, file streams, type traits
    and `std::array`);
  - dynamic types (virtual calls only when the dynamic type is static,
    §14.10.3; no `dynamic_cast` or `typeid`, §11.3–11.4);
  - pointer values used as data (§10.3.1).

  Accellera's own configuration and substitution tools, SystemC CCI
  parameters and the UVM-SystemC factory, depend on exactly those features.
  So they can't reach the synthesizable part of a design.
- **Substitution means threading a template parameter through the
  hierarchy.** The standard shows this itself. Its one substitution need,
  choosing a view, is met by a trailing `ViewTag` template parameter. Then
  "a design templated on `ViewTag` can be instantiated in either view"
  (§18.9), which means every module between the top and the channel must be
  templated on it. Otherwise a global macro picks one view for everything
  (§18.2). There is no "replace X under this path with Y" without editing
  every intermediate class.
- **No parameterized RTL contract.** The output-structure rules cover port
  naming only. Nothing says whether a template becomes one parameterized
  Verilog module or one module per specialization. In practice HLS tools
  produce specialized modules with mangled names.

### What fw-hdl offers (Spec + Impl; `semantics/params.md`, `elaboration.md`, `core-layer1.md` §6.6)

- **Shape and configuration are split.**
  - Class parameters carry only what reaches a signal's type, the *shape*.
  - Everything else is a `params_t` value resolved at build: counts,
    depths, modes, child parameters, conditional structure, and the choice
    of realization.
- **Configuration from a distance.** An override is a path glob plus a
  params type plus a set or edit action. It is registered by an ancestor or
  globally, and resolved in a defined order (default → creator → override
  → global → init). Intermediate classes are not edited.
  - Mistakes are diagnosed: `FW-E-PARAM-LATE`, `FW-W-PARAM-UNUSED`.
  - The source of each field is recorded (`param_src` in the netlist).
- **Realization choice.** A constructor factory stored in params is a typed
  handle that creates some subclass of `B`, checked by `FW-E-PARAM-CTOR`.
  Overrides can swap it anywhere in the tree.
- **Parameterized RTL.** A class with parameters, loops and conditionals
  emits as one parameterized Verilog module, with generate `for` and
  generate `if`. It falls back per specialization, with `FW-I-EMIT-SPEC`,
  only when structure depends on data outside the parameterizable subset or
  on a factory choice.

### Consequences for the three levels

- **P (profile): allow all of it.** Params, overrides and factories are
  elaboration features. They are fully resolved before any hardware
  semantics apply, so using them can't make a design's SC HLS behaviour
  inexact. The profile restricts *process and channel semantics*, not
  elaboration. That makes this the cleanest example of going beyond the
  standard while staying compatible with it.
- **B (emitter): resolve, then specialize.** The SystemC side has no
  elaboration-time values or factory, so the emitter works from the
  elaborated design. Each realization chosen by a factory becomes its
  concrete module class. A shape class parameter becomes a template
  parameter. A `params_t` field becomes a template non-type argument, since a
  constructor argument isn't portable.
  - **Cost:** RTL that comes back through an HLS tool is per specialization,
    not one parameterized module per class.
  - **Mitigation:** send only proc bodies through B, which are leaves. Our
    own lowering keeps the structural hierarchy parameterized around the
    opaque HLS blocks, so a `fifo_chain #(N)` of HLS-built stages is still
    one parameterized module with a generate loop.
- **A (front end): un-templatize.** Taking SystemC in, a template value
  argument that reaches a port or signal type becomes a class parameter.
  One that only drives counts, loops or conditions becomes a `params_t`
  field. A template type argument that selects an implementation (the
  policy pattern, `ViewTag`) becomes a constructor factory. The imported
  design then gains overrides and parameterized RTL that it never had in
  SystemC. "Bring your SystemC IP into fw-hdl and it becomes configurable"
  is a concrete benefit to users.

### Review comment candidates

1. The output-structure clause should say what a template module produces:
   one parameterized RTL module or one per specialization. It should also
   say how specialized modules are named, so integrators can rely on the
   names.
2. Constructors that take elaboration-time scalar arguments should be
   allowed when the arguments are constant at elaboration, not only at
   compile time. Tools already elaborate by running constructors.
3. The `ViewTag` threading shows the need for a substitution mechanism. A
   synthesizable, statically resolved factory or override facility would
   meet it without templating every module.

## 5. Open questions (yours)

- **Q1 Reset of `run()`. DECIDED 2026-11-28: (b), everywhere.** Code before a
  proc's first wait is its reset section. It runs during reset, its values
  must be statically determinable, and the front end derives the proc's
  reset values from it, so users don't write `reset_state()` for procs.
  This replaces processes.md R1 ("`run()` starts after reset") for procs.
  Follow-up: amend `posted-api.md` §3a and `processes.md` R1–R3. Open
  details: whether a bench `run()` outside the synthesizable subset (R4)
  keeps the old rule; and which diagnostic covers a reset section that isn't
  static.
- **Q2 Where the library lives.** Candidates are `fw-hdl-spec/std/sc_hls`,
  or a separate package (`fw-hdl-sc-hls`) so the std stays ours.
- **Q3 Exactness target.** Match the reference implementation's sim-view
  cycle timing exactly, or only the standard's normative contract (value
  sequences and blocking behaviour)? Exact is more useful for co-simulation
  with B, but ties us to code that isn't normative.
- **Q4 Whether to send review comments** (review §4), including "define the
  sim-view cycle timing". Outward-facing.
