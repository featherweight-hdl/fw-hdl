# Elastic to fixed-latency lowering: how compilers and HLS tools do it

Scope: tools that lower dynamically scheduled (handshake, elastic or latency-insensitive) descriptions to statically scheduled, fixed-latency hardware, or mix the two. The angle throughout is what an IR-based compiler (Zuspec IR / zuspec-synth) lowering a G-form source (guarded actions over ready/valid channels) could reuse. Most quantitative results come from FPGA evaluations and are marked "FPGA".

Research budget note: about 25 tool calls. Primary papers were read in full text for DSS (FPGA'20), static islands (FPGA'22), Calyx (ASPLOS'21) and Piezo (arXiv 2023). The other sources were read through abstracts, docs pages or search summaries, which are marked where relevant. Catapult, Stratus, PipelineC, Spatial and TAPA were not researched; see Gaps.

---

## 1. Dynamatic and its successors (EPFL, ETH, Imperial): DSS/DASS, static islands, removing spurious dynamism, buffer placement, LSQ minimisation, formally verified rewrites

### Takeaway
This line of work has two complementary ways to get from elastic to static. (a) Carve out **static islands**: code regions with constant latency and constant II. Schedule them with a conventional static scheduler (Vivado/Vitis HLS) and wrap them in a handshake wrapper. A shift register of valid bits tracks bubbles, and clock-enable carries backpressure. (b) Keep the circuit dataflow but **prove that some handshake behaviour never happens** (by model checking, or by LP-based latency/occupancy balancing), then replace the generic handshake logic with simpler local controllers. Reported FPGA gains: about 3.8x less area with +13% performance (static islands vs. fully dynamic), and up to 51% fewer LUTs / 53% fewer FFs (model-checking-based removal) with no loss of performance.

### Cited Findings
**DSS: "Combining Dynamic & Static Scheduling in HLS" (Cheng, Josipović, Constantinides, Ienne, Wickerson; FPGA 2020), FPGA results**
- Headline: DSS gets "74% of the area savings" of switching DS to SS and "135% of the performance benefits" of switching SS to DS. Over the benchmarks, pure DS was 23% faster than SS but used 182% more area, while DSS was 75% faster than SS and used only 40% more area. — [Cheng et al., FPGA 2020 PDF](http://johnwickerson.github.io/papers/dss_fpga20.pdf)
- Where it helps most, per the paper: (1) run-time information can improve throughput; (2) at least one region has constant or low-variability latency; (3) that region offers resource sharing. — [FPGA 2020](http://johnwickerson.github.io/papers/dss_fpga20.pdf)
- The authors credit Carloni's encapsulation of static modules into latency-insensitive systems as their integration philosophy. — [FPGA 2020](http://johnwickerson.github.io/papers/dss_fpga20.pdf)
- **Wrapper mechanism (directly reusable):**
  - The SS block does *not* stall waiting for input. It keeps running, and invalid inputs ("bubbles") flow through the pipeline.
  - A shift register of length ⌈latency/II⌉ records the validity of each accepted input. It shifts on `ap_ready`, and the oldest bit qualifies `ap_done`/`ap_vld` to produce the output `valid`.
  - Multiple inputs are synchronised by a dataflow `join`. Each output gets its own valid (`ap_vld` AND the oldest bit).
  - Upstream backpressure: `ap_ready` drives the wrapper's `ready`.
  - Downstream backpressure: the SS block is frozen with `ap_ce = 0` when the next output is valid and the successor is not ready, because an SS output is only valid for one cycle.
  - Memory shared between SS and DS parts is a separate problem; the DS side uses LSQs.
  - [FPGA 2020](http://johnwickerson.github.io/papers/dss_fpga20.pdf)
- II selection for the SS part: there is no benefit from an II below the rate the DS surroundings can sustain. In one example, raising II from 5 to 7 cut LUTs by 28% at a 39% latency increase. — [FPGA 2020](http://johnwickerson.github.io/papers/dss_fpga20.pdf)
- Journal version "DASS" in IEEE TCAD vol. 41 no. 3 (2022), pp. 628–641. The prototype uses Vivado HLS and Dynamatic and is open source. — [Imperial Spiral record](https://spiral.imperial.ac.uk/entities/publication/98341ad1-c496-4890-8750-bfb054987843)

**"Finding and Finessing Static Islands in Dynamically Scheduled Circuits" (Cheng, Wickerson, Constantinides; FPGA 2022), FPGA results**
- Average **3.8x area reduction with +13% performance** compared to fully dynamically scheduled circuits, close to the optimum found by exhaustive enumeration of island choices. — [Cheng et al., FPGA 2022 PDF](http://johnwickerson.github.io/papers/jianyi_FPGA22.pdf)
- **Static-amenability conditions:**
  - (1) There is no data-dependent control flow, or all control paths have the same throughput.
  - (2) Loops have no inter-iteration dependence, or only constant-distance dependences.
  - Formalised for a loop as C0 = ¬B_br ∧ (D_cst ∨ ¬D_inter).
  - Plus tool conditions: a single or mergeable loop nest, constant bounds and steps, affine indices (Vitis), and no LSQ shared with other loops (DASS).
  - Loops with branches use a probabilistic performance model ("loss factor"; maximum estimate error 0.5% in their example) to decide SS vs DS.
  - [FPGA 2022](http://johnwickerson.github.io/papers/jianyi_FPGA22.pdf)
- Islands are built at two levels: whole loops first; otherwise subgraphs (groups of instructions) of the dataflow graph. — [FPGA 2022](http://johnwickerson.github.io/papers/jianyi_FPGA22.pdf)
- **Offset-aware wrapper:**
  - The original DASS wrapper joins all inputs (every offset = 0).
  - The new wrapper uses per-input offsets: the cycles from start until an input is first used. A shift register counts each offset and drives that input's handshake only when the island needs it, which raises throughput when an island sits in a loop with carried dependences.
  - Its three parts are zero-offset ports, positive-offset ports, and a backpressure interface via clock enable `ce`.
  - [FPGA 2022](http://johnwickerson.github.io/papers/jianyi_FPGA22.pdf)
- Example table row: Vitis HLS 1614 LUT / 12327 cycles / 120 MHz; Dynamatic 21290 LUT / 6079 cycles / 90 MHz; static islands 2860 LUT / 6703 cycles / 106 MHz. — [search excerpt of FPGA 2022 table](http://johnwickerson.github.io/papers/jianyi_FPGA22.pdf)

**Removing handshake inside the dataflow circuit (ETH Zurich, Josipović group)**
- "Eliminating Excessive Dynamism of Dataflow Circuits Using Model Checking" (Xu, Murphy, Cortadella, Josipović; FPGA 2023).
  - Formal proofs establish "the absence of particular behavioral scenarios", and those proofs are used to "replace the generic dataflow logic with simpler and cheaper control structures".
  - Results: LUT reduction up to 51% and FF reduction up to 53%, with "all performance benefits of dynamic scheduling" retained (FPGA).
  - [SemiEngineering summary](https://semiengineering.com/using-formal-verification-to-optimize-hls-produced-circuits-eth-zurich); [ACM DL](https://dl.acm.org/doi/10.1145/3543622.3573196)
- "Suppressing Spurious Dynamism of Dataflow Circuits via Latency and Occupancy Balancing" (Xu, Josipović; FPGA 2024, pp. 188–198).
  - Problem: transient, spurious stalls and irregular data exchanges block systematic handshake removal.
  - Method: an LP that balances latency and occupancy so that exchanges become periodic and predictable, which lets "simple local controllers" replace the handshake logic.
  - Outcome: where dynamism is unnecessary, the result roughly matches standard (static) HLS. Where it helps, area can be traded for performance.
  - [ETH Research Collection](https://www.research-collection.ethz.ch/handle/20.500.11850/670486)
- "ElasticMiter: Formally Verified Dataflow Circuit Rewrites" (Elakhras, Xu, Erhart, Ienne, Josipović; ASPLOS 2025) covers formally verified rewrites that simplify dataflow circuits. — [EPFL LAP PDF](https://www.epfl.ch/labs/lap/wp-content/uploads/2026/03/ElakhrasMar25-ElasticMiter-Formally-Verified-Dataflow-Circuit-Rewrites-ASPLOS25.pdf)

**Buffers and memory**
- "Shrink It or Shed It! Minimize the Use of LSQs in Dataflow Designs" (Josipović, Bhattacharyya, Guerrieri, Ienne; ICFPT 2019). It infers memory ordering from CFG/DFG topology to shrink or remove load-store queues, reporting area and performance gains on C benchmarks (FPGA). Note: this is about LSQs, not handshake removal. — [EPFL Infoscience](https://infoscience.epfl.ch/handle/20.500.14299/172594)
- MapBuf (ICCAD 2023) is Dynamatic's buffer-insertion algorithm that folds technology mapping into its timing constraints. It is a MILP solved with Gurobi. — [MapBuf docs](https://mapbuf.readthedocs.io/en/stable/introduction.html)
- Resource sharing in dataflow circuits (Josipović, Marmet, Guerrieri, Ienne; FCCM 2022) reports DSP reductions of up to 81% (FPGA). — [FCCM22 PDF](https://dynamatic.epfl.ch/papers/FCCM22_Resource_Sharing.pdf)

### Inferences
- The DSS/static-island wrapper is a direct template for a G-form compiler lowering a fixed-latency region inside an elastic context. Run the region free (with no stall on missing input), carry a valid bit-vector of depth ⌈L/II⌉ (equivalently, a valid bit per pipeline stage), and handle downstream backpressure by a global stall/clock-enable (or by a skid FIFO; see section 5). Zuspec IR could represent this as a "static region" node with latency, II and per-port offsets, plus a generic wrapper lowering.
- The static-amenability conditions (constant latency on every path, constant-distance carried dependences, no shared dynamic memory) map naturally to G-form. A guarded action whose guard depends only on channel availability, and not on data, and whose body has fixed latency is a static-island candidate. Data-dependent guards or variable-latency submodules keep it dynamic.
- The ETH approach (prove the absence of stall scenarios, then simplify) is the closest analogue to "prove ready is always 1 and remove it". An IR compiler could cheaply approximate it with structural analysis (balanced reconvergent paths, sufficient buffer capacity) before reaching for a model checker.

### Gaps
- The exact properties checked in FPGA'23 (for example "this channel is never back-pressured" or eager-fork synchronisation), the model checker used, and how it scales could not be verified; the ACM DL returned 403. The full text should be read before relying on it.
- No numeric results were obtained for the FPGA'24 latency/occupancy balancing paper (the abstract page has none).
- I did not find a published Dynamatic pass literally named "elastic pass removal". The removal work appears to be the ETH FPGA'23 and FPGA'24 papers above.
- I did not find work on formal verification of the end-to-end dynamic HLS flow beyond ElasticMiter (rewrites); this was not researched further.

---

## 2. Calyx, Piezo (static Calyx), Filament, CIRCT dialects

### Takeaway
Calyx began dynamic-first, with go/done handshakes on every group. It added (a) a best-effort *latency-sensitive* pass driven by `"static"=n` annotations, which ignores `done` and uses a counter FSM (1.43x speedup, no area penalty), and (b) latency inference. Piezo (2023–24) made static a *semantic refinement* in the IL: there are static groups with relative timing guards, a promotion pass with size heuristics, and dynamic wrappers around static islands. This gives 1.67–2.5x cycle speedups (FPGA). Filament goes fully static, with timeline types. CIRCT's Pipeline dialect models valid-and-stall static pipelines. I found no CIRCT pass that converts Handshake to static.

### Cited Findings
**Calyx (Nigam, Thomas, Li, Sampson; ASPLOS 2021)**
- Default `CompileControl` generates latency-insensitive FSMs. The cost is "additional hardware and additional execution cycles required to coordinate with the interface signals". — [Calyx paper, arXiv 2102.09713](https://arxiv.org/pdf/2102.09713)
- The `Sensitive` pass is best-effort and bottom-up. When all nested groups carry `"static"` latencies, it generates a self-incrementing counter FSM, enables each group for its latency window, and **ignores the groups' done signals**. It then emits a `"static"` attribute for the composite group (seq/par/if) and otherwise falls back to the latency-insensitive compile. — [Calyx paper](https://arxiv.org/pdf/2102.09713)
- Effect on the Dahlia-to-Calyx compiler: "reduces execution time on average by 1.43× without significantly changing the resource usage" (FPGA). — [Calyx paper](https://arxiv.org/pdf/2102.09713)
- Latency inference rule: if a group's `done` equals a component's `done` and the group sets the component's `go` to 1, the group inherits the component's latency. Groups with data-dependent latency (for example sqrt) simply omit annotations. — [Calyx paper](https://arxiv.org/pdf/2102.09713)
- Calyx's authors claim that fluidly mixing latency-sensitive and latency-insensitive compilation in one IL is unique; prior systems were "either everything is statically timed [...] or nothing is". — [Calyx paper](https://arxiv.org/pdf/2102.09713)

**Piezo: "Unifying Static and Dynamic Intermediate Languages for Accelerator Generators" (Cornell; arXiv 2312.16300, Dec 2023; final venue not verified)**
- Motivation: `@static(n)` is a hint that passes may erase, so every optimisation had to treat it pessimistically. Piezo makes static constructs **semantic refinements** of their dynamic counterparts (a subset of behaviours), so dynamic-correct code stays correct once promoted. — [Piezo arXiv](https://arxiv.org/html/2312.16300v1)
- Static control latencies: seq = sum, par = max, if = max, repeat n = n·|c|. There is **no static while**. Static groups use relative guards such as `%[0:3]`. — [Piezo](https://arxiv.org/html/2312.16300v1)
- Compilation:
  - (1) Collapse control bottom-up into one static group, shifting guards by cumulative latency. A static `if` latches its condition in a register on cycle 0.
  - (2) Instantiate a counter 0..n−1 that resets automatically; a guard `%[j:k]` becomes `j ≤ f < k`. Back-to-back reruns lose no cycle.
  - (3) Insert a dynamic go/done wrapper when the parent is dynamic. A `while` with a static body is wrapped whole, removing the per-iteration overhead.
  - **Static-parent / dynamic-child composition is rejected.**
  - [Piezo](https://arxiv.org/html/2312.16300v1)
- Promotion heuristics: a minimum island size (default 1) because each island costs a wrapper plus a counter, and a maximum island cycle count (default 4096) because long islands need wide FSM registers. Schedule compaction (ASAP reordering by data dependence) is also applied, for example 22 to 11 cycles. Cell sharing uses cycle-level live ranges across the static/dynamic boundary. — [Piezo](https://arxiv.org/html/2312.16300v1)
- Results (FPGA, Alveo U250):
  - Polybench: promotion + sharing gives 1.67x geomean cycle speedup at 0.96x LUTs. Schedule compaction gives 2.5x cycles at 1.02x LUTs and 1.47x registers.
  - 16×16 systolic array: 52 cycles at 270 MHz, vs 248 cycles at 250 MHz for dynamic Calyx.
  - Packet scheduler: only marginal change (143 to 137 cycles per push).
  - 11 of 30 Polybench programs failed in the frontend.
  - [Piezo](https://arxiv.org/html/2312.16300v1)
- The Calyx compiler has `static_promotion` and `promotion_analysis` passes ("promote dynamic control programs to static when possible"). — [static_promotion.rs](https://docs.calyxir.org/source/src/calyx_opt/passes/static_promotion.rs.html); [promotion_analysis.rs](https://docs.calyxir.org/source/src/calyx_opt/analysis/promotion_analysis.rs.html); [Calyx static docs](https://docs.rs/crate/calyx/latest/source/docs/lang/static.md)

**Filament (Nigam, Azevedo de Amorim, Sampson; PLDI 2023)**
- Timeline types describe the clock-cycle intervals during which a signal is available or required. The type system is proven sound against a log-based hardware semantics. Filament targets statically scheduled pipelines and can type the interfaces of generator outputs; it found interface bugs in Aetherling designs. The paper claims fewer resources and higher frequencies than generator-produced designs. — [Filament arXiv 2304.10646](https://arxiv.org/abs/2304.10646)
- A 2026 LATTE paper extends timeline types with scheduler-determined "?" parameters to unify RTL and HLS design. — [LATTE'26 paper](https://capra.cs.cornell.edu/latte26/paper/latte26-final17.pdf)

**CIRCT**
- `HandshakeToHW` lowers the Handshake dialect (elastic dataflow) directly to HW. `CalyxToHW` is a separate path. — [HandshakeToHW.cpp](https://circt.llvm.org/doxygen/HandshakeToHW_8cpp_source.html); [CalyxToHW.h](https://circt.llvm.org/doxygen/CalyxToHW_8h_source.html)
- The Pipeline dialect has `pipeline.unscheduled` and `pipeline.scheduled` forms:
  - A `stall` input "would typically connect to the clock-enable input of the stage-separating registers".
  - An optional per-stage `stallability` array marks which stages can stall.
  - `go` propagates through the stages as the stage valid.
  - The design targets II = 1; head-of-pipeline backpressure is "planned but not yet supported".
  - An implicit `!stalled` gate heads each register's clock-gate hierarchy.
  - [CIRCT Pipeline dialect](https://circt.llvm.org/docs/Dialects/Pipeline/)

### Inferences
- Piezo is the closest IR-level precedent for Zuspec: (1) static as a refinement, so promotion is always sound; (2) bottom-up latency inference; (3) island-size and maximum-latency heuristics; (4) a generic static-in-dynamic wrapper; (5) a ban on dynamic-inside-static. A G-form compiler can mirror this. Mark actions and channel endpoints with optional fixed latency/II, promote maximal static subgraphs, and wrap the boundaries.
- The CIRCT Pipeline dialect's "valid travels with data, stall = clock enable, optional per-stage stallability" is exactly the target form for a statically scheduled G-form region that still tolerates downstream backpressure. Marking stages non-stallable corresponds to the "free-running + skid" form (section 4–5).
- Calyx's experience suggests making latency a **semantic** property in the IR, not a hint, so that later passes don't have to treat it conservatively.

### Gaps
- I did not find a CIRCT pass that converts Handshake regions to static pipelines (or to Calyx static). Whether one exists in current CIRCT is unverified.
- Filament's quantitative results (exact LUT/MHz numbers) were not retrieved.

---

## 3. Bluespec, Kôika, Chisel, XLS procs and channels

### Takeaway
Bluespec compiles rules over FIFOs into a **one-cycle static schedule**. The compiler uses a conflict matrix (CF/SB/C relations) of primitive methods to choose which rules may fire together; implicit conditions (FIFO notFull/notEmpty) become `CAN_FIRE` terms, and FIFO type (pipeline, bypass, CF) sets intra-cycle ordering. The handshake does not disappear; it becomes combinational enable logic. Kôika replaces static conflict analysis with a user priority order plus dynamic per-cycle aborts. XLS has a *proposal* (synchronous procs) to eliminate ready/valid entirely when send/receive predicates are predictable and II = 1. Feed-forward channels become wires or pipeline registers, and loop-back channels become initialised registers.

### Cited Findings
- **Bluespec / Hoe and Arvind.** "Operation-Centric Hardware Description and Synthesis" (Hoe and Arvind, IEEE TCAD 2004; slightly before the 2005 window but foundational) is the formal basis of rule scheduling. Hoe's compiler had built-in registers, arrays and FIFOs. — [Hoe & Arvind TCAD 2004 PDF](https://www.cs.ox.ac.uk/people/bernard.sufrin/personal/HANDEL/Operation-centric_hardware_description_and_synthesis.pdf); [Rosenband & Arvind memo](https://csg.csail.mit.edu/pubs/memos/Memo-468new/p05-1-rosenband.pdf)
- FIFO `enq`/`deq` carry the implicit conditions notFull/notEmpty. — [Arvind 6.827 notes](https://ocw.mit.edu/courses/6-827-multithreaded-parallelism-languages-and-compilers-fall-2002/da87b9d1ffa07640dd81ed2a01b21402_L17Bluespec1Print.pdf)
- FIFO types: a **pipeline FIFO** lets enq to a full FIFO proceed if deq happens in the same cycle. A **bypass FIFO** lets deq from an empty FIFO proceed if enq happens in the same cycle. Both need EHRs. — [Arvind OPLSS 2018 slides](https://www.cs.uoregon.edu/research/summerschool/summer18/lectures/L3-BSV_ConcurrencyAndSemantics.pdf)
- The conflict matrix is defined for primitive-module methods and **derived** for all other modules. CF = "conflict free and do not affect each other". A two-element CF FIFO built from EHRs allows concurrent enq/deq when it is neither full nor empty. — [MIT 6.175 L07](https://csg.csail.mit.edu/6.175/lectures/L07-Conflict-Matrix.pdf)
- Hoe and Arvind's original scheduler was restricted to avoid long combinational paths. Bluespec Inc. added RWire and similar constructs to work around this. — [Rosenband & Arvind](https://csg.csail.mit.edu/pubs/memos/Memo-468new/p05-1-rosenband.pdf)
- **Kôika** (Bourgeat, Pit-Claudel, Chlipala, Arvind; PLDI 2020):
  - Rules plus an explicit priority scheduler (`r1 |> r2 |> ...`). Each rule runs once per cycle unless it conflicts; conflicts are resolved by priority, and a rule can **fail dynamically** and revert.
  - One-rule-at-a-time semantics is proven in Coq, with a verified compiler to circuits.
  - Port-0/port-1 annotations select bypass vs pipelined FIFO behaviour.
  - Cuttlesim (ASPLOS 2021) compiles to readable cycle-accurate C++ and can report which rules fail and why, for example back-pressure from pipelining mistakes.
  - [Kôika GitHub](https://github.com/mit-plv/koika); [PLDI 2020 paper](https://people.csail.mit.edu/bthom/pldi20.pdf); [Cuttlesim ASPLOS'21](https://people.csail.mit.edu/bthom/asplos21-1.pdf)
- **Chisel.** `Decoupled` = ready + valid + bits, with transfer on `fire`. `DecoupledIO` gives no guarantee about deasserting ready/valid. `IrrevocableIO` is a convention (bits stable while valid && !ready) that is not checked. The fetched page did not cover `Valid`/`ValidIO`. — [Chisel interfaces doc](https://www.chisel-lang.org/docs/explanations/interfaces-and-connections)
- **XLS.** Abstractly, channels are infinite-depth FIFOs with flow control, and receive can be blocking or non-blocking (the latter returns a valid bit). — [XLS IR semantics](https://google.github.io/xls/ir_semantics/)
- **XLS synchronous procs** (design doc, a *proposal* based on synchronous dataflow):
  - "Channel flow control (ready and valid signals) and the associated logic can be eliminated" when:
    - send/receive predicates are predictable (simplest case: unpredicated, or a predicated send and receive that always fire together), and
    - every proc has II = 1.
  - All procs are scheduled in one global formulation. A feed-forward channel becomes a wire (same stage) or pipeline register(s) (different stages). A loop-back channel becomes a register (or FIFO) initialised to the channel's initial value, and its send-to-receive schedule distance must be less than its number of initial values.
  - Limitations:
    - All inputs are assumed valid and all outputs ready every cycle.
    - Bubble flow control is only a possible extension.
    - Differing predicates risk data loss.
    - Mixed II is TBD.
    - Embedding in an async system may deadlock.
    - Non-blocking receives are excluded from the equivalence guarantee.
  - [XLS synchronous procs](https://google.github.io/xls/design_docs/synchronous_procs)
- XLS channels are by default implemented with a FIFO-based ready/valid/data interface and allow backpressure. — [XLS what is a proc](https://google.github.io/xls/tutorials/what_is_a_proc)

### Inferences
- For G-form (Bluespec-like rules over FIFOs), Bluespec shows the baseline. Rules over FIFOs already compile to a static one-cycle schedule, and the "dynamic" part reduces to per-cycle `CAN_FIRE`/`WILL_FIRE` logic driven by FIFO full/empty. Lowering to fixed latency therefore means **proving that those implicit conditions are constant (or periodic)** and then folding them away. With a FIFO of capacity ≥1 between producer and consumer rules that both always fire, a CF/pipeline FIFO plus the guarantee that the consumer always deqs makes `notFull` constant-true after reset. The FIFO then collapses to a register stage, and the conditions disappear.
- The XLS synchronous-procs conditions (unpredicated or co-predicated send/recv, II = 1, global schedule, loop-back channels as initialised registers) are a crisp, reusable static-ization criterion for a channel network. They port directly to G-form: actions that always fire, channels whose producer and consumer fire together. Treat them as the "fully static" case and keep handshakes elsewhere.
- Kôika's priority schedule plus dynamic aborts is the opposite direction (more dynamism per cycle). It matters as a semantic reference for one-rule-at-a-time correctness when rules are merged into a static pipeline.

### Gaps
- I could not verify from XLS docs whether XLS today implements *single-value* vs *streaming* channels with `flow_control=none`, channel FIFO depth 0 (wire), or input/output flop kinds (skid, zero-latency). The fetched IR-semantics page doesn't cover them, so the XLS codegen docs or source must be checked. Whether synchronous procs has shipped is also unverified.
- The Bluespec Reference Guide's precise scheduling and urgency/`-aggressive-conditions` behaviour was not fetched.

---

## 4. Vitis HLS dataflow and streams, Catapult/Stratus, PipelineC, Spatial, TAPA

### Takeaway
Vitis HLS exposes the elastic-to-static spectrum as pipeline styles: `stp` (stall pipeline, the default and smallest, with high-fanout enable), `flp` (flushable), and `frp` (free-running, flushable, bubbles through, enable fanout removed, FIFOs on blocking outputs). It also exposes `ap_ctrl_none` to delete block-level handshakes. FRP is the commercial equivalent of "valid-only pipeline plus skid at the boundary".

### Cited Findings
- **Pipeline styles:**
  - `stp` stalls when input is unavailable, is not flushable, and drives high-fanout register enables that can cause timing-closure problems. It is the default and typically lowest in resources.
  - `flp` keeps advancing the stages after input stops and is auto-selected for `hls::task`.
  - `frp` "removes the blocking-signal connections to register enables" (improves timing and wire length). It is fully flushable and lets invalid transactions bubble through. Its costs are FIFO buffers on blocking outputs (area) plus output mux delay.
  - `frp` is allowed only inside a DATAFLOW region and needs at least one blocking I/O (stream or ap_hs). The tool auto-selects `frp` when pipeline control has high fanout and the requirements are met.
  - [UG1399 Flushing Pipelines and Pipeline Types](https://docs.amd.com/r/en-US/ug1399-vitis-hls/Flushing-Pipelines-and-Pipeline-Types)
- **`ap_ctrl_none`:** `ap_start`/`ap_idle`/`ap_ready`/`ap_done` are tied high and optimised away ("block without control signals as used in data driven kernels"). This may prevent C/RTL co-simulation, which requires no sequential FSM or non-`ap_ctrl_none` dataflow above it. — [UG1399 Block-Level Control Protocols 2025.1](https://docs.amd.com/r/2025.1-English/ug1399-vitis-hls/Block-Level-Control-Protocols)
- **FIFO sizing** for HLS dataflow is an active area. FIFOAdvisor (2025) is a DSE framework for automated FIFO sizing of HLS designs. — [FIFOAdvisor arXiv 2510.20981](https://arxiv.org/html/2510.20981v1)

### Inferences
- Vitis FRP confirms that a production tool considers "free-run the pipeline and carry valid per stage, absorb backpressure in an output FIFO" worth automating when enable fanout hurts timing. Its precondition (a dataflow region with stream I/O) corresponds to a G-form region bounded by channels.

### Gaps
- **Not researched (tool-call budget):** Catapult (Siemens) channel/handshake handling (ac_channel, pipeline stall modes), Cadence Stratus, PipelineC (auto-pipelined, valid-only style), Spatial (Stanford; static vs. streaming controllers), and TAPA (UCLA; task-parallel FPGA HLS with stream FIFOs). Follow-up work is needed before making claims about these.

---

## 5. Proving ready ≡ 1 (or valid ≡ 1 after warm-up) and removing it; valid-only pipelines with skid/credit at the boundary

### Takeaway
No surveyed tool publishes a pass that simply "proves `ready` is constant 1 and deletes it" in that exact form. The closest are four approaches. (1) ETH's model-checking and LP balancing work, which proves the absence of stall scenarios and swaps handshake logic for simple controllers. (2) XLS synchronous procs, which removes flow control by construction under predictability conditions. (3) Skid-buffer pipeline control in HLS (Guo et al., DAC 2020), which removes back-pressure inside the pipeline and absorbs it in a DP-sized skid FIFO, for +53% average frequency (FPGA). (4) Vitis FRP, the commercial version of (3).

### Cited Findings
- **Guo, Lau, et al., "Analysis and Optimization of the Implicit Broadcasts in FPGA HLS to Improve Maximum Frequency" (DAC 2020).**
  - It classifies three broadcast types in HLS designs: high-fanout data, pipeline flow-control and synchronisation signals.
  - It replaces back-pressure-based pipeline control with **skid-buffer-based pipeline control, "where the back-pressure signal is removed"**, and uses dynamic programming to minimise the extra FIFO's area.
  - Result: +53% frequency on average over nine HLS benchmarks, sometimes >100 MHz, with marginal area and latency overhead (FPGA).
  - [DAC 2020 PDF](https://www.csl.cornell.edu/~zhiruz/pdfs/hls-timing-dac2020.pdf)
- Intel's Hyperflex handbook describes flow control with skid buffers, avoiding back-pressure by using an output FIFO with an almost-full threshold. A search summary attributed 17.5% average (max 54%) Fmax improvement to this on Stratix 10 (FPGA). I did not verify the figure on the page. — [Intel Hyperflex Handbook: Flow Control with Skid Buffers](https://intel.com/content/www/us/en/docs/programmable/683353/21-3/flow-control-with-skid-buffers.html)
- ETH FPGA'23 (model checking) and FPGA'24 (latency/occupancy balancing) remove handshake logic after proving that particular stall behaviours are absent. — [SemiEngineering](https://semiengineering.com/using-formal-verification-to-optimize-hls-produced-circuits-eth-zurich); [ETH Research Collection](https://www.research-collection.ethz.ch/handle/20.500.11850/670486)
- The DSS wrapper is valid-only inside with a stall at the boundary. Bubbles flow, a valid shift register tracks them, and downstream backpressure stalls the island via clock enable rather than per-stage ready. — [FPGA 2020](http://johnwickerson.github.io/papers/dss_fpga20.pdf)
- **Anvil** (Yu, Jha, Mathur, Carlson, Saxena; ASPLOS 2026, arXiv 2025) is a timing-safe HDL whose type system checks when values are valid and allows run-time-variable latency through inter-module timing contracts. It compiles to SystemVerilog and reports no extra cycle latency vs. hand-written SV, with about 10.5% area and 6.5% power overhead on average (per the slides). — [Anvil arXiv](https://arxiv.org/abs/2503.19447); [Anvil GitHub](https://github.com/kisp-nus/anvil)
- Carloni's line of latency-insensitive design (relay stations, the role of back-pressure) is the classical theory that DSS builds on. — [The Role of Back-Pressure in Implementing Latency-Insensitive Systems (ResearchGate)](https://www.researchgate.net/publication/222543536_The_Role_of_Back-Pressure_in_Implementing_Latency-Insensitive_Systems); [Carloni MEMOCODE'07](http://www.cs.columbia.edu/~luca/research/lidArch_MEMOCODE07.pdf)

### Inferences
- A practical recipe for zuspec-synth, assembled from these sources (an inference, not any single tool's method):
  1. **Static-island detection** in Zuspec IR, using Piezo/static-island conditions: fixed-latency actions, co-firing send/recv (XLS sync-procs criterion), constant-distance loop-carried state.
  2. **Inside an island:** drop per-channel ready/valid. Make feed-forward channels wires or registers and loop-back channels initialised registers (XLS). Carry one valid bit per stage (DSS shift register, CIRCT `go` as stage valid).
  3. **At the island boundary,** choose either a global stall/clock-enable (DSS `ap_ce`, CIRCT `stall`, Vitis `stp`) or a free-running core plus a skid/credit FIFO sized ≥ the pipeline depth at the output (Guo DAC'20, Vitis `frp`). The latter wins on Fmax when enable fanout is large.
  4. **Where structural proof fails but behaviour is periodic,** an optional formal check (ETH FPGA'23) or LP balancing (FPGA'24) can still remove ready.
- Express these as Zuspec-IR transforms (region annotation plus wrapper lowering), not engine-specific code. This matches the user's preference that no synthesis engine (for example XLS) be special-cased.

### Gaps
- I found no published tool that emits a credit-based (as opposed to skid-FIFO) boundary for HLS pipelines; credit-based flow control appears in NoC literature, which was not researched.
- No source quantified the area cost of ready/valid per channel vs. valid-only in an ASIC flow; almost all numbers are FPGA.
- The ETH FPGA'23 full text (which exact signals are proven constant and removed) needs to be read.
