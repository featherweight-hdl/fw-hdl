# Emulation: verified RTL earlier, and lowering tuned to each emulator

Status: design note, 2026-12-20. Characterization approach defined (§5); emulation builds as configuration
(§6); nothing built. Palladium, Veloce Strato
and an FPGA-based platform (Primo or ZeBu) are available to the team for characterization sessions. Related:
[source-language-and-adoption.md](source-language-and-adoption.md) §7 (early emulation from a default lowering),
[positioning-whitepaper.md](positioning-whitepaper.md) §5 (knobs) and §9 (what each team gets),
[scenario-performance-analysis.md](scenario-performance-analysis.md) (analysis on the channel graph),
[estimation-and-refinement.md](estimation-and-refinement.md) §4.2 (the DSE loop this reuses),
[mediated-link-partitioning.md](mediated-link-partitioning.md) (cuts and placement across links).

## User benefit

- **Software and system teams** get emulation-ready RTL whose function is already verified as soon as the logical
  design passes DV, not when hand RTL reaches DV maturity. Their emulation hours go to software, not to finding RTL
  bugs.
- **Emulation users** get a build tuned to the platform they run on (Palladium, Veloce Strato, an FPGA-based
  system), from the same source as the ASIC, with no emulation fork of the RTL, checked by the same refinement check.
- **DV acceleration** gets channels that map onto streaming transactors and can be buffered deeply at the host
  boundary, so each host synchronization moves many items.
- **Emulation engineers** set up a build as a configuration (substitutions, placement, profile,
  instrumentation) with a generated harness, instead of a hand-made fork with hand-written tops (§6).
- **The team** gets a way to measure each platform's cost model, instead of relying on vendor folklore, and a DSE
  loop that optimizes against it.

## 1. Two claims

**C-E1. Verified synthesizable RTL arrives earlier.** Software starts on emulation once the RTL is "stable enough
for a prototype build", and RTL readiness is "often the first practical failure point" [1]. With fw-hdl:

1. DV develops against the logical design from day one, so function is verified before any micro-architecture
   exists.
2. Lowering with default knobs gives RTL whose function matches the logical design, by construction, and checked
   by the refinement check (C1) on the lowered RTL so trust doesn't rest on the lowering being correct.
3. So the emulation entry gate is met when the logical design passes DV.

"Verified" here means function at the level of item streams on channels. Pin wrappers, clocking, CDC and
performance fidelity still need their own checks.

**C-E2. Lowering can target each emulator's cost model.** Emulators differ in what limits their speed (§2), and
none of them shares the ASIC's objective. The logical design gives lowering freedoms that plain RTL does not:
registers can be inserted on any channel, payloads serialized across a cut, lanes replicated, all without changing
meaning (CH.9). A cycle-preserving tool working on hand RTL can do none of these.

Today, teams change ASIC RTL by hand for emulation and prototyping: converting clock gating, remapping memories
[2], black-boxing unused logic and building one snapshot per firmware feature set [3]. Each is a fork of the RTL
that can drift. Here a platform build is a different annotations file on the same source.

## 2. What limits each platform

| Platform | Engine | What sets speed | Confidence |
|---|---|---|---|
| **Cadence Palladium** | Arrays of Boolean processors; Cadence left FPGAs after Quickturn [4] | One logic level per emulation step; a path n levels deep costs n·t, so the deepest chain anywhere sets the rate [5]. Synchronous to the fastest clock; unrelated clock ratios slow execution [6][7]. Deep carry chains are costly enough that Cadence patented hardware for them [8]. About 1 MHz in practice [9]. | Mechanism documented in patents (older generations); Z3 specifics proprietary |
| **Siemens Veloce Strato** | Custom 7 nm Crystal X reconfigurable chips, up to about 40 B gates [10]; custom FPGAs give fast, correct-by-construction compiles and visibility [11] | Not public. Hypothesis: FPGA-like, with logic depth and chip-to-chip hops mattering, but no timing closure | Unknown: fit it (§5) |
| **FPGA-based: Veloce Primo / proFPGA, Synopsys ZeBu EP / HAPS** | AMD Versal VP1902 [12][13] | Frequency is internal FPGA delay plus interconnect delay; up to about 10 MHz [14]. A path crossing FPGAs costs its delay times the pin-multiplexing (TDM) ratio [15]. Hops on critical paths matter more than cut size [16]. Siemens claims Primo runs about 5× faster than Strato [13]. | Documented |
| **All: the host link** | Co-emulation | One sync per cycle runs the system at the rate of the slowest engine; transactions move a burst per sync [17]. Cutting syncs 470× cut runtime 15× (Analog Devices, recorded in our earlier research). | Documented |

