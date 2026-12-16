# The intent model on its own merits: designs and capabilities roadmap

Status: proposal, 2026-12-16. Related: [gpform-frontend-scoping.md](gpform-frontend-scoping.md),
[estimation-and-refinement.md](estimation-and-refinement.md), [pform-conveniences.md](pform-conveniences.md),
[ip-library-focus.md](ip-library-focus.md) §0 (lift, prove, model),
[featherweight-ip-strategy.md](featherweight-ip-strategy.md) (P1, P7),
[design-abstraction-collective-win.md](design-abstraction-collective-win.md), [roadmap.md](roadmap.md).

## 1. Why split the effort now

Batch 8 put both logical forms into Zuspec IR. axi_dma in P-form and G-form lowers through run() to RTL that passes
the DMA bench in all 8 configurations, and the G-form result matches the hand library's cycles and area. That
finishes the front end, so the two kinds of value it serves can now be pursued separately:

- **Track A: lowering.** Automated design-space exploration and lowering from intent to cycle-level RTL. That is
  this packet's work: estimators, refinement from synthesis feedback, and elastic-to-fixed-latency lowering.
- **Track B: the intent model's own value.** A G-form or P-form description pays off even when a person, or a
  person with an LLM, writes the implementation by hand.

**The Verilog precedent.** Verilog was adopted as a simulation and verification language, from Verilog-XL in 1984.
Logic synthesis from it became mainstream only around 1990. By then a large body of descriptions existed and was
trusted, so synthesis had something to automate. Track B plays that role for us: it creates a reason to write
intent models before Track A can turn them all into good RTL. Every intent model written for Track B also becomes
a benchmark for Track A.

**The hinge between the tracks is a refinement check.** When the implementation is written by hand, the intent
model is worth only as much as the evidence that the implementation follows it. With that check in place,
"implemented by hand, checked against intent" is a complete flow on day one, and "implemented by the tool" later
replaces only the authoring step.

## 2. What the intent model has that RTL does not

These properties of G-form and P-form produce each benefit below. Every demonstration should point at one of them.

| Property | G-form | P-form | What it enables |
|---|---|---|---|
| **Transactions are explicit.** Channels have typed items and a has/item/pop and room/load API. | yes | yes (blocking get/put) | Transaction-level models, scoreboards and coverage need no protocol decoding. |
| **No scheduling registers.** Pipeline and handshake registers and stall logic are absent. | mostly | yes | Smaller state space for formal; faster simulation. |
| **Latency insensitive.** Behaviour is defined on item sequences, not cycles. | yes | yes | Refinement by trace equivalence; one model fits every microarchitecture. |
| **Concurrency is explicit.** Guarded actions, and processes joined by channels. | yes | per process | Static deadlock and throughput analysis on the channel graph. |
| **Function is separate from timing.** | yes | strongest | Untimed software models that are correct by construction (ip-library-focus §0). |
| **Single source in Zuspec IR.** | yes | yes | Every artifact below comes from one IR, so the artifacts cannot drift apart. |

**Rule of thumb:**
- **P-form** fits *sequential algorithms*: protocol engines, DMA, CPUs, control state machines.
- **G-form** fits *concurrent structure*: arbiters, pipelines, interconnect, anything where several actions fire in
  one cycle.

## 3. Capabilities to demonstrate

Each capability has a claim that can be measured. Claims marked **hypothesis** have not been measured yet.

