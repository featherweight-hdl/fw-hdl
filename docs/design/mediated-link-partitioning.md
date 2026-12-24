# Partitioning across mediated links, and placement as a knob

Status: design note, 2026-12-20. Analysis approach defined; nothing built. Related:
[emulation-target-profiles.md](emulation-target-profiles.md) (§5.2 M8 calibrates the host link; §6 emulation builds
as configuration), [source-language-and-adoption.md](source-language-and-adoption.md) §5.1 (movable components),
[scenario-performance-analysis.md](scenario-performance-analysis.md) (channel rates under a scenario),
[xtor-shell-plan.md](xtor-shell-plan.md) (core, shell and bridge from one transactor),
[fpga-system-stimulus.md](fpga-system-stimulus.md) (transport layer).

**Scope.** A *mediated link* carries data between two platforms through something that owns the transfer: the
host link of an emulator or FPGA prototype, PCIe or CXL between host and accelerator, cables between FPGAs, the
link between a virtual prototype and an emulator, and die-to-die links (UCIe, BoW) between chiplets. This is not
fw-hdl's task↔sync crossing (`fw_to_sync`/`fw_from_sync`), which is a boundary inside one platform; a transactor's
crossing often ends up at a mediated link, but the two are separate ideas.

## User benefit

- **Emulation and prototyping users** get the testbench–emulator split, multi-FPGA cuts and hybrid (virtual
  prototype + emulator) cuts chosen by analysis on the channel graph, before any compile, instead of found by
  trial.
- **Verification teams** get components (traffic generators, memory models, checkers) whose side of the link is a
  per-platform setting, not a rewrite.
- **Architects** get the same analysis for chiplet partitioning and hardware/software offload: which channels can
  cross a die-to-die or PCIe link, at what batching, with what loss.
- **The team** gets one calibration method (measure link parameters once per link) for all of these.

## 1. A mediated link, as parameters

| Parameter | Meaning | Examples |
|---|---|---|
| **t₀: fixed cost per message** | Time spent per transfer regardless of size: a host synchronization, a DMA doorbell, a packet header | Emulator host sync; PCIe transaction overhead |
| **B: bandwidth** | Payload rate once a transfer is running | Link width × rate, minus protocol overhead |
| **L: latency** | One-way time for one item | Microseconds for a host link; nanoseconds die to die |
| **M: largest message** | How many items one transfer can carry | Pipe or buffer depth; maximum payload size |
| **Coupling** | Whether the sender must wait for a reply before sending more (blocking) or may stream | Blocking calls vs SCE-MI pipes [1] |
| **Flow control owner** | Who holds credits: the mediator, not the design | Link-layer credits; pipe depth |
| **Message classes** | Independent streams multiplexed on the link, each with its own flow control | CHI request/response/data/snoop classes over a chip-to-chip link |

The emulation host link, PCIe, an FPGA-to-FPGA cable and a die-to-die link differ in the values, by orders of
magnitude, not in the parameters.

## 2. The efficiency curve

For a feed-forward stream of items of size s sent n per message:

> time per item ≈ t₀ / n + s / B

so throughput rises with batching until bandwidth dominates. Batching needs a producer that does not wait on the
consumer. For a channel inside a cycle (a request whose next request depends on the response):

> time per round trip ≈ 2L + 2t₀, and n ≤ the outstanding items the protocol allows

so throughput is set by latency and outstanding depth, not by bandwidth. The Analog Devices result recorded in our
earlier research (470× fewer syncs, 15× less runtime) is this curve.

## 3. The cut criterion

Every cut lands on channels (the IR contract, [source-language-and-adoption.md §4](source-language-and-adoption.md)),
so a cut is a set of channels. For each channel the static graph and a scenario give:

- **rate r:** items per cycle under the scenario ([scenario-performance-analysis.md](scenario-performance-analysis.md));
- **size s:** bits per item, from the channel's type;
- **round trip:** whether the channel lies on a cycle of channels, and how many items can be outstanding on it;
- **latency tolerance:** whether the receiver can accept items late without changing meaning, which CH.9 makes
  true by default and a performance-faithful profile may not.

**A good cut crosses feed-forward, batchable channels with low r·s.** A bad cut crosses a tight cycle. Cost of a
cut = Σ over crossed channels of time per item × items, with round-trip channels charged by §2's second form. The
analysis ranks candidate cuts before any build; calibration (§7) supplies t₀, B and L.

## 4. Placement as a knob

