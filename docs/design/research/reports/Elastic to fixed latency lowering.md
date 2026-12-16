# Prove the schedule, then drop the handshake

You can lower a ready/valid region to fixed latency when its firing pattern depends only on topology and latencies, not on data values or on when the environment stalls. Under that condition, latency-insensitive theory shows that the valid/stop traffic is ultimately periodic. A precomputed schedule can replace it and still reach the same maximum throughput, which is the minimum token-to-delay ratio over the region's cycles ([Casu & Macchiarulo, DAC 2004](https://www.cs.york.ac.uk/rts/docs/SIGDA-Compendium-1994-2004/papers/2004/dac04/pdffiles/p576.pdf); [Carloni, Proc. IEEE 2015](https://sld.cs.columbia.edu/pubs/carloni_pieee15.pdf)). The analysis to build is therefore a marked-graph (SDF) model over G-form actions and channels. It classifies each channel as elastic, valid-only (ready tied high) or scheduled (both ready and valid removed). It then computes throughput, buffer depth and initial tokens, and it marks the boundaries where a handshake has to stay: arbiters, data-dependent guards, variable-latency units and external backpressure. Inside a lowered region, the implementation pattern every surveyed tool converges on is a fixed-latency core with one valid bit per stage. Backpressure is handled only at the region boundary, either by a global stall/clock-enable or by a free-running core that drains into an output FIFO sized to the pipeline depth, with credits returned to the input. The second form removed backpressure from FPGA HLS pipelines for a 53% average Fmax gain ([Guo et al., DAC 2020](https://www.csl.cornell.edu/~zhiruz/pdfs/hls-timing-dac2020.pdf)). Correctness means per-channel token-sequence equality ("latency equivalence", our E1). It is cheapest to verify in pieces: a cycle-offset datapath check, a controller template proven once, and an invariant proof that the boundary FIFO never overflows. A full latency-insensitive miter is kept as the backstop. No published source reports ASIC area or timing gains for this lowering, so we will have to produce those numbers ourselves. Most of the controller vocabulary already exists in zuspec-synth `proc/pipeline.py`; what is missing is the legality analysis, the `credit` controller, a declared interface contract, and the hook into the refinement loop.

## Our starting point already has half the machinery

The source is G-form (fw-verilog-axi `docs/elastic-rtl-logical-style.md`): guarded actions over elastic ready/valid channels, with the same module footprint as the implementation. G-form leaves cycleization open. An action may declare a rate (`// rate: beat 1/cycle`), and an undeclared action may take any number of cycles. G-form is a view of fw-hdl `run()` processes, and these lower to Zuspec `proc` IR in zuspec-synth (run() lowering P0-P5 is done). Every analysis and transform below is therefore a Zuspec IR pass. XLS is one peer engine; its ideas are reused here, but nothing below emits XLS IR.

