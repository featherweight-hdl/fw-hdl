# Design intent as the anchor: fw-hdl in the age of LLM-written RTL

White paper, 2026-12-20. Companion slide deck: [`positioning/fw-hdl-positioning.pptx`](positioning/fw-hdl-positioning.pptx)
(regenerate with `positioning/make_deck.py`). Builds on [intent-model-roadmap.md](intent-model-roadmap.md),
[estimation-and-refinement.md](estimation-and-refinement.md),
[stakeholder-assessment.md](stakeholder-assessment.md) and
[design-abstraction-collective-win.md](design-abstraction-collective-win.md).

## Summary

Earlier bets on new hardware languages, from Bluespec to Chisel, assumed that writing RTL was the bottleneck. In
2026 that assumption no longer holds. All three large EDA vendors now ship agents that turn specifications into
RTL. Everything around the RTL is still slow:

- verification;
- simulation and emulation capacity;
- formal proofs that do not scale;
- software teams that get a model late, if at all;
- the long back-and-forth between micro-architecture and physical design.

Writing RTL faster makes each of these worse.

fw-hdl's position: **keep one logical design as the source of truth, and treat micro-architecture as a set of
named, checked decisions taken against it.** The logical design (G-form and P-form in the
[LRM](../lrm/00-index.md)) states what a block does, as transactions on channels, without committing to cycles.
From it we project:

- RTL, either lowered by fw-hdl or written by a person or an LLM and checked against it;
- a reference model, scoreboard and coverage for DV;
- a smaller target for formal;
- a fast software model;
- a performance model.

Micro-architecture lives in a separate annotation file as lowering controls (knobs). LLMs and the refinement loop
choose these knobs, guided by estimates. Each choice is checked against the logical design, so it can neither
drift from the intent nor invalidate the other projections.

Three claims carry the position:

1. **An anchor against drift.** LLM-edited RTL checked only against its previous revision drifts. RTL checked
   against a fixed logical design does not.
2. **Better options and better estimates for LLMs.** Exploring a named knob space, with estimates and synthesis
   feedback, converges faster and more safely than editing RTL freely.
3. **Models that cannot fall behind.** A credible software or performance model cannot be lifted from
   micro-architectural RTL. It can be projected from a logical design. Because the knobs are explicit,
   performance can be predicted from them as well as measured.

For IP that already exists as RTL there is a **half step** (section 8). A logical model is written beside the RTL,
by a person or an LLM, and kept in step with it by the refinement check on every release. Non-design teams get
logical models of the IP they already have, and designers change nothing they sign off. Fitting lowering knobs to
the hand RTL's traces then gives a performance model that can extrapolate, shows what the knob space is missing,
and gives the block a path to lowering later.

The source language is SystemVerilog modules and interfaces, adopted as a ladder (section 12): designers start in
G-form, which is ordinary synthesizable SV, and take P-form and then classes block by block, where they pay.

## 1. The bottleneck has moved

**Writing code is no longer what is scarce.** Cadence (ChipStack and its RTL Generation Agent, September 2026),
Synopsys (AgentEngineer spec-to-RTL, March 2026) and Siemens (Questa One RTL Code Agent) all sell RTL generation
from specifications [1][2][3]. Academic benchmarks have moved from "can an LLM write a module" to "can an agent
improve PPA (power, performance and area) without breaking function" (RTL-OPT, CktEvo, TicTacBench) [4][5][6].

**Gains on the authoring side never moved teams much.** Our survey of alternative HDLs
([research/traction-design-frameworks.md](research/traction-design-frameworks.md)) found that 35–80% fewer
lines did not win adoption when verification got no easier. The frameworks that gained traction did so through
verification or through a product shipped with them. When LLMs make code nearly free to write, a pitch about
writing less code has nothing left to sell.

## 2. What is still slow