Some components can sit on either side of a link: a class lowered to hardware on one platform runs as software
on another ([source-language-and-adoption.md §5.1](source-language-and-adoption.md)). Their side becomes a setting
in the profile, and the cut criterion chooses it: **put each movable component on the side that makes its crossed
channels feed-forward and batchable.**

| Component | Usually placed | Because |
|---|---|---|
| Traffic generator | Hardware | Its channels to the DUT are tight and high-rate; its channel to the host (descriptor chains) batches |
| Scoreboard, coverage | Software | Monitor streams are feed-forward and batch freely |
| Memory model | Hardware when the DUT does dependent reads | Each read is a round trip; on the host it pays 2L + 2t₀ |
| Reference model | Software, or hardware when its input rate is high | Input batches; output only compared |
| Protocol checker | Hardware | Watches every cycle of a pin interface |

Simulation, acceleration, emulation, FPGA prototyping and hybrid emulation become **placement profiles of one
environment**, ranked by the same analysis.

## 5. Uses

| Use | Link | What is placed or cut |
|---|---|---|
| Co-emulation (TBA) | Host ↔ emulator | Testbench components |
| Hybrid emulation | Virtual prototype ↔ emulator | CPU subsystem in software, the rest in hardware |
| Multi-FPGA / multi-chip emulation | FPGA ↔ FPGA, chip ↔ chip | Design partitions (emulation note §4: cut placement, serialization) |
| Chiplet partitioning | UCIe, BoW | Design partitions across dies |
| Hardware/software offload | PCIe, CXL | Which functions run on the accelerator |

For chiplets the analysis is architectural: link parameters come from specifications and the cost includes
energy per bit and area, which this note does not model. Prior art works on netlists or architectural blocks:
ChipletPart partitions with a chiplet cost model and floorplanner [2]; RapidChiplet predicts inter-chiplet
latency and throughput quickly for design-space exploration [3]. What fw-hdl adds is a cut that lands on channels
with known meaning, so a partition is a checked refinement, and rates from scenarios on the logical design.

## 6. Requirements on fw-hdl

1. **Link descriptions** in the annotations: the §1 parameters, per profile.
2. **Cuts and placements** as annotations keyed by channel and instance path.
3. **Generated link adapters** on each crossed channel: batching, message-class mapping, credits sized to the
   link's round trip, and the transactor/bridge pair ([xtor-shell-plan.md](xtor-shell-plan.md)) when one side is
   software.
4. **The cut cost** as an estimator in the DSE loop, next to the emulator cost models.
5. **The refinement check across placements:** channel streams recorded on both placements of a movable component
   must match, so moving it is a checked step.
6. **The deadlock check** with link latency and credits included, for cuts through channel cycles.

## 7. Calibration

- **Host links:** microbenchmark M8 ([emulation-target-profiles.md §5.2](emulation-target-profiles.md)) sweeps
  items per message on each emulator and gives t₀ and B for that platform; it calibrates mediated links in general,
  not only the testbench split.
- **PCIe:** the same M8 sweep on an FPGA board with a PCIe host link.
- **FPGA ↔ FPGA:** M6 and M7 give hop cost and serialization.
- **Die to die:** specification values only; no hardware.

## 8. Probes

| ID | Question | Method |
|---|---|---|
| **X1** | Does the cut cost rank cuts as measured? | chi_ic system: three placements of the memory model and traffic generators; predicted against measured wall time in Verilator with a modelled link, then on one emulator |
| **X2** | Does moving a component stay checked? | The traffic generator in [demo-traffic-generator.md](demo-traffic-generator.md) as software and as hardware; channel streams compared |

## 9. Risks

- **Scenario dependence.** Rates come from a scenario; a cut good for one workload can be bad for another. Rank
  over a scenario set, and report the spread.
- **Vendor link APIs.** SCE-MI pipes are a standard [1]; vendors' faster paths are not. One adapter backend per
  platform.
- **Performance-faithful profiles** may not tolerate link latency on all channels; the cut must then preserve
  cycles (FireAxe's exact mode, emulation note §8), at a speed cost.

## Sources

1. Accellera, SCE-MI 2.4 reference manual (2016). <https://eda.org/images/downloads/standards/sce-mi/SCE-MI_v24-Nov2016.pdf>
2. Graening, Gupta, Kahng, Pramanik, Wang, "ChipletPart: cost-aware partitioning for 2.5D systems", arXiv
   2507.19819. <https://arxiv.org/abs/2507.19819>
3. Iff, Bruggmann, Besta, Benini, Hoefler, "RapidChiplet: a toolchain for rapid design space exploration of
   chiplet architectures", arXiv 2311.06081. <https://arxiv.org/abs/2311.06081>