## 3. Objectives and profiles

On an emulator, area is nearly free up to the allocated capacity, and what costs money is capacity × time on a
shared machine. The objective is:

> **items per wall-clock second** = emulated clock rate × items per emulated cycle − time lost to host syncs,
> within a capacity budget. For a regression farm: minimize capacity × time.

A **target profile** is a cost model plus a knob policy, stored as its own annotations file. Two kinds per
platform:

| Kind | Knobs | For | Timing |
|---|---|---|---|
| **Bring-up** | Chosen by the platform's cost model | Driver, firmware and OS bring-up; functional regressions at the highest speed | Not the ASIC's. The timing model can translate per-transaction cycles to predicted ASIC cycles where analysis covers it. |
| **Performance-faithful** | The ASIC's knobs | Performance work; timing-sensitive software | Cycle-faithful to the ASIC RTL |

**What software can see.** Item-stream equivalence preserves function. Software can also see timing: performance
counters, timeouts, polling loops, interrupt latency, watchdogs and races. A bring-up build changes those. If a
profile uses permitted reorderings, software sees a different legal order: good for robustness testing, bad for
reproducing a silicon trace. The register map, reset values and interrupt meaning belong to the logical design and
are the same in every profile.

**Placement profiles.** A profile also says which side of each mediated link every movable component sits on
(traffic generators, memory models, checkers). Simulation, acceleration, emulation and hybrid emulation are then
placements of one environment, chosen by the cut analysis in
[mediated-link-partitioning.md](mediated-link-partitioning.md).

## 4. Knobs, per platform

| Knob | Palladium | Strato | FPGA-based | Exists today? |
|---|---|---|---|---|
| Pipeline cuts / relay stations on channels | Cut the deepest path anywhere | Likely useful | Cut critical paths; register both sides of a partition cut | Partly (channel buffering) |
| Lane replication (unfold) | Raise items per cycle at the same depth | ? | Limited by LUTs | Fold/unfold factors exist |
| Arithmetic style | Log-depth (prefix adders, trees) | ? | Ripple on hard carry chains; DSP blocks | No |
| Memory mapping | Emulator memory; backdoor load for software images | Same | BRAM/URAM; backdoor load | No |
| Clocking | One clock with enables | Same | Enables, never gated clocks | N.8 gives one domain |
| Partition cut placement | Board/domain boundaries | Chip boundaries | FPGA boundaries; at channels only | No |
| Payload serialization across a cut | – | ? | Trade TDM ratio for latency | No |
| Credit / skid depth at a cut | – | ? | Size to the cut's round trip; deadlock check on cycles | Partly |
| Host-boundary channel depth | Batch items per sync | Same | Same | Yes (channel depth) |
| Channel transaction recorders | Cheap visibility | Same | Same | No |

## 5. Characterization approach

### 5.1 Principles

- **Fit, don't guess.** Each platform's cost model is learned from sweeps, the same system-identification idea as
  fitting knobs to hand RTL ([positioning-whitepaper.md §8.2](positioning-whitepaper.md)). Vendor documentation
  sets the model's form where it exists (§2); the data sets its coefficients.
- **Separate the platform from the design.** Microbenchmarks isolate one factor each; real blocks test whether the
  fitted model transfers.
- **Plain lowered SV in, nothing vendor-specific in the design.** A thin per-platform shell (clock, reset, memory
  initialization, transactor binding) is the only platform code.
- **Few, well-prepared sessions.** Everything is generated, dry-run in Verilator and checked with local proxies
  before a session, so emulator time goes to measurement.
- **Every run is also a correctness run.** Channel transaction recorders feed the refinement check, so a fast build
  that is wrong is caught in the same session.

### 5.2 The kit

**Microbenchmarks.** Each is a small G-form logical design with one swept knob, lowered to plain SV. All carry a
channel source and sink so items per second can be measured.