| Area | The pain | Evidence |
|---|---|---|
| **Verification** | Only 14% of IC/ASIC projects reached first-silicon success in 2024, the lowest in about two decades. Logic and functional flaws remain the leading cause of respins. | Wilson Research Group / Siemens [7][8] |
| **LLM verification** | Generating testbenches is named as *the* bottleneck in LLM RTL flows. LLM-written assertions are often vacuous. | [9][10] |
| **Simulation and emulation** | Vendors describe demand reaching "quadrillions of cycles" and sell cloud emulation capacity to meet peaks. Simulation alone cannot reach the cycle counts that software validation needs. | Synopsys, Siemens [11][12] |
| **Formal** | Effective, but it does not scale to large blocks. C-to-RTL equivalence "rarely converges against a microarchitectural implementation". | [13] |
| **Software** | Missing models are the main barrier to virtual prototypes. The models that exist are late and lag the RTL; OpenTitan's QEMU devices are pinned to an old release, some of them dummies. | [stakeholder-assessment.md §2.6](stakeholder-assessment.md) |
| **Micro-architecture vs physical design** | Late timing violations send work back to RTL. Vendors sell "shift-left" PPA estimation at RTL; Cadence claims 20–40% of implementation problems can be solved there. | Synopsys RTL Architect, Cadence RTL Design Studio [14][15] |

Today the usual answer to the software and performance gaps is a **surrogate model**: a SystemC, C++ or QEMU
model written by hand beside the RTL. These surrogates drift, and correlating them with the RTL becomes a
permanent program. Ampere, for example, runs daily correlation regressions and has refined that process over four
CPU generations ([stakeholder-assessment.md §2.7](stakeholder-assessment.md)).

## 3. The loop forming today, and its gaps

The industry is converging on a loop: **an LLM edits RTL, equivalence checking or simulation accepts the edit,
physical design reports back, and the loop repeats.** Sequential equivalence checking (SEC) tools such as Jasper
SEC and VC Formal SEQ check RTL against RTL [16]. The loop is a real advance, but it has four gaps.

1. **No anchor.** Each revision is checked against the one before it. Over many edits the chain drifts from
   the original intent, and only DV stands between the chain and silicon.
2. **SEC weakens when latency changes.** Retiming is manageable. Pipelining, buffering and changes in throughput
   alter cycle counts, and cycle-matched equivalence then does not apply [17].
3. **No performance model.** The effect of a micro-architecture choice is only *measured*, by simulating each
   revision, never *predicted*.
4. **Downstream models do not follow.** The software surrogate, the DV reference model and the formal properties
   do not move when the RTL does.

## 4. The proposition: one logical design, many projections

```
                       annotations (separate file): micro-architecture knobs
                                          |
        DV reference, scoreboard,         v
        coverage  <-------------  LOGICAL DESIGN  ------------->  RTL (lowered by fw-hdl,
                                  (G-form / P-form)               or hand/LLM-written + refinement check)
        formal target  <---------   channels, items,  -------->  timing annotation -> performance model
                                    guarded actions
        software model (untimed)  <-------+-------->  register map, headers, drivers
```

The logical design has properties that RTL lacks
([intent-model-roadmap.md §2](intent-model-roadmap.md)):

- **Transactions are explicit.** Channels carry typed items.
- **No scheduling registers.** There are no pipeline or stall registers.
- **Latency-insensitive meaning.** Behaviour is defined on item sequences, not on cycles (LRM CH.9, P.9).
- **Explicit concurrency.**
- **Function separate from timing.**

These properties make each projection possible. They are also why the logical design, and not the RTL, has to be
the source.

**Why not lift from RTL?** A credible software or performance model cannot be lifted from micro-architectural
RTL, because the transaction structure has been scheduled away into handshakes, pipelines and stall logic.
Recovering it is a research problem; the stakeholder assessment (§8.3) calls it "the research bet". Simulating
the RTL measures its performance, but each micro-architecture question then needs another RTL revision. For
existing IP, a logical model written beside the RTL and checked against it avoids that research problem (section
8). For new designs, which is where LLM-era work happens, writing the
logical design first avoids the problem.