`docs/design/process-synthesis.md` already supplies the vocabulary this report aligns with. The correctness relation on a ready/valid connection is **E1, latency-tolerant and in order** (§3.2). In the literature it appears as latency equivalence (Carloni), flow equivalence (Cortadella), transfer equivalence (Krstić) and latency-insensitive equivalence (ElasticMiter). All four names mean the same thing: per channel, the ordered sequence of transferred values is identical and timing may differ ([Carloni et al., TCAD 2001](https://sld.cs.columbia.edu/pubs/carloni_tcad01_lip.pdf); [Cortadella et al., DAC 2006](https://www.cs.upc.edu/~jordicf/gavina/BIB/files/dac06_self.pdf); [Elakhras et al., ASPLOS 2025](https://www.epfl.ch/labs/lap/wp-content/uploads/2026/03/ElakhrasMar25-ElasticMiter-Formally-Verified-Dataflow-Circuit-Rewrites-ASPLOS25.pdf)). The connection realizations (§4.1: `comb`, `slice`, `skid`, `zero_latency`, `fifo`, `split`) and the per-region controllers (§5.5: `stall`, `elastic`, `credit`) are the implementation menu. The §5.6 split check (datapath ≡ `f` delayed by K, controller proven as a template) is the verification story, and D0 has already exercised it for `stall`.

The code is further along than the design doc suggests. `proc/pipeline.py` implements `fw_stall=global|valid|skid:<k>...`, plus `fw_in=bypass|skid`, `fw_out=queue|skid` and `fw_policy=auto`. Its comment records a DES measurement on ECP5. Skid/skid/global reached **142 MHz at 4817 LUT4**. Per-stage valid stalls reached **97 MHz at +950 LUT4**. `skid:4/9` reached **131 MHz at +350 LUT4** (`packages/zuspec-synth/src/zuspec/synth/proc/pipeline.py`, `AUTO_TRIES`). That is an FPGA result, but it already shows the pattern the literature predicts: registering ready and the enable beats rippling per-stage stalls. No `credit` controller exists in zuspec-synth today. For verification, `proc/lifuzz.py` is a latency-insensitive equivalence fuzzer with per-side stall modes ("evidence, not proof"). `equiv.py` does combinational and bounded checks, `seqequiv.py` does unbounded cycle-exact equivalence by signal correspondence, and `miter.py` emits k-induction SymbiYosys miters. None of them is yet a latency-insensitive proof, and that gap shapes the verification plan below.

## Legality reduces to data-independent firing and a stated environment

### The theorem we rely on

Carloni's theory shows that a strict synchronous system whose modules are wrapped as "patient" processes stays latency-equivalent when arbitrary relay stations are inserted. Each latency-equivalence class contains exactly one strict reference behavior ([Carloni et al., TCAD 2001](https://sld.cs.columbia.edu/pubs/carloni_tcad01_lip.pdf)).

Casu and Macchiarulo drew the step that matters here. In such a system, "void and stop signals are generated in a completely data and block-independent fashion (they mainly depend on topology)". The protocol can therefore be replaced by a clock schedule: a reset-initialized shift register per block. The schedule's only obligations are **no data loss and no duplication**. Relay stations become plain flip-flops, and the protocol wires disappear ([Casu & Macchiarulo, DAC 2004](https://www.cs.york.ac.uk/rts/docs/SIGDA-Compendium-1994-2004/papers/2004/dac04/pdffiles/p576.pdf)). Lucy-n turns the per-channel check into a typing rule called "adaptability" between producer and consumer activation words. A channel is adaptable when there is no read before the matching write and the write-read difference is bounded. Both conditions are decidable at compile time when the clocks are periodic ([Mandel, Plateau, Pouzet, FMCAD 2011](https://www.cs.utexas.edu/~hunt/FMCAD/fmcad11/papers/53.pdf)).

A static schedule is one member of the latency-equivalence class, so the lowering preserves E1 by construction, provided the region really is data-independent.

### What blocks it

The blockers all make firing data- or environment-dependent:

| Blocker | Source |
|---|---|
| Data-dependent control flow whose paths have unequal throughput | [Cheng, Wickerson, Constantinides, FPGA 2022](https://www.cl.cam.ac.uk/~jpw48/papers/jianyi_FPGA22.pdf) |
| Loop-carried dependences of non-constant distance | same |
| Variable-latency units, which need an explicit go/done handshake | [Cortadella et al., DAC 2006](https://www.cs.upc.edu/~jordicf/gavina/BIB/files/dac06_self.pdf) |
| Early evaluation (anti-tokens) | same |
| Stall from outside the region | follows from the data/environment-dependence argument; no direct source |
| Arbitration | follows from the same argument; no direct source (§9) |

The general case is not just hard: bounded-memory schedulability of Boolean dataflow is **undecidable** ([Buck, ICASSP 1993](https://ptolemy.berkeley.edu/publications/papers/93/tokenFlowICASSP93/tokenFlowICASSP93.pdf)). The analysis should therefore be a sound, conservative classifier with a "prove it formally" escape hatch, not a complete decision procedure.

XLS's synchronous-procs proposal states the cleanest version of the static criterion. Flow control "can be eliminated" when send and receive predicates are predictable (unpredicated, or a send and receive that always fire together) and every proc has II = 1. A feed-forward channel then becomes a wire or pipeline registers. A loop-back channel becomes a register initialized to the channel's initial value, and its send-to-receive distance must be less than the number of initial values ([XLS synchronous procs](https://google.github.io/xls/design_docs/synchronous_procs)). The proposal also lists its own limits: every input is assumed valid and every output ready on every cycle, differing predicates risk data loss, and embedding in an asynchronous context may deadlock. Those limits are exactly the environment assumptions a lowered region has to declare.

### What this means for G-form

Translated to G-form, an action is a **static candidate** when four things hold:

- its guard reads only channel availability (`has`/`room`) and state whose evolution is itself data-independent, or every branch of a data-dependent guard has the same latency and rate;
- its body has fixed latency;
- every channel it produces to is consumed by an action that fires on the same (shifted) schedule;
- any recurrence through its state has constant distance.

A declared `rate: 1/cycle` gives the II. An undeclared rate means the action may be folded or split freely, and it becomes static only once the lowering has fixed its cycle count.

Two subtleties from the elastic-circuit literature carry over. First, inserting an *empty* buffer (a bubble) preserves flow equivalence. Inserting a *full* one (a token) does not; it needs the same care as ordinary pipelining ([Cortadella et al., DAC 2006](https://www.cs.upc.edu/~jordicf/gavina/BIB/files/dac06_self.pdf)). Every register the lowering adds must reset invalid, or the consumer's schedule must be shifted to match. Second, process-synthesis.md §6.1 already observed in `rr_merge_pipe` that a stage before or after an arbiter changes the output interleaving under backpressure. That is legal under E1 but not schedulable, so an arbiter is always a region boundary.

## Throughput and buffer depth come from one marked-graph pass

The performance model is the same in every source. Model the region as a timed marked graph. The throughput of each strongly connected component is its minimum cycle ratio of tokens to delay, the slowest component sets the system rate, and an acyclic graph sustains throughput 1 no matter how many stages are inserted ([Carloni, Proc. IEEE 2015](https://sld.cs.columbia.edu/pubs/carloni_pieee15.pdf); [Bufistov thesis](https://www.cs.upc.edu/~jordicf/gavina/BIB/files/PhD_Bufistov.pdf)). Casu and Macchiarulo compute the optimal schedule by a parametric Bellman-Ford search for the minimum ratio, and the resulting shortest-path lengths give each block's phase. In their example, two blocks in a loop with one added pipeline stage run at **2/3** ([DAC 2004](https://www.cs.york.ac.uk/rts/docs/SIGDA-Compendium-1994-2004/papers/2004/dac04/pdffiles/p576.pdf)). Live, strongly connected marked graphs have optimal periodic schedules with minimal buffer sizes, which can be expressed as balanced binary words ([Millo & de Simone, 2012](https://arxiv.org/pdf/1202.4912)). For SDF and cyclo-static dataflow, consistency and liveness checks and a static schedule are all computable ([Roumage et al., 2025](https://arxiv.org/pdf/2501.07273)).

For us the payoff is that **one analysis answers three questions the refinement loop needs**.

*Can this channel lose its handshake?* Compare the producer and consumer schedules. If the consumer's schedule is the producer's shifted by the path latency, the buffer depth is zero beyond the pipeline registers, so both ready and valid are implied by the schedule. If the consumer is always able to accept but the producer's timing varies, tie ready high and keep valid (valid-only). Otherwise the channel stays elastic.

*Does a proposed register insertion cost throughput?* Only if it lands on a cycle, where it lowers that cycle's ratio. process-synthesis.md §6.3 makes the same point about ordering rules: they cost throughput only when they close a cycle. Throughput and ordering therefore belong in the same graph.

*How deep must the boundary FIFO be?* The maximum of writes minus reads over the periodic schedule. For a valid-only pipeline of depth *k*, this is the in-flight count plus the ready round-trip. That matches process-synthesis.md §5.5's D0 finding that *k*+2 entries sustain one beat per cycle, and the credit-sizing rule that buffering must cover the round-trip ([LBL, ICCD 2012](https://CRD.lbl.gov/assets/pubs_presos/dubiccd12.pdf)).

When structural analysis is inconclusive but the behavior is in fact periodic, the ETH line of work supplies two fallbacks. The first uses model checking to prove that particular stall scenarios never occur, then replaces generic handshake logic with "simpler and cheaper control structures", for up to **51% fewer LUTs and 53% fewer FFs** with no loss of performance ([Xu et al., FPGA 2023, via SemiEngineering](https://semiengineering.com/using-formal-verification-to-optimize-hls-produced-circuits-eth-zurich)). The second uses an LP over latency and occupancy to balance away "spurious dynamism", so that simple local controllers apply ([Xu & Josipović, FPGA 2024](https://www.research-collection.ethz.ch/handle/20.500.11850/670486)). Only secondary summaries of these two papers were read, so the exact invariants they prove are unconfirmed.

## Push backpressure to the boundary: the timing cost of ready dominates

The cost of ready/valid is mostly timing, not area. A combinational ready accumulates delay stage by stage going backward and fans out to every enable. Registering ready without an extra entry halves throughput: Gisselquist describes "a factor of two" ([ZipCPU 2017](https://zipcpu.com/blog/2017/08/14/strategies-for-pipelining.html)), and AMD's light-weight register slice is capped at a 50% duty cycle ([AMD PG373](https://docs.amd.com/r/en-US/pg373-axi-register-slice/Light-Weight)). Registering ready at full rate needs a two-entry skid, which roughly doubles the storage at that cut. The capacity-2 minimum also follows from theory: a one-place buffer can never exceed throughput 0.5 ([Carloni et al., TCAD 2001](https://sld.cs.columbia.edu/pubs/carloni_tcad01_lip.pdf)).

The best ASIC area data comes from the LID literature, measured in 90 nm. Latency-insensitive shells cost **13-16%** of a DesignWare 32x32 pipelined multiplier, with the cost dominated by their queues. Latch-based elastic wrappers cost **5-10%**. Latch elastic buffers cost about 2/3 of flip-flop relay stations ([Li, Collins, Sonalkar, Carloni, MEMOCODE 2007](http://www.cs.columbia.edu/~luca/research/lidArch_MEMOCODE07.pdf)). At the level of a whole chip, shells add **1.04-3.26%** area ([Li & Carloni, TCAD](http://www.cs.columbia.edu/~luca/research/lidficTranscad.pdf), snippet only).

The table maps our three controllers onto the patterns tools actually ship.

| process-synthesis §5.5 | Equivalent in prior tools | Inside the region | At the boundary | Main cost |
|---|---|---|---|---|
| `stall` | Vitis `stp`; DSS `ap_ce` freeze; CIRCT Pipeline `stall`; LID-1ss "fire" clock gate | valid per stage, one enable for all | downstream ready gates the enable | enable fan-out on the critical path |
| `elastic` | SELF elastic buffers, relay stations, full AXI register slices | ready/valid per stage, skid per stage | nothing extra | about 2x data flops |
| `credit` | Vitis `frp`; skid-buffer pipeline control (Guo, DAC 2020); Intel almost-full flow control | valid only, free-running | output FIFO of depth ≥ *k* + round-trip; credit counter gates input | one FIFO (often SRAM or latch) |
| *(new)* `none` | XLS synchronous procs; Casu-Macchiarulo static schedule; Piezo static groups | schedule counter or nothing | none; the environment contract guarantees valid in and ready out | nothing; legal only under the contract |

The sources for the table: Vitis `frp` "removes the blocking-signal connections to register enables", lets bubbles flow, and pays with FIFOs on blocking outputs. Vitis selects it automatically when pipeline control fan-out is high ([AMD UG1399](https://docs.amd.com/r/en-US/ug1399-vitis-hls/Flushing-Pipelines-and-Pipeline-Types)). Guo et al. replace back-pressure-based control with a skid FIFO sized by dynamic programming, for **+53% Fmax on average** (FPGA) at marginal area ([DAC 2020](https://www.csl.cornell.edu/~zhiruz/pdfs/hls-timing-dac2020.pdf)). The CIRCT Pipeline dialect wires `stall` to the stage-register clock enables and carries `go` as the stage valid ([CIRCT Pipeline](https://circt.llvm.org/docs/Dialects/Pipeline/)).

The DSS wrapper is the template for a static region embedded in an elastic context. The core never stalls on a missing input, so bubbles flow through it. A shift register of ⌈latency/II⌉ valid bits qualifies the outputs, inputs are joined, and downstream backpressure freezes the core with `ce`. DSS kept 74% of the area savings of static scheduling and 135% of the performance benefit of dynamic scheduling ([Cheng et al., FPGA 2020](http://johnwickerson.github.io/papers/dss_fpga20.pdf)). The follow-up wrapper replaces the all-inputs join with per-port offsets, so each input is consumed only in the cycle the island needs it. Its automatic island selection averaged **3.8x less area and 13% more performance** than fully dynamic circuits ([Cheng et al., FPGA 2022](https://www.cl.cam.ac.uk/~jpw48/papers/jianyi_FPGA22.pdf)).

### Static as a semantic refinement

At the IR level, Piezo is the strongest precedent. It makes static constructs *semantic refinements* of their dynamic counterparts (a subset of their behaviors), so a promotion is always sound. It infers latency bottom-up (seq sums, par/if take the max), wraps static islands in a go/done wrapper, and **rejects a dynamic child inside a static parent**. Its heuristics bound island size from below (each island costs a wrapper and a counter) and island latency from above (4096 cycles). On FPGA it measured a 1.67x geomean cycle speedup at 0.96x LUTs on Polybench ([Piezo, arXiv 2312.16300](https://arxiv.org/html/2312.16300v1)). Calyx's earlier experience explains why this matters: a `"static"` hint that passes may erase forces every optimization to treat it pessimistically ([Calyx, ASPLOS 2021](https://arxiv.org/pdf/2102.09713)).

### A hypothesis for our flow

One ASIC-specific point is untested. On an ASIC, the `stall` controller's enable can be implemented as one integrated clock-gating cell per stage rather than a mux per flop. That reduces the fan-out from data bits to stages, which is how the LID-1ss wrapper and the interlocked clock-gating patents do it ([US 7,308,593](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/7308593)). An F2 run without clock-gate insertion may therefore overstate `stall`'s cost relative to an ICG implementation. The measurement plan below tests this.

## Verify in three pieces, with the environment as part of the contract

Plain cycle-accurate sequential equivalence checking does not apply when latency and handshakes differ. ElasticMiter says outright that the latency-insensitive nature of dataflow circuits "is incompatible with the standard notion of sequential equivalence" ([ASPLOS 2025](https://www.epfl.ch/labs/lap/wp-content/uploads/2026/03/ElakhrasMar25-ElasticMiter-Formally-Verified-Dataflow-Circuit-Rewrites-ASPLOS25.pdf)). The literature offers three ways around it:

- **By construction.** The schedule is a member of the latency-equivalence class and meets the no-loss, no-duplication obligations.
- **By typing.** Lucy-n's adaptability check.
- **By model checking a token-sequence miter.** ElasticMiter feeds the same token sequences to both sides through decoupling buffers, uses nondeterministic wires on every port to model "any context", and compares outputs through buffers with CTL properties. Pan and Batten's BLEC harness runs a strict copy and a stall-perturbed copy behind FIFOs and checks matching egress messages. It caught real bugs that "only manifest when there is backpressure on the egress interface", but some proofs took tens of minutes to 1.5 hours, and one took 48 hours ([Pan & Batten, MEMOCODE 2023](https://www.csl.cornell.edu/~cbatten/pdfs/pan-stall-invariant-memocode2023.pdf)).

Commercial transaction-level sequential equivalence checkers (Siemens SLEC and similar) handle the same problem once latency and throughput are declared or inferred ([EE Times](https://www.eetimes.com/sequential-equivalence-checking-for-rtl-models/); [Electronic Design on SLEC](https://www.electronicdesign.com/news/products/article/21775153/equivalence-checker-handles-sequential-logic)).

Lowering to fixed latency adds an asymmetry. **The lowered region has no ready input, so it is equivalent to the elastic spec only under an environment that respects its schedule.** ElasticMiter lets users restrict the context for exactly this case. The restriction must then be stated as the region's interface contract and discharged wherever the region is instantiated: by the boundary controller, or by proving that the neighbor honors it. This is the static-island interface problem in another form.

That points to a split check that scales far better than a whole-region BLEC run:

- **Datapath.** A combinational or cycle-offset equivalence check: output token *i* is `f` of input token *i*, exactly *L* cycles after acceptance. This is what `equiv.py` and the §5.6 D0 check already do.
- **Controller.** A per-template proof over a parameter range, using a narrow payload. Data independence carries it to any width. §5.6 notes that data independence is currently argued rather than checked; a structural check that no controller next-state term reads stage data closes that gap.
- **Boundary.** An induction proof of the contract invariants (credits ≥ 0, FIFO occupancy ≤ depth, no valid dropped), through `miter.py`/SymbiYosys.

On top of the three pieces, `lifuzz.py` supplies latency-insensitive evidence for the whole region under random stalls. A bounded token-sequence miter, which is also the "transaction miter" G-form's own §6 already plans, is the formal backstop for regions where the split argument does not apply.

## Recommendations for zuspec-synth and the refinement loop

The steps are in priority order. Each is a Zuspec IR pass or library element, so every engine (yosys, XLS or a commercial flow) sees the same lowered IR.

**1. Implement the region classifier first.** Add a pass to `proc` that builds a marked graph from actions (transitions, with latency and declared rate) and channels (places, with initial tokens and buffer capacity). It should label each channel `elastic`, `valid_only` or `scheduled`, and give the reason for every rejection, in the way the D0 map-inference spike does. Rejection reasons are: data-dependent guard with unequal branches, variable-latency callee, arbiter or merge, non-constant recurrence, external stall reaching inside, or predicate mismatch between producer and consumer. Compute the minimum cycle ratio per SCC (Karp's algorithm or parametric Bellman-Ford), each action's phase, and each channel's required depth as the maximum writes-minus-reads over one period. Report throughput against the declared rates. This one pass gives legality, the throughput cost of any proposed register (does it land on a cycle?) and FIFO sizing. Build it on `run()`-lowered designs now, so it is ready when the G-form front end lands. Test it on `rr_merge_pipe` (arbiter boundary), mulN/macN (the macN accumulate is a recurrence) and DES.

**2. Add the `credit` controller and a `none` mode to `pipeline.py`.** `fw_stall` already covers `global`, `valid` and `skid:k`. Two modes are missing:

- `credit`: valid-only free-running stages, an output FIFO of depth *k*+2 (or as sized by step 1), and a credit counter that gates input acceptance. Implement the FIFO as an R1 library realization so it projects to readable source (§4.3).
- `none`: no handshake at all, legal only when step 1 classifies every boundary channel as `scheduled`.

Add a DSS-style wrapper for a static region inside an elastic parent: valid shift register, input join or per-port offsets, `ce` freeze on downstream stall. Follow Piezo's rule and reject dynamic-in-static. Extend `fw_policy=auto` to try `credit` when the estimated enable fan-out is large, as Vitis does.

**3. Make the interface contract a first-class IR attribute, not a hint.** A lowered region declares:

- latency *L* and II, or per-port offsets in the FPGA 2022 style;
- for each input, whether it requires valid on schedule or accepts on a handshake;
- for each output, whether it requires the consumer always ready or tolerates stall through a boundary FIFO of stated depth;
- the initial tokens on loop-back channels;
- side-input sampling, per §5.4;
- reset behavior: all stage valids clear, first output *L* cycles after the first accept;
- the relation it preserves (E1).

Treat the contract as a semantic refinement, as in Piezo and Filament's timeline types ([Filament, PLDI 2023](https://arxiv.org/abs/2304.10646)). Later passes can then rely on it rather than re-deriving it, and a parent that instantiates a `none` region must discharge the contract or insert a boundary controller.

**4. Verify every lowering with the split check, and prove each template once.** Datapath: cycle-offset `equiv`. Controllers: template proofs for `stall`, `valid`, `skid:k`, `credit` and the wrapper over *k* = 1..4, each with a must-fail mutant as in D0, plus the structural data-independence check. Boundary: the contract invariants by k-induction through `miter.py`. Whole region: `lifuzz` in CI. Build a bounded token-sequence miter, ElasticMiter/BLEC style with the environment restricted to the contract, as the proof for `none` regions and for anything the classifier accepted only through a formal side proof. The fuzzer is evidence and cannot be the sign-off.

**5. Measure the gain on ASIC ourselves, because nobody has published it.** Every quantified handshake-removal result found is FPGA (Guo +53% Fmax, DSS/static islands, ETH 51%/53% LUT/FF, our ECP5 DES table). The only ASIC numbers are LID wrapper overheads from 2007. Run a controlled sweep:

- **Designs:** mulN, macN, DES rpc0-pl9, `rr_merge_pipe`, and one control-heavy fw-verilog-axi T1 block (axi_dma).
- **Controllers:** `none`, `credit`, `global` stall with mux enables, `global` stall with per-stage ICG cells (sky130hd and asap7 both have clock-gating cells), `skid:k` and per-stage `elastic`.
- **Depths:** K = 1..4 stages.
- **Nodes:** sky130hd and asap7, at F2 with three seeds; confirm finalists at F3, since F2 has no wires.

Report period, area split into FF bits and logic, the clock-gating cell count, and whether the critical path's start or end point maps to a control net (ready, enable, credit, valid) or to datapath. `none` is the floor. *(controller − none)* is the handshake overhead per K, and the K at which `stall` crosses `credit` is the number `fw_policy=auto` needs. Treat differences inside the 2-8% F2 noise band as ties.

**6. Plug handshake lowering into the refinement loop as named moves.** When step 4 of the loop (§4.2 of estimation-and-refinement.md) maps a critical path to a ready, enable or credit net rather than an operator, the loop proposes moves:

| Move | Legal when |
|---|---|
| `stall` → `credit` | always, for a region |
| insert `skid` at the fan-out midpoint | always |
| `elastic` → `valid_only` | the classifier says ready ≡ 1 |
| any controller → `none` | the classifier says the region is scheduled and the parent discharges the contract |

Each move is checked by step 4's split check before synthesis and is accepted monotonically. When a register-insertion move lands on a cycle, step 1 rejects it unless the declared rate still holds, which keeps the loop from silently trading throughput for period. Record control-path slack per move in the explore DB alongside the operator-cone records. Control logic is what the operator tables cannot cover, and that record is how the loop will learn it.

### Gaps that limit this plan

Several sources and tools were not covered:

- **Tools not researched:** Catapult (ac_channel, stall modes), Cadence Stratus, PipelineC, Spatial (static vs streaming controllers) and TAPA. Any one of them may already ship a better boundary controller.
- **Papers not read in full:** the ETH FPGA 2023 and 2024 papers (only summaries were read), Boucaron/de Simone/Millo on k-periodic schedules, Carmona et al.'s elastic schedulers, Vijayaraghavan and Arvind's bounded dataflow networks, and Krstić and Suhaib on elastic equivalence.
- **Unverified status:** whether CIRCT has a Handshake-to-static pass, and whether XLS synchronous procs has shipped.
- **Not cited:** no source was found for arbitration as a static-scheduling blocker. The claim rests on the data/environment-dependence argument.
- **Untested here:** the NoC credit-flow literature beyond buffer sizing, and the ICG-versus-mux hypothesis.

## Conclusion

The question of when ready/valid can be removed is not a new verification problem. It is a scheduling fact: if firing is data-independent, the handshake is a deterministic function of topology, so the compiler can compute it once and build it as a counter, or as nothing at all. This changes where effort should go. The hard part is a conservative classifier that knows its boundaries (arbiters, data-dependent guards, external stall) and states the environment it assumes. Controllers are a small, already half-built template set. The risky part is the contract: a handshake-free region is correct only in a context that keeps its promise, so the contract has to be a semantic IR attribute that parents must discharge.

The opportunity is that our position differs from every surveyed tool. They chose controllers from fixed heuristics on FPGA. We can choose them per region inside a synthesis-feedback loop on ASIC nodes, with a per-move equivalence check. If the sweep in step 5 shows that the handshake overhead on sky130hd and asap7 resembles the FPGA results, handshake lowering becomes the move that lets G-form-derived RTL match hand-written datapaths, and the measurements themselves would be the first published ASIC data on the question.