| ID | Isolates | Swept | Expected sensitivity |
|---|---|---|---|
| M1 | Logic depth | Depth of a combinational chain between channel registers (4…256 LUT4 levels) | Palladium: strong, roughly linear. FPGA: via internal delay. Strato: unknown. |
| M2 | Width | Lanes of an identical pipeline (1…64) at fixed depth | Capacity rises; speed flat until capacity or routing limits |
| M3 | Arithmetic style | Ripple vs prefix adders; array vs tree multipliers; widths 16…128 | Palladium prefers log depth; FPGA prefers ripple on carry chains |
| M4 | Memories | Size, ports, width; register file vs memory mapping | Capacity and speed per memory style |
| M5 | Clocks | Two clocks at ratios 1:1, 1:2, 1:3, 2:3, unrelated | Palladium: speed follows the ratios. Others: smaller effect. |
| M6 | Partition cuts | One channel forced across a chip/FPGA boundary; relay stations 0…3 | FPGA and Strato: hop cost. Palladium: board boundary. |
| M7 | Serialization | Payload width across the cut, serialized 1×…16× | FPGA: TDM ratio against latency |
| M8 | Host link | Host-boundary channel depth 1…4096; items per transactor message | All: syncs per item; wall time. Gives t₀ and B for the mediated-link model |
| M9 | Fill | Replicate a block to fill 10%…90% of the allocation | Speed against utilization; capacity units per gate |

**Real blocks.** axi_dma with five knob settings: the ASIC setting, the batch-14 setting, and one per platform
chosen from the fitted model in a second session. chi_ic later, for cyclic channels and deadlock under buffering.

**Local proxies, ready before any session:**
- yosys `abc -lut 4` logic depth as a proxy for Palladium steps (M1–M3);
- nextpnr fmax and resources on a local FPGA family as an FPGA-shape proxy (M1–M4, M7);
- Verilator runs of M8 for sync counts.

The first session tests whether the proxies rank configurations the same way the platforms do. If they do, later
sweeps are pruned on the proxies and only the front is run on hardware.

### 5.3 What each run records

One record per run (YAML or JSON):

- **Identity:** platform, hardware and software versions, design source hash, annotations hash, knob values,
  microbenchmark ID.
- **Compile:** wall time; capacity used (gates, domains, boards, FPGAs, LUTs, memories); reported emulation
  frequency or step count; partition statistics (cuts, hops, TDM ratios).
- **Run:** emulated cycles per second; items per second at the channel sinks; host syncs; items per sync.
- **Correctness:** refinement-check verdict on the recorded channel transactions; scoreboard result.

### 5.4 Model forms to fit

Starting hypotheses, refined by the data:

- **Palladium:** f ≈ 1 / (a + b·D_max) × g(clock ratios); capacity ≈ c·gates + memories. D_max is the deepest
  logic chain; check how well the yosys proxy predicts it.
- **Strato:** start with the FPGA form below and let the fit decide which terms matter.
- **FPGA-based:** f ≈ 1 / (d_int + R_TDM·d_hop·H); d_int from the deepest on-chip path, H the hops on the worst
  path, R_TDM the multiplexing ratio.
- **Host link, all platforms:** wall time ≈ cycles / f + syncs · t_sync.

### 5.5 Sessions

| Session | Per platform | Runs |
|---|---|---|
| **S1: shape** | About a day each | M1, M2, M8 at five points each; axi_dma at the ASIC and batch-14 settings; proxy check |
| **S2: detail** | About a day each | M3–M7, M9; repeat runs for variance |
| **S3: transfer** | Half a day each | axi_dma with the profile chosen by the fitted model; predicted against measured |

FPGA-based compiles take hours, so S2 on those platforms prunes with the proxies.

### 5.6 What to build first (locally)

1. A microbenchmark generator: parameterized G-form sources plus their annotations, lowered by the normal flow.
2. Platform shells, one per platform: clock, reset, memory backdoor, and channel transactors at the host boundary
   in each vendor's streaming interface. These are the only vendor-specific code.