| # | Capability | Claim to measure | Builds on |
|---|---|---|---|
| **C1** | **Refinement check** of hand or LLM RTL against the intent | A hand implementation is accepted or rejected automatically. Simulation checks it on item traces (scoreboard from channel types); formal checks it with an LI miter. Measure bugs caught and the time to a verdict. | check_li, miter (batch 8), the elastic-lowering verification split |
| **C2** | **Untimed software model** (C++/Python/SystemC, then a Renode peripheral) | **Hypothesis:** at least 100x faster than Verilator on the RTL (the ip-library-focus bar), and exact at the item level. | Zuspec IR, the function/timing split |
| **C3** | **Formal on the intent, transferred by refinement** | **Hypothesis:** properties such as "no read beyond the descriptor" or "every request completes" prove faster or deeper on the intent than on RTL, and C1 carries them to the RTL. Measure proof time and depth on both. | The SymbiYosys flow, an intent-to-formal path (gap §6) |
| **C4** | **Derived verification collateral** | The intent alone yields reference model, scoreboard, functional coverage over item fields and channel states, and constrained stimulus for its channels. Measure the lines of testbench not written and the coverage reached. | fw-hdl-dv, protocol kits |
| **C5** | **Performance model before RTL** | Throughput and latency are predicted from the channel graph and the rates of its actions (marked-graph analysis). Compare the prediction with RTL cycles; the axi_dma cycles are already measured. | Research on elastic lowering (marked graphs) |
| **C6** | **Static deadlock and liveness analysis** | Cyclic waits and channel-depth deadlocks are found before simulation. Seed known bugs and measure the catch rate. | Channel graph in the IR |
| **C7** | **Architecture what-if** | Pipelining and folding estimates on the intent, for example "fold this by 4: what area, what period". This joins Track A. | Estimator, phases 3–4 |
| **C8** | **Hardware/software interface from the same source** | The register model gives drivers and headers, and the C2 model runs firmware. | hw-sw-interface.md |
| **C9** | **LLM-assisted implementation, gated by C1** | Give an LLM the intent and a cycle and area budget, and accept only RTL that passes C1. Measure the acceptance rate, the iterations, and the QoR against hand design and the Track A tools. | C1, C7 |

**C1 comes first.** C3, C9 and every "implemented by hand" story depend on it. Most of C1 already exists for
axi_dma, and it needs to become a general tool.

## 4. Design ladder

Choose designs for what each one shows, not for coverage. Reuse the existing featherweight-ip packets where they
fit, since a reference implementation already exists to check against.

