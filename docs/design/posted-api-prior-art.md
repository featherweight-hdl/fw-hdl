# Prior art for the posted-method API

This report checks the method-network design in [posted-api.md](posted-api.md) against prior work, to find out what is new and what was learned the hard way elsewhere. Researched 2026-11-28. Four papers were read in full: Cuttlesim, UMOC, LSE and the KBS2 modular-compilation paper. Everything else comes from abstracts, documentation and the SystemC HLS 2.0 public-review draft in this repo.

## Summary

None of the individual mechanisms is new. Each has a close precedent: queries, latches, valid-notify, queues, "same API, semantics from the implementation", fixed-point settle, and merged activation.

The novel part is putting them together as a **general rule for arbitrary method interfaces**:
- the connection implementation is chosen per method at connect time, from a set the API declares, and the glue is generated;
- posted calls are driven like wires;
- a statically checked state rule is built on one library element, the comb evaluator;
- everything lowers to RTL and also runs in a fast simulator.

Two systems come closest. LSE settled method networks under synchronous-reactive semantics, but only as a simulator. PyMTL3 has method ports and implementations that can be swapped, but no settling and no lowering of method-level comb. SystemC never gave method calls a meaning between components. The HLS 2.0 draft forbids it: §7.3 says interface method calls "can cross module boundaries without well-defined rules for translation to pin-level interfaces".

## SystemC and the HLS 2.0 draft

- **IEEE 1666.**
  - An interface method call (IMC) is a plain C++ call. It runs in the caller's process and has no meaning of its own.
  - Settling exists only as signals plus delta cycles.
  - `sc_event::notify(SC_ZERO_TIME)` merges repeated notifications into one activation. This is the nearest thing to our comb evaluator.
- **HLS 2.0 draft.**
  - Deriving from `sc_port`/`sc_export` is Not Supported (§7.3).
  - Modules communicate "only through sc_in and sc_out ports … or array variables mapped to memories" (§7).
  - A modular port (§7.4) is a bundle of signals plus member functions. Its basic ports are flattened into the parent, so a call drives the caller's own pins and never reaches the other module.
- **Channels (§18).** These are MatchLib-like: `msg_*` valid/ready, `msg_dv` (valid only, overwrite), FIFOs and rendezvous.
  - They are called only from clocked threads, and each endpoint is tied to one process (SC_HLS-102).
  - The implementation is chosen by instantiation or view tag, not by the binding.
- **Process rules.**
  - Non-signal variables "shall be read and written by a single process" (§7).
  - `sc_signal` has one writer.
  - Sensitivity is static, and `sc_event`/`next_trigger` are Not Supported.
- **Gaps relative to our design.**
  - No comb calls between components.
  - No settle rounds.
  - No posted calls.
  - No queries with edge semantics.
  - No connect-time implementation choice.
  - No method calls from comb code.

## Precedent by element

| posted-api.md element | Closest precedent |
|---|---|
| Queries, step sees pre-update and comb sees post-update (Q2) | BSV value methods; Kôika read0/read1; BSV CReg/EHR ports |
| forward | SystemC IMC; BSV and PyMTL3 method inlining |
| latch | Kôika write1; BSV register write; Lustre `pre` |
| valid-notify | BSV RWire/PulseWire; LSE ENABLE |
| queue (bounded lowers to FIFO) | BSV FIFO family; MatchLib Connections; XLS channel FIFO config |
| Same API, semantics from the implementation | BSV mkFIFO/mkLFIFO/mkBypassFIFO; PyMTL3 UMOC constraint flipping; MatchLib; XLS `depth=0` |
| Two writers is an error (P6) | Esterel valued signals without a combine function; BSV conflicts; SystemC one-writer |
| Fixed-point settle of a network | Ptolemy SR (Edwards & Lee 2003); LSE heterogeneous SR |
| Evaluator: many triggers, one activation per round (S2) | SystemC delta-notification merging; ESSENT activity triggers |
| State rule (S1) | SCCharts sequentially constructive "initialize-update-read"; SystemC one-process rule |
| No queries across clock domains (Q7) | BSV clock-domain rules |
| Multi-cycle splitting (M1–M5) | Karczmarek & Arvind (ICCAD 2008); Carloni latency-insensitive design; Cortadella elastic circuits; bounded dataflow networks (MEMOCODE 2009); TL-Verilog timing abstraction |
| `run()` as a proc | XLS procs; SystemC `SC_CTHREAD` |