**Why this is not ESL again.** Architects are wary of "model first, refine later" pitches because SystemC/ESL
stalled. ESL models were surrogates with no proven link to the RTL. Here the link is either construction (the RTL
is lowered from the logical design) or a check (the RTL is proven to refine it). That difference is the core of
the position.

## 5. Micro-architecture as named lowering decisions

Micro-architecture choices are written as **lowering controls in a file separate from the logical design**.
Examples:

- channel buffer depth and realization (a shared 2-slot buffer, a 1-slot buffer, a direct register drive);
- pipeline cuts within an action;
- fold or unfold factors;
- handshake versus fixed-latency stages;
- precompute moves, counter encodings and range splits;
- later, the ordering policy where the logical design allows reordering (section 10).

Keeping them separate does three things:

- The **oracle stays clean.** The logical design never carries micro-architecture, so it stays valid for every
  variant.
- **Incremental refinement can be audited.** Each change to the micro-architecture is a diff to the annotations,
  with its own estimate, synthesis result and check.
- **Variants are cheap.** One logical design and several annotation files give several implementations of one
  function, all checked against the same oracle.

### Evidence so far (axi_dma; [estimation-and-refinement.md §4.2](estimation-and-refinement.md))

- G-form and P-form axi_dma lower to RTL that passes the DMA bench in all 8 configurations. The G-form result
  matches the hand library's cycles and area (batch 8).
- The refinement loop chose five lowering options by itself and went from 6.46 ns / 36.5k µm² to 4.74 ns /
  28.6k µm² without changing the architecture (batch 10).
- Making full-rate channels a lowering choice took cycles per item from 1.68 to 1.16 (batch 12).
- Minimizing area at a throughput target: 20.1k µm², within 5% of the best hand design (A2gr) at A2gr's
  throughput (batch 14). **The best hand design still dominates the automatic area/throughput front.** The claim
  is therefore *fast, checked iteration*, not results better than hand design.

## 6. Better options and better estimates for LLMs

LLMs belong in the refinement loop. The question is what they edit.

| | LLM edits RTL | LLM chooses knobs on a logical design |
|---|---|---|
| Search space | Unbounded; many edits break function | The legal moves are explicit; channel meaning and declared rates hold by construction |
| Checking | RTL against the previous RTL; drift over a chain | Every variant against the same logical design |
| Estimates | Only after synthesis | Estimator first, then synthesis feedback mapped back to named actions and knobs |
| Performance model | Lost | Kept, because it comes from the same knobs (section 7) |
| Downstream models | Stale | Unaffected; they come from the logical design |

When an LLM finds an improvement that the knobs cannot express, that is useful information. The improvement
becomes a **new knob or a named rewrite pattern** (as the batch-12 source fix became the batch-13 "precompute"
move), and the space of checked moves grows. An edit outside the knob space can still be accepted through the
refinement check, but it keeps the equivalence proof and loses the performance model.

The pitch to the design team: **better options and better estimates for the LLM in your loop, and a check on
every step.**

## 7. Performance models from knobs

Because micro-architecture is a set of named knobs with known effects (buffer depth, stage count, fold factor,
handshake or fixed latency), performance can be **predicted from the knobs**, not only measured on RTL.

- **What-if before RTL.** "Fold by 4, deepen this channel to 2: what throughput, what latency?" is answered
  without generating RTL.
- **One calibration per knob, not per revision.** The performance model and the RTL share their knobs, so they
  stay in step by design.
- **Architects become real users.** Their main objection, models that drift from the RTL, goes away at block
  level.

**The condition: timing comes from the lowering itself.** On axi_dma, cycles per item were 1.68 against 1.20 for
the hand design until full-rate channels became a move. The gap came from how the lowering built channels, not
from any knob. A performance model built from a separate formula per knob would have missed it. So the lowering
must output a timing annotation for each action and channel from the same code path that emits the RTL, and the
annotation is checked against RTL cycle counts in regression.

**Two levels of performance model:**

1. **Analytic**, for fixed-rate parts: throughput and latency from the channel graph and action rates
   (marked-graph analysis; C5 in the roadmap).