| Tier | Design | Form | Shows | Reference to check against | Status |
|---|---|---|---|---|---|
| **T1 data movers** | axi_dma | G and P | C1, C2, C3, C5 | glib (hand), fw-proc, upstream verilog-axi | Front end done (batch 8) |
| | wb-dma | P | C1, C4, C8 | fw-wb-dma | Exists in fw form; needs G/P-form |
| **T2 datapath kernels** | CORDIC, DES | P (one process) | C2 (bit-exact model against golden C), C7 | fw-cordic, fw-des | Exist; small and quick |
| | FIR or MAC with carry-save variants | P | C7 (ties to batch 7's macNcs) | explore/ designs | Exist as exploration designs |
| **T3 protocol and stream** | UART 16550, I2C, SPI | P | C4, C3 (protocol properties), C8 | freecores rewrites (P2) | Rewrites exist |
| | Ethernet MAC framing and CRC | P, G at the stream edges | C2, C5 | fw-verilog-ethernet | Exists |
| **T4 concurrency-heavy** | Arbiter and crossbar (AXI or Wishbone) | G | C6, C3 (fairness, no starvation), C5 | verilog-axi interconnect | New |
| | Interrupt controller (PLIC or CLIC) | G + registers | C8, C3 | Upstream open RTL | New; ip-library-focus candidate |
| | Simple cache controller | P + G | C3 (coherence-lite invariants), C5 | — | New; stretch |
| **T5 processor** | picorv32 at ISA level | P | C2 (an instruction-set simulator from the same source), C1 against the hand core in the style of riscv-formal | fw-picorv32 | Exists; reach plan in picorv32-reach-plan.md |
| **T6 subsystem** | Wishbone or AXI SoC from T1–T5 | assembly | C2 at platform level (Renode machine), C8 | featherweight-ip P1 | Later |

Each tier tests a different claim. T1 tests the refinement check. T2 tests models and exploration. T3 tests
collateral and formal. T4 tests the analysis of concurrency. T5 tests the payoff for software. T6 tests whether the
pieces compose.

## 5. Milestones

Each milestone names one design and the capabilities it must show, with an exit check. Track A runs alongside, and
each milestone's design joins its benchmark set.

| M | Design | Capabilities | Exit check |
|---|---|---|---|
| **B0** | axi_dma (done) | Front end | Batch 8: 8/8 configs, G-form matches glib. Commit pending. |
| **B1** | axi_dma | **C1** as a tool | `refine-check <intent> <rtl>` runs simulation scoreboard and formal LI miter on glib, fw-proc and upstream verilog-axi. A set of seeded RTL bugs is all caught, with time to verdict reported. |
| **B2** | axi_dma | **C2, C5** | An untimed C++ or Python model from the IR is checked item for item against RTL and timed against Verilator. Predicted throughput agrees with measured cyc_p70 and p100 to within a stated band. |
| **B3** | axi_dma, then UART | **C3** | Three to five properties are proven on the intent and on the RTL, with the proof time of each reported side by side. Report it straight if the intent is not faster. |
| **B4** | CORDIC, DES, MAC | **C2, C7** | A bit-exact model is checked against golden C. Fold and pipeline estimates are compared with F2 (reuses phase 3–4 work). |
| **B5** | wb-dma or UART | **C9** | An LLM implements from the intent under a cycle budget and C1 gates it. Report acceptance rate, iterations and QoR against the hand design. |
| **B6** | Crossbar and arbiter | **C6, C3, C5** | Seeded deadlocks and starvation are found statically or formally. Throughput is predicted. |
| **B7** | picorv32 | **C2, C1** | An instruction-set simulator comes from the same source as the core, and the hand core is checked against it. |
| **B8** | SoC (T6) | C2 at platform level, C8 | A Renode machine and the RTL come from one assembly description. |

**Order rationale:** B1–B3 reuse axi_dma, so they cost no new front-end work. They test the three claims everything
else depends on: refinement, models and formal. B4 is cheap and joins Track A. B5 is the most persuasive demo, but
it needs B1. Each T4 and T5 design pushes on the front end (several G-form actions firing in one cycle, a CPU-sized
P-form) and gives Track A a new benchmark.

## 6. Tooling gaps, in order of need

1. **A general refinement checker (C1).** check_li and the miter are specific to axi_dma today, and the channel
   join is a script (`notes/8.7/mk.py`). The checker needs:
   - a channel map from intent ports to RTL pins (protocol kits already describe pin maps);
   - the scoreboard;
   - the formal miter.
2. **A model emitter from Zuspec IR to C++ or Python (C2).** First check what Zuspec already simulates, since
   zuspec-dataclasses has a Python execution model. Use or extend it; don't write a new one.
3. **An intent-to-formal path (C3).** The likely route is a cycle-free lowering, with channels as unbounded or
   depth-k FIFOs, into the yosys/SBY flow. It must be separate from the timed lowering, or there is no state-space
   gain to measure.
4. **A channel-graph analyzer (C5, C6).** It extracts a marked graph from guarded actions, then computes throughput
   bounds and deadlock cycles. It shares its analysis with elastic-to-fixed-latency lowering (Track A), so build it
   once.
5. **A collateral generator (C4).** fw-hdl-dv and the protocol kits cover most of this; the work is wiring it to
   intent ports.

None of these involves XLS. They are all transforms or emitters on Zuspec IR, consistent with the
architecture rules.

## 7. Risks

- **The intent can be as detailed as the RTL.** If a G-form design encodes its pipeline by hand, C2, C3 and C5 gain
  nothing. Each showcase should state its reduction (state bits and lines in the intent against the RTL) so the
  claim stays honest.
- **Formal transfer depends on C1 being sound.** A property proved on the intent holds for the RTL only through a
  refinement proof, not a simulation scoreboard. Say which kind each demo uses.
- **"Faster formal" may not hold.** Abstract channels can make induction harder even when there are fewer state
  bits. B3 measures this before anything is promised.
- **LLM demos are easy to overclaim.** B5 must report failures and iteration counts, not the best run.
- **Split effort slows Track A.** Keep Track B on designs Track A also needs, and share the infrastructure: the
  graph analyzer, the checker and the estimator.

## 8. Open questions

- Should Track B run as its own packet? Its milestones are separable from the lowering exploration and could run
  in parallel. B1 and B2 depend only on batch 8 being committed.
- What is the C2 target? A Python model is the quickest to show. C++ or SystemC meets the speed bar. Renode matters
  for T6.
- Which upstream references are both licence-clean and credible for C1 demos (verilog-axi, freecores rewrites,
  OpenTitan blocks)?
- Should the lift levels in ip-library-focus §0 (L0–L2) and these forms share one vocabulary? A G-form lift of
  existing RTL is an "L2 lift".