## Systems in more detail

- **Bluespec (BSV/Classic).**
  - Overlaps:
    - Value methods are our queries.
    - RWire is valid-notify.
    - The FIFO family shows one API with several timings.
    - The `path` pragma declares comb paths from method arguments to results.
  - Differs:
    - Bluespec is built on atomic rules and a scheduler that resolves conflicts by suppressing rules. We have no atomicity or guards: calls settle like wires.
- **Kôika / Cuttlesim (PLDI 2020, ASPLOS 2021).**
  - Its register ports are the precise form of our pre-update/post-update split.
  - Cuttlesim is "often two to three times faster" than simulating at circuit level. It gets this from knowing the control flow, such as skipping the mux branch that isn't taken, not from method calls as such. Its edge is "narrower" on logic that is mostly combinational.
- **PyMTL3 / UMOC (IEEE Micro 2020, DAC 2021).**
  - It has `@method_port` caller and callee ports. Flipping a local constraint (`deq < enq`) turns a pipeline into a bypass over the same methods, which is precedent for choosing semantics by implementation.
  - Methods run once per cycle in a static order. Blocks that call methods may not sit inside a combinational loop (an SCC).
- **LSE, the Liberty Simulation Environment (TOCS 2006).**
  - This is the closest forerunner. It had heterogeneous synchronous-reactive semantics over component connections carrying DATA/ENABLE/ACK.
  - It derived a static schedule of method invocations, and its models outperformed SystemC.
  - It was a simulator only and did not lower to RTL.
- **Ptolemy SR, Esterel and SCCharts.**
  - These give the formal basis: monotonic blocks plus an "unknown" bottom value give a deterministic fixed point even with instantaneous feedback.
  - Esterel rejects programs that are not constructive.
- **MatchLib, XLS channels and Anvil.**
  - In MatchLib and XLS, the implementation is chosen per channel.
  - MatchLib needed a separate "sim-accurate" mode to make the SystemC model match the HLS-generated RTL.
  - Anvil (ASPLOS 2026) gives the most typed treatment of timing per interface.
- **Fast simulators.**
  - ESSENT is 1.5–11.5x faster than Verilator, relying on activity factors around 3%. RepCut parallelizes by partitioning. Arcilator runs at about Verilator speed.
  - In all of them the gain comes from static scheduling, skipping inactive work and knowing the control flow.

## What appears new

1. **Per-method connection polymorphism as a general rule.** The API marks the implementations it allows, one is chosen per method at connect time, and the glue is generated. Precedent does this only per channel or per primitive.
2. **Posted calls with wire semantics.** The latest call wins, a re-evaluation withdraws its previous call, and posting from comb breaks recursion.
3. **The comb evaluator as the one primitive.** Signals, latches and comb are built from it. The reader rule and "writing without triggering is an error" are checked statically.
4. **The combination as a whole.** One SV-class description covers comb, step, `run()` procs and task crossings. It targets both a bespoke C simulator and RTL.

## Warnings from prior work, and how posted-api.md stands

| Warning | Source | posted-api.md today | Action |
|---|---|---|---|
| Withdrawal is not monotonic, so a settle with feedback can oscillate | Edwards & Lee (needs monotonic blocks); Esterel constructiveness; PyMTL3 bans method blocks in SCCs | Loops are cycles in the trigger graph, found statically, and rt-sv bounds the rounds (S2) | State outright that an acyclic trigger graph, with loops only through a latch, *is* the convergence guarantee, and that the round bound is a backstop, not the semantics |
| Combinational paths through methods appear only after composition, and modular compilation is hard | BSV `path`, conflict matrices conservative at boundaries, bsc flattening (Vijayaraghavan, Dave & Arvind, MEMOCODE 2013) | Paths are followed through query bodies (Q4) | Plan a per-component path summary (method argument → result or trigger) so checks compose without flattening |
| Method-level timing drifts from RTL | MatchLib sim-accurate mode; `sc_port` synthesis never standardized | The class model and the lowered model share one semantics | Keep the mixed-sim equivalence tests (as in `test_sync_xing_mixed.py`) for every connection implementation |
| Bypass channels create comb loops | XLS zstd valid-loop PR | Same as the first row | Same as the first row |
| Speed claims have limits | Cuttlesim "narrower" on comb-heavy logic; ESSENT depends on low activity | Goal: faster than settling comb at signal level | Benchmark against Verilator on comb-heavy as well as control-heavy designs; keep evaluator overhead per activation small; derive a static order on the acyclic fast path (P4) |
| Generated wires hide long comb paths | BSV RWire/BypassWire experience | Evaluators are inserted for the user (S2) | Report generated evaluators and the comb paths through methods in the lowering report |

