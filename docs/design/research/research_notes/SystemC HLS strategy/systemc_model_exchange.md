# SystemC as a model-exchange and virtual-prototyping format (outside HLS), late 2026

Research date: 2026-11-28. Repository statistics were pulled with the GitHub API on that date. Other items carry the date of their source where one is known.

## 1. Who uses SystemC/TLM-2.0 virtual platforms today, and how big/active is it?

### Takeaway
SystemC/TLM-2.0 is the de facto (IEEE-standard) substrate for commercial virtual platforms (VPs). The big three EDA vendors, Arm and specialist vendors all ship VP products on it. Automotive SDV "shift-left" is now the main marketing driver, with RISC-V second. The market is real but small in dollars. Analyst estimates are around $0.7–1.4B and should be treated with caution. Most of it is concentrated in the tool vendors, not in model sales.

### Cited Findings
- Cadence Helium Virtual and Hybrid Studio assembles SystemC/TLM-based virtual SoC platforms, hands execution off mid-run to RTL ("Gearshift"), and gives unified HW/SW co-debug across virtual and RTL execution. It was launched in 2021 and targets mobile, automotive and hyperscale. — [Cadence press release 2021](https://www.cadence.com/en_US/home/company/newsroom/press-releases/pr/2021/cadence-accelerates-development-of-mobile--automotive-and-hypers.html); [SemiWiki](https://semiwiki.com/eda/cadence/309054-leveraging-virtual-platforms-to-shift-left-software-development-and-system-verification/)
- Arm (March 2024): virtual platforms for the new Arm automotive-enhanced (AE) IP came from Siemens EDA (PAVE360, in the cloud, Cortex-A720AE), Corellium (proprietary, on AWS Graviton), Cadence (Helium, ADAS chiplet reference design) and Arm Fast Models, which are licensed to EDA partners. Arm's stated rationale was that the IP would reach silicon only in 2025/26, so the VP "allows our automotive partners to start their virtual prototyping from day one." — [Arm Newsroom, 2024-03-13](https://newsroom.arm.com/blog/automotive-virtual-platforms)
- Synopsys Virtualizer supports Arm, ARC, Renesas, Infineon, SiFive, Andes, Tensilica and others, plus DesignWare TLM peripherals. — [Synopsys Virtualizer](https://www.synopsys.com/verification/virtual-prototyping/virtualizer.html)
- Synopsys says it is the only company covering virtual ECUs (vECUs) from Level 1 to Level 4. Silver covers L1–L3. L4 (running target-compiled binaries) uses Virtualizer Development Kits (VDKs), which are SystemC-based. — [Synopsys Silver](https://www.synopsys.com/verification/virtual-prototyping/silver.html); [Synopsys Automotive VDK fact sheet](https://www.synopsys.com/content/dam/synopsys/verification/datasheets/automotive-fact-sheet.pdf)
- At CES 2026, Synopsys presented AI-driven, software-defined automotive engineering, with shift-left and virtualization as the headline theme. — [semiiphub, CES 2026](https://semiiphub.com/pulse/news/synopsys-ces-2026); [TechArena](https://techarena.ai/content/synopsys-aims-to-make-sdv-journey-cheaper-faster-less-risky)
- MachineWare SIM-V is a fast RISC-V ISS and VP product built on its open-source SystemC library VCML and its ISS framework FTL. It is offered on AWS. A 2026 S2C/MachineWare/Andes "co-emulation" offering joins SIM-V with S2C FPGA prototypes and the Andes AX46MPV core. MachineWare also partners with TASKING on automotive work. — [AWS blog](https://aws.amazon.com/blogs/industries/accelerate-risc-v-software-development-before-silicon-virtual-prototyping-with-machinewares-sim-v-on-aws/); [SemiWiki S2C/MachineWare/Andes](https://semiwiki.com/prototyping/s2c-eda/364718-s2c-machineware-and-andes-introduce-risc-v-co-emulation-solution-to-accelerate-chip-development/); [TASKING partner page](https://www.tasking.com/content/partner/machineware/); [MachineWare automotive blog](https://www.machineware.de/media/press-blog/virtualized-automotive-software-development-introduction-1-3)
- QBox (GreenSocs + Qualcomm Innovation Center) embeds QEMU as a SystemC TLM-2.0 component through libqemu → libqemu-cxx → libqbox. It requires C++17. — [qualcomm/qbox](https://github.com/qualcomm/qbox)
- AMD/Xilinx libsystemctlm-soc provides SystemC/TLM-2.0 modules for co-simulating Xilinx QEMU (via libremote-port), SystemC models and RTL (TLM↔RTL bridges, Verilator). — [Xilinx/libsystemctlm-soc](https://github.com/xilinx/libsystemctlm-soc)
- Analyst market sizing (low-quality sources, given only for order of magnitude): the virtual prototype market is about $0.73B in 2025, rising to $2.55B by 2035 at 13.3% CAGR. Automotive SoC virtual prototyping is about $1.38B in 2025, rising to $4.6B by 2034. The two figures are mutually inconsistent in scope. — [MRFR](https://www.marketresearchfuture.com/reports/virtual-prototype-market-33154); [Dataintelo](https://dataintelo.com/report/automotive-virtual-prototyping-for-soc-market)
- Academic activity continues on SystemC/TLM-2.0 VPs for automotive vECU twins with fault injection aligned to safety standards (Feb 2026), fuzzing, and ARM-on-ARM virtualization. — [arXiv 2602.18142](https://arxiv.org/html/2602.18142v2); [arXiv 2509.01318](https://arxiv.org/pdf/2509.01318); [arXiv 2505.12987](https://arxiv.org/pdf/2505.12987)

### Inferences
- The consumers are SoC/OEM/Tier-1 software teams running pre-silicon software, usually inside a commercial VP tool (Virtualizer, Helium, PAVE360) or a QEMU+SystemC stack. The model's job is to run firmware and drivers fast. Cycle accuracy is secondary.
- Automotive (L4 vECU, ISO 26262 fault injection) and RISC-V (custom cores need a VP day one) are the two growth vectors that actually create demand for *new* peripheral and accelerator models.

### Gaps
- No reliable independent market sizing. The analyst numbers above come from paywalled aggregators.
- I could not confirm the current status of Siemens Vista (still sold? folded into PAVE360/Veloce hybrid?) from a primary source.
- I searched for a Synopsys acquisition of MachineWare and found no evidence of one. Treat any such claim as unverified.

## 2. Do IP vendors ship SystemC models with their IP? At what abstraction, and to what standards?

### Takeaway
Yes. For processor IP it is effectively mandatory: Arm, SiFive, Andes and Codasip (via MachineWare) all ship SystemC/TLM-2.0 models. Interface IP vendors such as Synopsys DesignWare ship loosely-timed (LT) TLM-2.0 models as well. The dominant abstraction is LT TLM-2.0 (instruction-accurate or functional, register-accurate). Cycle models are a second, smaller product tier. The mandatory standard is TLM-2.0 (IEEE 1666). CCI is the emerging configuration standard. Tool-specific layers (Synopsys SCML, Arm SCX/EVS) matter for plugging into specific tools.

### Cited Findings
- Synopsys "SystemC TLM Library": built with ARM, MIPS, Tensilica, CEVA and Synopsys. It includes functionally accurate SystemC models of Arm PrimeCell peripherals and DesignWare Interface IP. All are TLM-2.0 based "for tool-independence and model interoperability". The LT models gain extra debug/analysis inside Virtualizer and Platform Architect. — [Synopsys SystemC TLM Models](https://www.synopsys.com/verification/virtual-prototyping/virtual-prototyping-models/systemc-tlm-models.html); [Virtualizer Models](https://www.synopsys.com/verification/virtual-prototyping/virtualizer-models.html)
- The DesignWare System-Level Library has more than 100 TLM models (USB, Ethernet, PCI, SATA, AMBA). This is an older press release, about 2009–2011. — [Synopsys news](https://news.synopsys.com/index.php?item=122928); [Synopsys article: VPs of interface IP with TLMs](https://www.synopsys.com/articles/virtual-prototyping-interface-ip.html)
- Arm Fast Models: components/subsystems export to SystemC as "Exported Virtual Subsystems" (EVS) through the SystemC Export (SCX) API. Arm SystemC Cycle Models implement the same SCX API. Fast Models release notes say 11.32 supports SystemC 3.0 while staying back-compatible with 2.3.4, and 11.33 onwards supports SystemC 3.0 only. — [Fast Models User Guide](https://support.arm.com/documentation/100965/1132/Introduction-to-Fast-Models/What-is-Fast-Models-); [SystemC Cycle Models User Guide 11.2](https://documentation-service.arm.com/static/60b8d7a615ea424a9cf0581b?token=); [Fast Models 11.31 Release Notes](https://support.arm.com/documentation/108086/1131/)
- SiFive Models come in two tiers. The **Cycle Model** is "high-accuracy, transaction-based, up to 10x faster than RTL". The **Functional Model** is instruction-accurate programmer's view. Both have "SystemC and TLM 2.0 interfaces" and ship with a top-level standalone VP. Access is through SiFive Cloud login. — [SiFive Models](https://www.sifive.com/software/sifive-models)
- Andes AndeSysC is a SystemC VP and model library for AndesCore V5 RISC-V cores, with third-party IP integration over TLM-2.0. — [AndeSysC](https://www.andestech.com/en/products-solutions/andesight-ide-tools/andesysc/)
- MachineWare sells "SIM-V TLM Models", including a Codasip RISC-V TLM Suite, for integration into third-party VPs. It also offers fast simulation models for Arm and RISC-V targets. — [MachineWare fast simulation models](https://www.machineware.de/products/fast-simulation-models)
- Automotive co-simulation: SystemC lacks native FMI support. A 2025 Modelica/FMI conference paper (Bosbach et al., RWTH/MachineWare circle) wraps a SystemC VP as an adapter FMU over TCP/IP. Synopsys Silver supports ASAM, FMI, CAN and Ethernet. — [arXiv 2507.18339 "FMI Meets SystemC"](https://arxiv.org/pdf/2507.18339); [Synopsys Silver](https://www.synopsys.com/verification/virtual-prototyping/silver.html)

### Inferences
- For a peripheral, accelerator or interconnect IP vendor, the expected deliverable is an **LT TLM-2.0 model**: a register-accurate target socket, interrupt/reset signals, functionally correct side effects, and optional approximately-timed (AT) annotations. Cycle-accurate SystemC is not what VP users ask for. When they need cycle accuracy they hand off to RTL through hybrid emulation (Helium Gearshift, PAVE360) or use Verilator.
- FMI/SSP is a *platform-level* concern for automotive (the whole VP becomes an FMU). It is not something individual IP models need to implement.
- A fw-hdl model that is cycle-accurate and has method-level APIs maps naturally to two tiers: a fast functional/LT tier (the method API) and a cycle tier (generated from IR). This mirrors the SiFive "functional + cycle" product structure.

### Gaps
- I could not find primary sources on whether Cadence (Tensilica/Xtensa SystemC "XTSC" is known from prior knowledge but was not verified here), Imagination or CAST currently ship SystemC models with their IP. This is worth checking separately.
- I found no public evidence that SCML is required of third-party models. My understanding is that it eases Virtualizer integration but plain TLM-2.0 is accepted. This is not verified.

## 3. Generating SystemC from RTL (Verilator --sc, commercial cycle models)

### Takeaway
Verilator `--sc` is the standard open route. It produces a pin-level `sc_module` that has to be wrapped with TLM↔pin adapters (SCC, libsystemctlm-soc) to sit in an LT platform. The commercial "compiled RTL cycle model" tier (Arm Cycle Models, formerly Carbon) exists but serves a niche; I found no recent activity for it. Verilated RTL in a VP is used mainly as a reference or golden model and for cycle-level benchmarking. It is not used for software-speed platforms.

### Cited Findings
- MINRES (2026-04-22): verilated RTL lives at the `sc_signal` level while VPs live at TLM, so adapters are required. SCC provides "pin-level adapters and infrastructure to help bridge this gap". MINRES uses this to verify modeled IP against verilated RTL as the reference, and for cross-level RISC-V core verification. The post gives no performance numbers. — [MINRES: SystemC TLM meets Verilated RTL](https://www.minres.com/systemc-tlm-meets-verilatedrtl/)
- libsystemctlm-soc ships TLM-to-RTL bridges (AXI and others) and Verilator integration for co-simulating RTL with QEMU and TLM models. — [Xilinx/libsystemctlm-soc](https://github.com/xilinx/libsystemctlm-soc)
- A DVCon paper describes a Verilator workflow for processor benchmarking inside SystemC-based automotive SoC platforms. — [DVCon proceedings](https://dvcon-proceedings.org/wp-content/uploads/143-Efficient-Workflow-using-Verilator-for-Processor-Benchmarking-in-SystemC-based-Automotive-SoC-Platforms.pdf)
- Arm SystemC Cycle Models (user guides v11.2–11.4 for Cortex-R5, A53, M7) expose the Fast Models SCX API. The latest guides I found date from about 2021. — [Cortex-A53 SystemC Cycle Model UG](https://documentation-service.arm.com/static/60b8ded515ea424a9cf058fd); [Cortex-M7 SystemC Cycle Model UG](https://documentation-service.arm.com/static/60b8d270e022752339b44d8b)
- Other academic uses: integrating GPU RTL IP into system-level SystemC simulation, and RTL peripherals verilated and connected via an RTL-TLM transactor plus a separate clock thread. — [GI paper](https://dl.gi.de/server/api/core/bitstreams/c54a18be-1546-4936-a2b4-8d53b946b884/content); [MDPI Chips 2023](https://doi.org/10.3390/chips2030012)

### Inferences
- "SystemC cycle model generated from IR" adds little over Verilator `--sc` unless it is faster, or is born with TLM sockets and CCI parameters instead of pins. The differentiator for fw-hdl would be emitting the **TLM-facing wrapper** (register map → target socket, interrupts as signal sockets) from the same IR that produces the RTL. Emitting `sc_signal`-level code alone would not be enough.
- My reading of the Arm documentation dates (about 2021, versus Fast Models at 11.31–11.33) is that the cycle-model tier is in maintenance mode. This is not confirmed.

### Gaps
- I found no confirmed source on whether Arm Cycle Models / Carbon is discontinued, or on Synopsys' current RTL-to-C cycle-model offering.
- I found no Verilator `--sc` performance data in TLM-wrapped VPs.

## 4. Accellera / IEEE activity (SystemC 3.0, CCI, SCP, FSS, AMS)

### Takeaway
The standards side is active, and its center of gravity is the European VP community: MachineWare, MINRES, GreenSocs/Qualcomm, NXP and RWTH. IEEE 1666-2023 and the SystemC 3.0.x reference implementation (C++17) are current. CCI 1.0 (2018) covers only configuration; inspection (registers/memory) and checkpointing are roadmap items. The SystemC Common Practices (SCP) group is standardizing common TLM extensions and signal sockets. The Federated Simulation Standard (FSS) is a 2024 working group that had produced a whitepaper by Feb 2025 but has no spec yet.

### Cited Findings
- IEEE 1666-2023 mandates C++17. SystemC 3.0.0 is fully compatible with it. New features include simulation-stage callbacks, suspend/unsuspend of the kernel for interaction with external threads, faster big-integer types, and yoctosecond resolution. 3.0.1 is the latest release. — [Accellera SystemC download](https://www.accellera.org/downloads/standards/systemc); [accellera-official/systemc RELEASENOTES](https://github.com/accellera-official/systemc/blob/main/RELEASENOTES.md); [Accellera Dec 2023 newsletter](https://www.accellera.org/news/newsletters/2023-december)
- CCI 1.0 was approved on 2018-06-13. It provides parameters (`cci_param`), a broker that overrides defaults, name-clash avoidance, lookup, access restriction, preload, callbacks, value-update traceability and user types. It is designed so that existing configuration schemes can comply through a bridge. — [Accellera CCI 1.0 PR](https://www.accellera.org/news/press-releases/263-systemc-ecosystem-gets-boost-with-accellera-s-new-systemc-cci-1-0-standard)
- In the CCI WG "What's new / What's next" slides (chair from MachineWare since 2022), the motivation is that "VPs are combination of models (black boxes)" from multiple vendors that users must configure, control and inspect. CCI 1.0 addresses only configuration. Control and inspection are "not addressed so far", and an NXP memory-inspection proposal is under review. Release 1.0.1 added CMake and CI. The roadmap lists registers, probes, save/restore (checkpointing/reverse simulation), commands and built-in debug. — [Accellera CCI WG slides](https://workspace.accellera.org/document/dl/12203)
- SCC (MINRES) and VCML (Weinstock, Jünger) were contributed as community input to the CCI/standards effort. GS libs, SCC and VCML exist as proof-of-concept CCI users. — [Accellera SystemC standards update Oct 2021](https://workspace.accellera.org/document/dl/10750); [Where are we on CCI?](https://workspace.accellera.org/document/dl/10946)
- SystemC Common Practices (SCP) provides "peer-reviewed, standards compliant, basic infrastructure" and a growing list of TLM extensions for bus features and debug/tracing. Planned work covers more bus types (cache coherency, self-discovery) and RPC transport for TLM and signal interfaces to connect multi-process simulations. — [systemc.org SCP](https://systemc.org/overview/systemc-scp/); [accellera-official/systemc-common-practices](https://github.com/accellera-official/systemc-common-practices); [Methodology for bus-specific TLM-2.0 extensions](https://workspace.accellera.org/document/dl/10955)
- FSS WG was formed in June 2024 to build open infrastructure for interoperability between established simulation standards in a distributed, orchestrated simulation. The whitepaper came out on 2025-02-24. A Federated Simulation User Group (FSUG) runs in parallel. — [Accellera FSS WG PR](https://www.accellera.org/news/press-releases/398-accellera-announces-formation-of-the-federated-simulation-standard-working-group); [FSS whitepaper](https://www.accellera.org/images/downloads/standards/FSS-Whitepaper-2025-02-24.pdf); [FSS WG page](https://accellera.org/activities/working-groups/federated-simulation)
- GitHub activity as of 2026-11-28 (GitHub API):
  - accellera-official/systemc: 696 stars, 210 forks, last push 2026-11-17
  - cci: 23 stars, last push 2026-07-07
  - systemc-common-practices: 41 stars, last push 2026-02-27
  - fss: 0 stars, 2 forks, BSD-3, last push 2026-10-28

  — [GitHub API, accellera-official repos](https://github.com/accellera-official)
- The MINRES blog (2026-02-10) argues that the main obstacle to QEMU-in-SystemC is organizational: libqemu is not in upstream QEMU, so QBox-style integrations must maintain forks. — [MINRES: Integrating QEMU in SystemC VPs](https://www.minres.com/integrating-qemu-in-systemc-virtual-platforms/)

### Inferences
- Inspection (register introspection) is not standardized yet. The established vendors fill the gap with proprietary layers (SCML, SCX). VCML and SCC have their own. A newcomer that emits register metadata in a neutral form (IP-XACT/SystemRDL plus CCI parameters) is aligned with where the standard is heading.
- FSS is early. Watch it, but there is nothing to implement against yet.

### Gaps
- I found no primary source on SystemC Evolution Day 2025/2026 agendas, or on SystemC AMS (IEEE 1666.1) activity in 2025–26.
- I found no confirmed dates for a CCI 1.1/2.0 release with inspection.
- I found no evidence of PSS–SystemC ties beyond general Accellera co-location.

## 5. Open-source SystemC model libraries: activity and adoption

### Takeaway
There are three healthy, company-backed Apache/BSD-style libraries, each with 100–300 GitHub stars and commits within the last week: VCML (MachineWare), SCC (MINRES) and QBox/GreenSocs (Qualcomm). AMD's libsystemctlm-soc is a fourth, slightly less active. Their commercial owners use them as the foundation for products such as SIM-V, so they are actively maintained. The community is small, expert-heavy and European-centred.

### Cited Findings
- GitHub API, 2026-11-28:

  | Repo | Stars | Forks | License | Last push |
  |---|---|---|---|---|
  | machineware-gmbh/vcml | 208 | 50 | Apache-2.0 | 2026-11-28 |
  | Minres/SystemC-Components (SCC) | 140 | 40 | Apache-2.0 | 2026-11-25 |
  | qualcomm/qbox | 114 | 52 | license not machine-detected | 2026-11-27 |
  | Xilinx/libsystemctlm-soc | 313 | 92 | license not machine-detected | 2026-06-26 |

  — [vcml](https://github.com/machineware-gmbh/vcml); [SCC](https://github.com/Minres/SystemC-Components); [qbox](https://github.com/qualcomm/qbox); [libsystemctlm-soc](https://github.com/xilinx/libsystemctlm-soc)
- VCML is an Apache-2.0 SystemC TLM-2.0 modeling library for quickly assembling full VPs, with tracing, analysis and scripting. SIM-V is built on VCML and FTL. — [HiPEAC on MachineWare](https://www.hipeac.net/news/6996/new-startup-machineware-enables-ultra-fast-risc-v-simulation/); [Electronics-Lab](https://www.electronics-lab.com/sim-v-is-a-high-performance-risc-v-simulator/)
- QBox includes a GreenSocs "base components" library and a synchronization library with several policies for syncing an external simulator such as QEMU with SystemC. It is compatible with SystemC 2.3.1a and later. — [qualcomm/qbox](https://github.com/qualcomm/qbox); [GreenSocs GitHub](https://github.com/GreenSocs)
- SCC supplies the pin-level adapters for verilated RTL (see §3) and serves as the base for MINRES's DBT-RISE ISS. — [MINRES blog](https://www.minres.com/systemc-tlm-meets-verilatedrtl/)
- NVDLA's open VP was an earlier example of an IP shipping with an open SystemC/QEMU VP (GreenSocs-based). — [NVDLA VP docs](https://nvdla.org/vp.html)

### Inferences
- An open project would integrate *into* one of these libraries rather than compete with them. VCML and SCC are the natural host libraries, and both are Apache-2.0. Targeting plain TLM-2.0 + CCI keeps a model portable across VCML, SCC, QBox and the commercial tools.

### Gaps
- I found no download or usage metrics beyond GitHub stars. I could not quantify industrial adoption of the open libraries outside their sponsors.

## 6. What would a small open project need to be credible here?

### Takeaway
At minimum, a model must be a standards-clean, simulator-independent IEEE 1666-2023 / C++17 `sc_module`. The table below lists the requirements in order of priority. Determinism and speed matter more than cycle accuracy. This list is derived from the findings above, not from a published checklist.

### Cited Findings (requirements, each with its supporting source)
| # | Requirement | Why it is needed | Source |
|---|---|---|---|
| 1 | TLM-2.0 target/initiator sockets (base protocol, generic payload), LT blocking transport with time annotation, optional AT | Universal interoperability currency. Vendor models are "TLM-2.0 standard-based for tool-independence and model interoperability" | [Synopsys TLM models](https://www.synopsys.com/verification/virtual-prototyping/virtual-prototyping-models/systemc-tlm-models.html) |
| 2 | Builds against SystemC 3.0.x / C++17 | Arm Fast Models moves to SystemC-3.0-only at 11.33 | [Fast Models 11.31 RN](https://support.arm.com/documentation/108086/1131/); [IEEE 1666-2023 / SystemC 3.0](https://www.accellera.org/downloads/standards/systemc) |
| 3 | CCI parameters for all configuration (base address, sizes, feature options) | VPs are black-box models from many vendors that users must configure | [CCI WG slides](https://workspace.accellera.org/document/dl/12203); [CCI 1.0](https://www.accellera.org/news/press-releases/263-systemc-ecosystem-gets-boost-with-accellera-s-new-systemc-cci-1-0-standard) |
| 4 | Interrupts, resets and side-band signals through SCP-style signal sockets, plus common TLM extensions | SCP is the converging common practice | [SCP](https://systemc.org/overview/systemc-scp/) |
| 5 | Register introspection (register map metadata, debug transport `transport_dbg`) | On the CCI roadmap ("Registers", memory inspection), and an expected VP debug feature | [CCI WG slides](https://workspace.accellera.org/document/dl/12203) |
| 6 | Checkpoint/save-restore readiness | On the CCI roadmap | [CCI WG slides](https://workspace.accellera.org/document/dl/12203) |
| 7 | Pin-level variant plus TLM↔pin adapter (or verilated RTL alongside the TLM model) for cross-level checking | This is how practitioners validate TLM models against RTL | [MINRES](https://www.minres.com/systemc-tlm-meets-verilatedrtl/); [libsystemctlm-soc](https://github.com/xilinx/libsystemctlm-soc) |
| 8 | Runs in QEMU-hosted platforms (QBox, libsystemctlm-soc), not only in SystemC-centric ones | A large share of open and cloud VPs are QEMU+SystemC | [QBox](https://github.com/qualcomm/qbox); [MINRES QEMU blog](https://www.minres.com/integrating-qemu-in-systemc-virtual-platforms/) |
| 9 | Deterministic, reproducible behavior | Needed for automotive fault-injection and ISO 26262 test campaigns | [arXiv 2602.18142](https://arxiv.org/html/2602.18142v2); [Synopsys Silver "deterministic"](https://www.synopsys.com/verification/virtual-prototyping/silver.html) |

### Inferences
- **DMI (direct memory interface).** DMI is the TLM-2.0 fast path that lets a CPU model read and write a model's memory directly. Memory-like IP (SRAM, DDR controllers, scratchpads) should grant it, or VP software speed suffers. This is standard TLM-2.0 practice, but no source above states it for this context.
- **Mapping onto fw-hdl.** The cycle-accurate class model maps onto the requirement list as follows:
  - The **method-level transaction API** becomes the LT TLM-2.0 `b_transport` body.
  - **Class parameters** become `cci_param`s.
  - The **register map in Zuspec IR** drives `transport_dbg` and introspection metadata.
  - The **cycle model** is a second, optional tier.

  Cycle-accurate SystemC by itself is not the product VP users ask for. The emitter should sit behind the Zuspec IR, as one backend among peers, consistent with not coupling the front end to any single target.
- **Market value.** For processor IP, SystemC models are a must-have. For peripheral and accelerator IP from smaller vendors, an LT TLM-2.0 model that drops into VCML, SCC, QBox and Virtualizer is a real differentiator: buyers' software teams ask for one, and small vendors often lack it. No source quantifies the willingness to pay.
- **Likely buyers.** The likely buyers of SystemC models from a small open project are RISC-V SoC teams and automotive Tier-1s/OEMs building L4 vECUs. Arm-based mobile teams are less likely, since Arm, Synopsys and Cadence already serve them.

### Gaps
- I found no published "model acceptance checklist" from Synopsys, Cadence, Siemens or any OEM. The requirement list above is synthesized.
- I found no data on how VP integrators judge third-party model quality (speed targets in MIPS, accuracy tolerances).
- I found no information on licensing expectations for delivered models (source versus binary). The commercial norm appears to be binary or encrypted, while the open libraries are Apache-2.0. This is unverified.