2. **Timed logical simulation**, for data-dependent behaviour (arbitration, contention, memory latency,
   backpressure): the logical design runs with the lowering's per-action latencies attached. This is like
   approximately-timed TLM, except that the timing is derived rather than written by hand. It is slower than a
   formula and far faster than RTL.

## 8. Existing RTL: the half step

Most of a portfolio already exists as hand-written RTL, and the teams that need models need them for that IP.
Waiting for new designs to be written as logical designs would delay every benefit for software, DV and
architects. The half step serves them now.

### 8.1 A logical model kept in step with the RTL

For a chosen block, a logical model (G-form or P-form) is written beside the existing RTL, by a person or by an LLM
given the RTL, the specification and the DV environment. The RTL stays the source of the implementation. The
refinement check (C1) shows that the RTL refines the logical model. It runs on DV's traces in simulation, and
formally where proofs finish.

Ampere's approach to performance models (daily correlation regressions, 90% of tests within ±10%) shows that
organizations will pay to keep a model in step with RTL. The half step improves on it in two ways:

- **Function is checked exactly, not statistically.** Only timing is correlated within a tolerance (section 8.2).
- **Drift becomes a failed check with a counterexample.** A drifting surrogate turns into a drift detector: a
  release whose RTL no longer refines the model fails on a specific trace, and the model or the RTL is fixed
  there.

**How it differs from automated lifting.** [automated-lifting.md](automated-lifting.md) proposes recovering intent
from RTL automatically, and its automation rate per block is the research bet. The half step drops that bet:
writing the model is cheap with an LLM, and the check is what makes it trustworthy. Automated lifting, when it
works, lowers the cost of the same step; it is not needed to start.

**Who runs it.** The platform or modelling team, or DV ([stakeholder-assessment.md §8.2](stakeholder-assessment.md)).
Designers change nothing they sign off, and meet fw-hdl first as a checked model of their own block.

**What to measure.**
- The share of RTL releases that pass the check with no change to the model.
- The hours needed to update the model when a release fails.
- Whether an LLM can propose the model fix from the check's counterexample.

These make gate 2 of the stakeholder assessment (unattended per release) measurable.

**Requirement 1 matters more here.** Hand-written RTL is where legal reordering is most common. The half step
needs the reordering-tolerant oracle (section 10) at least as much as lowering does.

### 8.2 Fitting lowering knobs to the hand RTL

Given traces of the hand RTL from its DV regressions, find the knob settings whose emitted timing annotations best
match them. This is system identification. Several knobs leave a visible mark in traces:

| Knob | What reveals it in traces |
|---|---|
| Pipeline latency | Time from an input item to its output item |
| Throughput, fold factor | Cycles per item at steady state |
| Channel depth | Items in flight before backpressure reaches the input |
| Handshake vs fixed latency | Whether latency varies under backpressure |
| Arbitration, data-dependent stalls, speculation | Hard to identify; may need new knobs |

Each result is worth more than the one before:

1. **A performance model that can extrapolate.** Raw traces say what the block does today. Fitted knobs also
   answer "what if this channel were 4 deep, or this loop folded by 2?". That is what correlation programs such
   as Ampere's cannot give architects and software teams.
2. **A measure of knob coverage.** The error left after fitting shows what the knob space cannot express. A large
   residual points to a missing knob or rewrite pattern, so existing RTL becomes the training set for the lowering
   and a priority list for new moves.
3. **A path to migration.** If lowering with the fitted knobs reproduces the hand RTL cycle for cycle, sequential
   equivalence can link the two, and the block can move from hand-maintained to lowered whenever its owners
   choose. If it only comes close, the result is still a calibrated model and a list of the differences.

**Caveats.**
- Different knob settings can fit the same traces equally well. Present a fit as a model of the block's timing,
  not as a claim about how its RTL was built.
- A fit is only as good as the traces. DV regressions are the right source because they already exercise the
  corners.
- Traces show cycles, not period or area. Matching cycles does not mean matching timing closure; synthesis results
  can be added as a second fitting target.