## Bearing on the C-simulator goal

The precedent suggests the speed comes from three things:
- static scheduling of the acyclic part;
- activity skipping, for which evaluators give method-granular triggers for free;
- knowing the control flow, which comes for free when a method body is compiled to C.

Method calls carry more structure than a flat netlist: arguments are typed, posted calls are explicit, and the trigger edges are declared. A bespoke simulator can exploit all of these, and Verilator and ESSENT have to infer them. This is the strongest argument for the C-simulator goal. It has not been measured yet.

## Sources

- Rosenband & Arvind, *Modular Scheduling of Guarded Atomic Actions*, DAC 2004 — https://csg.csail.mit.edu/pubs/memos/Memo-468/memo-468.pdf
- Rosenband, *The Ephemeral History Register*, MEMOCODE 2004 — https://csg.csail.mit.edu/pubs/memos/Memo-479/memo479.pdf
- BSV Reference Guide — https://csg.csail.mit.edu/6.175/resources/bsv-reference-guide.pdf
- Karczmarek & Arvind, *Synthesis from Multi-Cycle Atomic Actions as a Solution to the Timing Closure Problem*, ICCAD 2008
- Bourgeat et al., *The Essence of Bluespec*, PLDI 2020 — https://adam.chlipala.net/papers/KoikaPLDI20/KoikaPLDI20.pdf
- Pit-Claudel et al., *Effective Simulation and Debugging for a High-Level Hardware Language Using Software Compilers*, ASPLOS 2021 — https://people.csail.mit.edu/stellal/papers/cuttlesim-ASPLOS21.pdf
- Jiang et al., *PyMTL3*, IEEE Micro 2020 — https://www.csl.cornell.edu/~cbatten/pdfs/jiang-pymtl3-ieeemicro2020.pdf
- Jiang et al., *UMOC*, DAC 2021 — https://www.csl.cornell.edu/~cbatten/pdfs/jiang-pymtl3-umoc-dac2021.pdf
- Accellera, *SystemC Synthesizable Subset 1.4.7* — https://www.accellera.org/images/downloads/standards/systemc/SystemC_Synthesis_Subset_1_4_7.pdf
- SystemC HLS 2.0 public review draft — `systemc-hls-std-2.0-public-review.md` (repo root, untracked)
- Khailany et al., *A Modular Digital VLSI Flow for High-Productivity SoC Design* (MatchLib), DAC 2018 — https://ctorng.com/pdfs/khailany-nvidia-matchlib-dac2018.pdf
- Edwards & Lee, *The Semantics and Execution of a Synchronous Block-Diagram Language*, SCP 2003 — https://ptolemy.berkeley.edu/papers/02/blockdiagram2/blockdiagram2.pdf
- Vachharajani et al., *The Liberty Simulation Environment*, ACM TOCS 2006 — https://liberty.princeton.edu/Publications/tocs_lse.pdf
- von Hanxleden et al., *SCCharts*, PLDI 2014 — https://rtsys.informatik.uni-kiel.de/~biblio/downloads/papers/pldi14.pdf
- Vijayaraghavan & Arvind, *Bounded Dataflow Networks and Latency-Insensitive Circuits*, MEMOCODE 2009
- XLS comb valid-loop fix — https://github.com/google/xls/pull/5374
- Anvil, ASPLOS 2026 — https://arxiv.org/abs/2503.19447
- Beamer & Donofrio, *Efficiently Exploiting Low Activity Factors to Accelerate RTL Simulation* (ESSENT), DAC 2020 — https://scottbeamer.net/pubs/beamer-dac2020.pdf
- Arcilator, LLVM Dev Mtg 2023 — https://llvm.org/devmtg/2023-10/slides/techtalks/Erhart-Arcilator-FastAndCycleAccurateHardwareSimulationInCIRCT.pdf