3. Synthesizable channel transaction recorders, and a reader that feeds recordings to the refinement check.
4. The record schema and a fitting script (least squares over §5.4's forms; held-out validation).
5. Dry runs of every microbenchmark in Verilator, and the proxy numbers, before S1.

### 5.7 Exit criteria

- The fitted model predicts held-out configurations' emulation frequency within 15% on each platform.
- On at least one platform, the profile the model chooses for axi_dma beats the ASIC setting's items per second by
  at least 2× within the same capacity. This is a hypothesis; the size of the gain is the result.
- Every run's refinement check passes, or the failures are explained.

## 6. Emulation builds as configuration, not forks

Setting up an emulation build is slow in three places: building the emulation design, wiring its
connections, and writing the support content that must run on the box. Most of that work recovers structure
plain RTL doesn't record: where the transaction boundaries are, what each port carries, which blocks can be
swapped. An fw-hdl design records it in its channels, so most of a build can be configured or generated.

### 6.1 The three costs

| Cost | Done by hand today | With fw-hdl | Why it can |
|---|---|---|---|
| **The emulation design** | A forked top: memories remapped, PHYs and analog parts stubbed, clocks simplified, blocks black-boxed or replaced by models [2][3] | A configuration: design + substitutions + placement + target profile. Lowering produces the build | A substitute with the same item streams on its channels is a legal replacement (P.9); the refinement check confirms it |
| **The connections** | Hand-written HDL and HVL tops: transactor instances, host-link pipes, clock and reset, preload paths | A generated harness: each external channel gets a transactor and a host proxy, placed by the profile | Ports are typed channels, so the transactor follows from the type; [xtor-shell-plan.md](xtor-shell-plan.md) §6 already sets out integration generation |
| **Support content** | Synthesizable BFMs, memory and peripheral models, traffic generators, checkers and trace logic, written by hand, often twice (simulation and emulation) | Classes written once: software in simulation, lowered for the box | Movable components ([source-language-and-adoption.md §5.1](source-language-and-adoption.md)) |

**A configuration**, kept as files beside the annotations:

- **Substitutions:** instance path → replacement (a model class, a stub, an emulator memory), each checked on its
  channels.
- **Placement:** which side of each mediated link each movable component sits on
  ([mediated-link-partitioning.md](mediated-link-partitioning.md) §4).
- **Target profile:** knobs for the platform (§3, §4).
- **Instrumentation set:** §6.3.

One design, many configurations: simulation, each emulator, FPGA prototype, hybrid emulation. None is a fork.

### 6.2 The quality bar for support content

Support content need not be design quality, but it must work on the box. Precisely:

- **Required:** synthesizes for the target; bounded resources; fits the capacity budget; its channel streams match
  its simulation placement (the refinement check).
- **Not required:** PPA work, sign-off, DFT, design review to silicon standard.

That bar suits classes (abstraction without efficient hardware), default lowering (capacity is the only budget)
and LLM authoring (lower stakes, high volume, every output checked against its software placement before it
reaches the box).

### 6.3 Generated instrumentation

Every channel is a transaction boundary, so debug content can be generated and chosen per configuration:

- channel transaction recorders: transaction-level traces, far cheaper than full-visibility capture;
- triggers on transaction patterns rather than signal values;
- per-channel counters (occupancy, stall cycles, throughput), feeding
  [scenario-performance-analysis.md](scenario-performance-analysis.md);
- protocol checkers derived from the channel contract.

### 6.4 What stays outside

- Real-world I/O (speed bridges, in-circuit setups) and analog or PHY behaviour: vendor parts; we generate only
  the channel side.
- Clocking: N.8 gives one domain per module, so multi-clock designs need the multi-domain story before the
  harness generator covers them.
- Vendor host-link APIs: one backend per platform, the shells of §5.6.

### 6.5 Probe E1: the CHI system as configurations

The CHI interconnect bench (`fw-ic-chi-gpform`, `tests/uvm/tb/`) has three hand-written HDL/HVL top pairs, for
the RTL, transactor and TLM views: about 600 lines, including link wrappers and an RTL package.

1. Generate the same three views as configurations of one source, with a generated harness.
2. Compare: lines written by hand; hours to a first passing run in simulation and on each emulator.
3. Add one substitution (a memory model as a lowered class) and one instrumentation set; check that the
   simulation and emulator runs give the same channel streams.

**Exit:** the generated harness reproduces the hand-written views' results, and each new view costs a
configuration file, not a new top pair.

## 7. Requirements on fw-hdl

1. New knobs: lane replication beyond fold factors, arithmetic style, memory mapping, partition-cut placement with
   relay stations, payload serialization (§4).
2. A deadlock check whenever buffering changes on a cycle of channels (half relay stations in loops can deadlock
   [18]).
3. Platform shells generated from the channel types.
4. Channel transaction recorders as a lowering option, and the refinement check reading their output.
5. Cost models as estimators in the DSE loop, alongside synthesis.
6. Configurations (§6.1): substitutions and placement as annotations keyed by instance path, each substitution
   checked on its channels.
7. A harness generator from the channel types and the placement, building on
   [xtor-shell-plan.md](xtor-shell-plan.md) §6.
8. Generated instrumentation (§6.3) as a lowering option.

## 8. Prior art

- **LEAP** (Fleming, Adler, Pellauer, Parashar, Arvind, Emer, FPGA 2012) partitions across FPGAs automatically over
  explicitly programmed latency-insensitive links [19]. fw-hdl gets latency-insensitivity from the source.
- **FireSim / Golden Gate / FireAxe** decouple target cycles from host cycles with latency-insensitive bounded
  dataflow networks, and FireAxe partitions across FPGAs; its exact mode spends tokens and latency to preserve
  every target cycle [20][21]. A bring-up profile is allowed not to preserve cycles.
- **Timing-driven, TDM-aware partitioning** research optimizes hops and TDM penalty on critical paths [16]; it works
  on fixed RTL, so it cannot move or pipeline the cut.

## 9. Risks and open questions

- **Proprietary internals.** Palladium and Strato specifics are not public; the fitted model may describe behaviour
  without explaining it. That is enough for DSE.
- **Results may not be publishable.** Emulator licences often restrict publishing benchmark results. Keep raw
  records and fitted coefficients out of public repositories until that is checked.
- **Shell effort.** Each platform needs its own transactor shell; that is the largest cost before S1.
- **Compile times** on FPGA-based platforms limit sweep size; the proxies must earn their keep in S1.
- **Savings unmeasured.** No published figures on bring-up effort are cited here; probe E1 (§6.5) must supply
  our own.
- **Generalization.** Microbenchmarks may not predict real blocks; S3 tests this directly.

## Sources

1. S2C, "FPGA prototyping that creates useful pre-silicon evidence".
   <https://www.s2cinc.com/resources/lit/en/wp/fpga-prototyping-that-creates-useful-pre-silicon-evidence.pdf>
2. Cadence, "What is ASIC prototyping?". <https://www.cadence.com/en_US/home/explore/what-is-asic-prototyping.html>
3. DVCon, "How to test the whole firmware/software when the RTL can't fit the emulator".
   <https://dvcon-proceedings.org/wp-content/uploads/how-to-test-the-whole-firmwaresoftware-when-the-rtl-cant-fit-the-emulator.pdf>
4. DeepChip, ESNUG 547 item 9. <https://deepchip.com/items/0547-09.html>
5. Quickturn, "Clustered processors in an emulation engine", US6618698. <https://patents.google.com/patent/US6618698>
6. EE Journal, "Emulate this!" (2009). <https://www.eejournal.com/article/20090310_emulation/>
7. Cadence, DVCon 2024 slides. <https://dvcon-proceedings.org/wp-content/uploads/Emulation-Moves-Into-4-State-Logic-and-Real-Number-Modeling-.pdf>
8. "Carry chain logic in processor based emulation system", US patent.
   <https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/10534625>
9. DeepChip, DAC'19 item 1b. <http://www.deepchip.com/items/dac19-01b.html>
10. eeNews Europe, "Siemens claims breakthrough with 40bn gates of emulation".
    <https://www.eenewseurope.com/en/siemens-claims-breakthrough-with-40bn-gates-of-emulation/>
11. "Reconfigurable logic fabrics …", US patent 7880499. <https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/7880499>
12. Synopsys ZeBu EP. <https://www.synopsys.com/verification/emulation-prototyping/emulation/zebu-ep.html>
13. Siemens Veloce Primo CS. <https://www.siemens.com/en-gb/products/ic/hav/veloce-cs/primo-cs>
14. Synopsys, ISPD 2026 slides. <https://ispd.cc/slides/2026/protected/slides_5_4.pdf>
15. "Method and device for data communication", US patent 7949907.
    <https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/7949907>
16. "Timing driven partition for multi-FPGA systems with TDM awareness", ISPD 2020.
    <https://ispd.cc/ispd2026/slides/2020/Timing_Driven_Partition_for_Multi_FPGA_Systems_with_TDM_Awareness.pdf>
17. "A transaction-based unified architecture for simulation and emulation" (2005).
    <https://www.cs.tufts.edu/~soha/paperArchive/2005%20A%20Transaction-Based%20Unified%20Architecture%20for%20Simulation%20and%20Emulation.pdf>
18. Latency-insensitive design: throughput and deadlock with half relay stations, DATE 2004.
    <https://iris.polito.it/retrieve/handle/11583/1410346/46196/date04.pdf>
19. Fleming et al., "Leveraging latency-insensitivity to ease multiple FPGA design", FPGA 2012.
    <https://dspace.mit.edu/handle/1721.1/121446>
20. FireAxe, Berkeley EECS-2024-220. <https://www2.eecs.berkeley.edu/Pubs/TechRpts/2024/EECS-2024-220.html>
21. Golden Gate. <https://escholarship.org/content/qt4zs731zk/qt4zs731zk.pdf?t=qmidtb>