**A test available now.** axi_dma has hand designs of the same function, and one of them (A2gr) is an LLM rewrite
of the architecture. Fit knobs to the hand variants' traces, check whether lowering with the fitted knobs
reproduces their cycles per item, and check whether the remaining gap to A2gr is the one batch 14 attributed to
channel realization and datapath architecture.

### 8.3 What it changes in the positioning

Day-one value no longer depends on teams writing new designs as logical designs. Software, DV and architects get
checked logical models of the IP they already own, and lowering becomes something a block can move to later. This
repeats the Verilog pattern ([intent-model-roadmap.md §1](intent-model-roadmap.md)): simulation and modelling came
first, and synthesis followed once a body of trusted descriptions existed.

## 9. What each team gets

| Team | Today | With fw-hdl |
|---|---|---|
| **Design (author)** | Free-form RTL edits; PD feedback mapped back by hand | Knob space, estimates and synthesis feedback mapped back to named actions; LLM proposals checked at every step |
| **DV** | Re-verifies every micro-architecture revision | **Develops against the logical design** from day one; **signs off implementation against logical** with an automated refinement check plus a performance regression |
| **Formal** | Proofs on RTL with all its scheduling state | Proofs on the smaller logical design, carried to RTL as far as the refinement relation reaches |
| **Software / platform** | Hand-written surrogate models that come late and drift | Untimed model at the first RTL drop for driver bring-up and OS boot; verified RTL for emulation as soon as the logical design passes DV, in builds tuned to each emulator; timed model for performance work; register map and headers from one source; for existing IP, a logical model checked against the RTL (section 8) |
| **Architects** | Performance models correlated to RTL by a permanent program | What-if from knobs, correlated by construction |
| **Program lead** | Emulator queues, late software, respins | Earlier software, fewer emulator hours, DV started earlier: the collective win |

**What verification still does for each variant.** Decoupling is not the same as removing verification. Each
variant still needs:

- the refinement check against the logical design;
- a performance regression, because item-stream equivalence ignores cycles by design;
- deadlock checks under its buffering, because in cyclic networks such as a CHI interconnect liveness can depend
  on buffer depth;
- everything outside the logical model: pin wrappers, clocking, CDC, reset, power, X-propagation, DFT.

Functional DV is done once, on the logical design. Each implementation gets an automated sign-off.

**What the software model covers.** An untimed model supports driver bring-up, register and DMA behaviour, and OS
boot. Performance tuning needs the timed model or emulation. A full system also needs processor models from
existing simulators (QEMU, Renode). fw-hdl supplies peripherals, accelerators and data movers.

## 10. What must be true

These are the requirements the position depends on. Each is a known gap or a piece of work in progress.

1. **The oracle must allow legal reordering.** P.9 today requires the same order and content on every channel.
   Many valuable micro-architectures reorder within what the protocol allows: out-of-order completion across
   transaction IDs, coalescing, skipping ahead. CHI allows a lot of this. The logical design needs a way to state
   permitted reorderings (per-ID ordering, nondeterminism), and the refinement check must accept any permitted
   order. Without this, the oracle rules out the variants physical design pushes toward. The proposal: per-key
   ordering as a channel parameter, matching AXI IDs and CHI TxnIDs, and a free-choice merge in the library
   ([source-language-and-adoption.md §8.2](source-language-and-adoption.md)).
2. **A general refinement check (C1).** "Never drifts" holds only while every path to RTL goes through the anchor.
   Lowered RTL cannot drift. Hand edits, LLM edits and netlist fixes from physical design are kept honest only by
   the check. It must work on traces in simulation, and formally where proofs finish, and report a verdict
   quickly.
3. **Timing annotations emitted by the lowering**, checked against RTL cycle counts in regression (section 7).
4. **A complete story for incremental refinement and late changes.** Readable lowered RTL with stable names for
   LEC and waveform debug. Annotations in an independent file. A defined answer for netlist fixes after RTL freeze:
   either they flow back as knobs or source changes, or the RTL becomes the source from freeze, under the
   refinement check.
5. **Checks that scale.** Formal latency-insensitive equivalence may not finish on interconnect-sized designs. The
   fallback, comparing simulation traces, is automated but must be fast.
6. **A software model emitter.** The software-model speed claim (at least 100× Verilator, exact at item level) is
   a hypothesis. The picorv32 result (75×) came from a hand-written process-level description.
7. **Logical models of existing RTL that are cheap to keep in step** (section 8.1): most releases pass the check
   unchanged, and failures are fixed in hours, ideally from an LLM's proposal.
8. **Emulation target profiles.** Annotation files tuned to each emulator's cost model (Palladium, Veloce Strato,
   FPGA-based), with partition cuts at channels, and cost models fitted from characterization runs
   ([emulation-target-profiles.md](emulation-target-profiles.md)).
9. **Emulation builds as configuration.** Substitutions, placement, target profile and instrumentation as files
   beside the design, with a generated harness, instead of a hand-made emulation fork; cuts and placement across
   mediated links chosen by analysis on the channel graph
   ([emulation-target-profiles.md §6](emulation-target-profiles.md),
   [mediated-link-partitioning.md](mediated-link-partitioning.md)).

## 11. Against the alternatives

| Alternative | What it optimizes | Where fw-hdl differs |
|---|---|---|
| Chisel, SpinalHDL, Amaranth and other embedded HDLs | Authoring | Authoring is no longer scarce; fw-hdl is SystemVerilog-hosted and aims at trust, models and exploration |
| C++ HLS (Catapult, Stratus) | Algorithmic datapaths | Covers control and protocol blocks; micro-architecture is explicit knobs, not scheduler output; RTL is readable and checked against a logical design |
| Vendor agents + SEC | LLM RTL generation, revision-to-revision checking | A fixed anchor; checks that survive latency changes; performance and software models from the same source |
| SystemC TLM / virtual prototypes | Early software | Models are projections with a proven link to the RTL, not surrogates |
| Bluespec and rule-based HDLs | Correct-by-construction concurrency | Standard SV host; logical semantics separated from micro-architecture; timing explained by named knobs |
| SV classes as the design source (fw-hdl's own earlier front end) | Abstraction and generator power | Modules first for design blocks; classes enter inside P-form when a block needs them, and carry the components that move between software and hardware (section 12) |

## 12. The source language: modules first, classes as they pay

Full treatment, with sources: [source-language-and-adoption.md](source-language-and-adoption.md).

**Why SystemVerilog modules and interfaces.** In the comparison that matters, both modules and classes are lowered
by fw-hdl, and a class-based build is assumed to elaborate statically with no aliasing. The anchor's properties
then belong to the elaborated IR, not the syntax, and the choice turns on four things:

1. **One source, not a surrogate.** Separately written TLM models drift from the RTL; they are written
   "independently, and often by different people" [18]. A higher-level source used for development pays: Google's
   codec team reports 99% of functional bugs found before RTL simulation, with test throughput 7–8 orders of
   magnitude above RTL [19].
2. **Reach before lowering.** A G-form block is synthesizable as written, so it goes to synthesis, formal and
   emulation with stock tools. Emulators accept only synthesizable code on the HDL side; classes stay on the host
   [20]. The point is not faster RTL but **verified RTL earlier**: DV runs on the logical design, so RTL from a
   default lowering is emulation-ready as soon as the logical design passes, and lowering can tune each build to
   the emulator it runs on ([emulation-target-profiles.md](emulation-target-profiles.md)).
3. **LLM fluency.** On the same 168 problems GPT-4 Turbo passed 72.2% in Verilog and 29.8–62.0% in five Python HDLs
   [21]; GPT-4o passed 69.5% in Verilog and 45.1% in Chisel [22]. Hardware meaning in another host language costs
   accuracy, even when the host is Python.
4. **The design team owns it, and DV already runs it.** UVM and SVA are the predominant DV standards [7]; `rv_if` is
   an ordinary interface for UVM and ordinary ports for cocotb. (This holds for ASIC and SoC teams; FPGA teams in
   Europe mostly write VHDL.)

Classes win one thing clearly: generator power for families and pluggable policies. So they are not excluded;
they are a rung on a ladder.

**The adoption ladder.** Each rung is taken per block, when the block needs it, and a design mixes rungs freely:

| Rung | Written as | Adds |
|---|---|---|
| 0 | Existing RTL with a logical model beside it (section 8) | Models for SW and DV |
| 1 | G-form | The anchor, with stock tools; early emulation |
| 2 | P-form | Sequencing without hand-written FSMs |
| 3 | Value classes inside P-form | Data types with behaviour |
| 4 | Classes that build structure statically | Generator power |
| 5 | C-form | Untimed behaviour to refine down from |

Classes start inside P-form because the LRM requires it: a construct only lowering can make synthesizable belongs
in P-form, and G-form must be synthesizable as written. Every rung keeps the same ports and the same meaning per
channel, so **moving a block up a rung is itself a refinement the oracle checks.**

**A second job for classes: components that move.** Transactors, traffic generators, memory models and checkers
sit in software for simulation and in hardware on an emulator. A class lowerable to hardware runs efficiently as
software in the SV simulator and lowers to synthesizable RTL for the box, behind one API, so its side of the link
becomes a per-platform setting rather than a rewrite. This content must work on the box but need not be design
quality, which makes it the best early use of classes and of LLM authoring. The design anchor stays in modules
([source-language-and-adoption.md §5.1](source-language-and-adoption.md)).

## 13. Proof points

| # | Demonstration | Shows | Status |
|---|---|---|---|
| 1 | axi_dma refined by the loop from G-form, compared with hand designs over a throughput sweep | Checked exploration | Done (batches 8–14) |
| 2 | **Knob sweep vs measured cycles**: sweep axi_dma's channel and fold knobs, predict cycles per item from emitted timing annotations, plot against RTL | Performance model correlated by construction | Next |
| 3 | Refinement check accepts or rejects hand and LLM RTL against the logical design; time to verdict | The anchor (C1) | Partly exists for axi_dma |
| 4 | An LLM in the loop choosing knobs vs editing RTL, same budget: acceptance rate, iterations, PPA | Better options for LLMs (C9) | Planned |
| 5 | A peripheral written as a logical design, lowered to RTL that passes its bench, emitted as a Renode model that boots Zephyr or Linux, with speed measured | Software model that cannot lag (C2) | Hypothesis; no emitter yet |
| 6 | chi_ic with a reordering-tolerant oracle | Requirement 1 on a real interconnect | In progress (fw-ic-chi-gpform) |
| 7 | **Knob fit to hand RTL**: fit knobs to the axi_dma hand variants' traces; compare lowered cycles with theirs and read the residual | Extrapolating performance model; knob coverage | Next; data exists |
| 8 | **Half step on an existing block**: a logical model beside an existing peripheral's RTL, checked across its upstream releases | Models of existing IP that stay in step | Planned |
| 9 | **Same source, tuned per emulator**: axi_dma lowered with the ASIC profile and a profile fitted to each platform; items per second and capacity, refinement check passing on every build | Verified RTL earlier; emulation throughput from knobs | Approach defined; local proxies first |
| 10 | **Emulation builds as configuration**: the CHI system's three hand-written bench views regenerated as configurations of one source, plus a substituted memory model and generated instrumentation; hand-written lines and hours to first run compared | Emulation setup from the channel graph, not a fork | Approach defined |

## 14. The pitch

> LLMs make RTL cheap. Everything around RTL is still slow: simulation, formal, software bring-up, and models that
> drift. fw-hdl keeps one logical design as the source. Software models, DV references, formal targets and
> performance models are projected from it. RTL is lowered from it or checked against it. Micro-architecture
> becomes a set of named knobs the LLM loop explores, with estimates to guide it and a proof at each step, and none
> of the other projections has to be redone.

## Sources

Vendor figures (speed-ups, the 20–40% claim) are as reported by the vendors and not independently verified. We
found no independent data on the cost of model drift.

1. Futurum, "Cadence ChipStack AI adds RTL Generation Agent".
   <https://futurumgroup.com/insights/cadence-chipstack-adds-rtl-generation-can-agents-code-production-silicon/>
2. Tom's Hardware, "The state of agentic AI in chip design tools in 2026".
   <https://www.tomshardware.com/tech-industry/semiconductors/the-state-of-agentic-ai-in-chip-design-tools-in-2026-cadence-synopsys-and-siemens-all-pitch-autonomous-engineers>
3. Futurum, "Synopsys, Cadence, and Siemens take agentic chip design autonomous at DAC".
   <https://futurumgroup.com/insights/synopsys-cadence-and-siemens-take-agentic-chip-design-autonomous-at-dac/>
4. RTL-OPT, arXiv 2601.01765. <https://arxiv.org/html/2601.01765v1>
5. CktEvo, arXiv 2603.08718. <https://arxiv.org/html/2603.08718>
6. TicTacBench, arXiv 2609.23363. <https://arxiv.org/pdf/2609.23363>
7. Siemens EDA / Wilson Research Group, 2024 IC/ASIC functional verification trend report.
   <https://resources.sw.siemens.com/en-US/white-paper-2024-wilson-research-group-ic-asic-functional-verification-trend-report/>
8. Siemens Verification Horizons, "Why first-silicon success is getting harder for system companies".
   <https://blogs.sw.siemens.com/verificationhorizons/2025/09/03/why-first-silicon-success-is-getting-harder-for-system-companies/>
9. Structured Testbench Generation for LLM-Driven HDL Design, arXiv 2606.12983. <https://arxiv.org/html/2606.12983>
10. Closing the Loop on LLM-Generated RTL Assertions, arXiv 2606.21451. <https://arxiv.org/html/2606.21451v1>
11. Synopsys, "Verification in the AI era: scaling to quadrillions of cycles".
    <https://www.synopsys.com/blogs/chip-design/verification-in-ai-era-scaling-software-driven-hardware-assisted-verification.html>
12. Siemens, "Veloce cloud capacity". <https://blogs.sw.siemens.com/hardware-assisted-verification/2026/01/12/veloce-cloud-capacity/>
13. Semiconductor Engineering, "Verified until it isn't: why datapath verification needs a new playbook".
    <https://semiengineering.com/verified-until-it-isnt-why-datapath-verification-needs-a-new-playbook/>
14. Synopsys RTL Architect datasheet.
    <https://origin-www.synopsys.com/content/dam/synopsys/implementation&signoff/datasheets/rtl-architect-ds.pdf>
15. Cadence RTL Design Studio. <https://www.cadence.com/en_US/home/resources/datasheets/cadence-rtl-design-studio-ds.html>
16. Cadence Jasper SEC App.
    <https://www.cadence.com/en_US/home/tools/system-design-and-verification/formal-and-static-verification/jasper-verification-platform/jaspergold-sequential-equivalence-checking-app.html>
17. Northwestern, equivalence checking for non-cycle-accurate transformations (NSF PAR).
18. University of Florida, reuse of RTL assertion checkers in TLM. <https://www.cise.ufl.edu/research/cad/Publications/vlsi13assertion.pdf>
19. Kuusela and Smullen, Google VCU, Hot Chips 33 (2021).
    <https://www.hc33.hotchips.org/assets/program/conference/day2/HC2021.Google.AkiKuusela.v03.pdf>
20. DVCon, "UVM and emulation: how to get your ultimate testbench acceleration speed-up".
    <https://dvcon-proceedings.org/wp-content/uploads/uvm-and-emulation-how-to-get-your-ultimate-testbench-acceleration-speed-up.pdf>
21. Batten et al., "PyHDL-Eval", MLCAD 2024. <https://www.csl.cornell.edu/~cbatten/pdfs/batten-pyhdl-eval-mlcad2024.pdf>
22. ReChisel, arXiv 2505.19734. <https://arxiv.org/html/2505.19734v1>
    <https://par.nsf.gov//servlets/purl/10412505>
