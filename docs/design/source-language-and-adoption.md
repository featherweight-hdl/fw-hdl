# The source language: SystemVerilog modules first, classes as they pay

Status: design note, 2026-12-20. Decision recorded; probes not started. Related:
[positioning-whitepaper.md](positioning-whitepaper.md) §12 (short form of this note),
[pitch.md](pitch.md) ("Existing tool support for class-based design"),
[wedge-assessment.md](wedge-assessment.md), [legacy-split.md](legacy-split.md),
[lean-positioning.md](lean-positioning.md) §8 (a Python spec layer above fw-hdl),
[scenario-performance-analysis.md](scenario-performance-analysis.md) (the analysis that needs a static channel
graph), [mediated-link-partitioning.md](mediated-link-partitioning.md) (placement across links), and the LRM ([00-index](../lrm/00-index.md), [07-cform](../lrm/07-cform.md)).

## User benefit

- **Design engineers** start with what they already know. A G-form block is ordinary synthesizable SystemVerilog:
  one `always_ff`, ports that are channels. More abstraction arrives one block at a time, and only where it pays.
- **DV, formal, emulation and software teams** get a logical design that every tool they already run can consume.
  It binds to UVM through ordinary interfaces, swaps with the RTL in place, and, in G-form, goes onto an emulator or
  FPGA as written.
- **LLM-driven flows** author in the HDL form LLMs are measurably best at.
- **The project** gets one answer to "why SV modules and interfaces, not SV classes, Python or C++?", backed by
  sources, a defined route for adding classes to design blocks, and a second role for classes: components
  that move between software and hardware across platforms (§5.1).

## 0. Decision

1. **The design source is SystemVerilog modules and interfaces**, in the forms the LRM defines: G-form, then
   P-form, mixed freely with RTL neighbours (N.3).
2. **Adoption follows a ladder** (§5): RTL with a lifted logical model, then G-form, then P-form, then value classes
   inside P-form, then classes that build structure statically, then C-form. Each rung is taken per block, when a
   block needs it.
3. **The commitment that matters is the IR contract** (§4), not the surface syntax. Any surface form, classes
   included, is admitted when it elaborates to the same kind of Zuspec IR.
4. **No second front end for the same job.** For design blocks, a class tier is added only when a real block shows
   that modules can't express it reasonably (probe L2, §9).
5. **Classes have a second job: components that move between platforms** (§5.1). Transactors, traffic generators,
   memory models and checkers run as software in simulation and as lowered hardware on an emulator. fw-hdl's
   existing class model already does this; it lowers to the same IR.

## 1. The question, stated precisely

The question is not "modules or classes as RTL". In both options **fw-hdl lowers the source to synthesizable
RTL**. Two assumptions frame the comparison:

- **Both are lowered.** Only G-form is synthesizable as written (G.10). P-form needs lowering (P.1), and so would any
  class-based form.
- **Elaboration is statically determined.** A class-based build, however procedural, settles to a fixed object
  graph with no aliasing. Structure never comes from running the design.

With both granted, a class-based design elaborates to the same kind of artifact as a module design: a fixed
hierarchy, fixed channels and stable names. The channel graph, the annotations file, the refinement check and the
performance analysis work on either. What remains is authoring, ownership, LLM fluency, tool reach before lowering,
and how much the lowering must cover.

## 2. Evidence

### 2.1 What supports the choice

| # | Claim | Evidence |
|---|---|---|
| E1 | **LLMs write Verilog much better than Python HDLs or Chisel**, despite seeing far more Python | PyHDL-Eval (Cornell/NVIDIA, MLCAD 2024): 168 problems; GPT-4 Turbo 72.2% on Verilog against 29.8–62.0% across PyMTL3, PyRTL, MyHDL, Migen and Amaranth [1]. ReChisel: GPT-4o 69.5% pass@1 on Verilog, 45.1% on Chisel; Chisel on GitHub is about 1/20 of Verilog [2]. In-context examples close part of the gap (Llama3-70B on PyMTL3: 0.6% to 33.0%) [1]. |
| E2 | **SV is what DV runs** | 2024 Wilson IC/ASIC report: UVM is the predominant testbench standard; SVA the predominant assertion language; plain Verilog adoption declining [3]. |
| E3 | **Only a model that compiles to hardware reaches emulation and FPGA** | Co-emulation splits the testbench: the HDL side must be synthesizable; classes (scoreboards, transactions, coverage) stay on the untimed HVL side, with no cross references and no `#` delays on the HDL side [4][5]. |
| E4 | **Separate surrogate models drift** | TLM and RTL models "are developed by hand, independently, and often by different people" [6]. Cycle-accurate models can cost up to 30% of the RTL effort; validating a TLM model takes longer than writing it [7]. No standard mechanism tests TLM and RTL against the same stimuli [8]. ESL retrospectives name "a disconnection between high-level simulation model and the synthesizable model" and stress incremental adoptability [9][10]. |
| E5 | **Developing on a higher-level model pays** | Google's codec team, about ten years of C++ HLS: test throughput 7–8 orders of magnitude above RTL; 99% of functional bugs found before any RTL simulation (presenters' own figures) [11][12]. |
| E6 | **Hidden scheduling and weak ECO support hold HLS back** | Quality of results is still "a key factor inhibiting more mainstream adoption of HLS" [13]. HLS tools "offer limited support for Engineering Change Orders" (Google XLS, 2026) [14]. Intel has discontinued its HLS Compiler [15]. |
| E7 | **The channel semantics have theory and precedent** | Latency-insensitive design: systems are latency-equivalent when "on every channel, they present the same data streams", and equivalence composes for patient processes [16] — P.9 and CH.9 in other words. NVIDIA MatchLib Connections: ready/valid ports and channels shipped with Catapult, with a sim-accurate mode for estimating performance before HLS [17][18]. |
| E8 | **Protocols order per key, not per channel** | AXI: same-ID transactions in order; different IDs unconstrained; reads and writes unordered [19][20]. Latency equivalence (E7) is one total order per channel, so per-key ordering is an fw-hdl extension, not inherited theory. |
| E9 | **Host language and readable output decide adoption** | Chisel's slow external adoption is partly attributed to learning Scala [21]; its maintainer says "the Verilog is the product" and readability "directly affects trust and adoption" [22]; Tywaves exists to restore source types in Chisel waveforms [23]. |
| E10 | **Classes are not a portable design input** | Our survey (pitch.md): Vivado synthesizes objects created at declaration, including inheritance and statically resolved virtual methods; every other synthesis tool checked supports classes only as namespaces or not at all; no formal tool is documented to accept them. |

### 2.2 Corrections and weaker points

- **Python in DV.** An earlier draft said "Python is about 27% of verification". The 2022 Wilson figure is for FPGA:
  17% of FPGA projects used Python, and 27% *of those* used cocotb [24]. A paper citing Wilson gives about 23% of
  ASIC projects using Python "for various project specific tasks", year unstated [25]. The claim that holds is
  "Python is a growing minority in DV".
- **Familiarity depends on the audience.** For ASIC and SoC teams SV is the de facto RTL language [26], though no
  clean 2025 survey of design languages was found. For FPGA teams in Europe, VHDL is about 78% of RTL [27]; a 2025
  UK FPGA survey had VHDL at 74% and SV at 42% [28]. Scope the claim to ASIC and SoC teams. A VHDL route for FPGA
  teams is an open question (§10).
- **Bluespec shows the semantics, not the cause of its niche.** `bsc` was sold for about two decades, emits
  standard Verilog, and was open-sourced in January 2020 [29]. G-form's guarded actions are Bluespec's model;
  cite it as precedent. "Unfamiliar semantics keep a language niche" is our inference, not a sourced finding.
- **The open frontend is a dependency.** slang claims to be the most compliant open SV frontend, near complete
  [30][31]; yosys-slang describes itself as incomplete [32]. Our conformance suite already builds `rv_if` designs on
  yosys 0.71 with slang, which is the evidence that counts. State slang as the reference frontend, pinned by the
  suite.
- **HLS evidence cuts both ways.** It shows a higher-level source can last, but where teams commit and a vendor
  carries the sign-off burden. fw-hdl has no vendor; its source is built as written (G-form) or lowered to readable
  RTL under a check.

## 3. Modules and classes, both lowered

| | Modules and interfaces | Classes, built statically |
|---|---|---|
| **Who elaborates** | A standard SV elaborator (slang); parameter and generate semantics defined by IEEE 1800 | fw-hdl's evaluator runs the build code; "statically determined" is our definition, needing a specification and a checker |
| **What a reviewer reads** | The source is the structure | The source is a builder; the structure is visible only in the elaborated view |
| **Generator power** | Weak: generate, `parameter type`, interface tasks | Strong: inheritance, policy objects, procedural build loops, configuration objects |
| **Fit with the RTL hierarchy** | Same ports; logical and RTL versions swap in place | Needs a generated wrapper module, unless each class component lowers to one module |
| **Lowering surface** | Smaller | Larger: build evaluation plus class semantics; default lowering (§7) arrives later |
| **Before lowering** | G-form: synthesis, BMC and emulation with stock tools; P-form: simulation (Verilator needs `--timing`) | Simulation only; class-heavy SV is slower, Verilator's class support partial |
| **LLM corpus** | RTL-like; typical mistakes are RTL habits the rule checker names | UVM-like; expected mistakes are fluent SV that can't be lowered (mailboxes, `fork`, `new` in loops). A hypothesis until probe L1 |
| **Who owns it** | Design engineers already write modules | Design engineers don't write OO SV ([wedge-assessment.md](wedge-assessment.md)) |

Classes win one row clearly: generator power and composing behaviour. It matters for parameterized families,
interconnects with N ports and pluggable policies, and configuration-driven variants. Modules win the rest, by
margins that the static-elaboration assumption narrows but does not remove.

**What the assumption removes.** Without it, classes would allow structure that exists only while code runs,
aliasing through handles, and shared state outside the channel model. That breaks the static channel graph, the
annotations' paths, and the compositional refinement argument (E7). The assumption makes these out of scope; the
checker that enforces it (§5, rung 4) is part of the cost of the class tier.

## 4. The IR contract

The anchor's properties belong to the elaborated Zuspec IR, so any surface form must produce IR that meets these:

1. **Static graph.** Elaboration yields a fixed hierarchy of components and channels; nothing is created after it.
2. **Channels only.** Components communicate only through channels (G.2.1); no shared state across a component
   boundary.
3. **Meaning per channel.** The meaning of a component is the item streams on its channels (P.9), extended by the
   per-key ordering in §8.2.
4. **Stable paths.** Every component and channel has an instance path that survives edits that don't change
   structure. The annotations file, performance analysis, waveforms and PD reports all use it.
5. **One component, one module.** Each component lowers to one RTL module, so the RTL hierarchy mirrors the source.
6. **Same ports across forms.** A component's ports are the same whichever form it is written in.

## 5. The adoption ladder

Each rung is per block, and a design mixes rungs freely (N.3).

| Rung | What the designer writes | What it adds | Gate before taking it |
|---|---|---|---|
| **0. RTL + lifted logical model** (the half step, [whitepaper §8](positioning-whitepaper.md)) | Nothing new in the design; a logical model is maintained beside the RTL | Models for SW and DV; fitted knobs | — |
| **1. G-form** | One `always_ff` of named guarded actions on channels | An anchor stock tools build, simulate and check; channel knobs; early emulation (§7) | None: the on-ramp |
| **2. P-form** | One sequential process with blocking `get`/`put` | Sequencing without hand-written FSMs; scheduling knobs | The block's control has become a tangle of G-form guards, and lowering covers what it uses |
| **3. Value classes inside P-form** | Objects created at their declaration; methods called from the process | Data types with behaviour | Lowering and checker rules for the value-class subset (§8.1) |
| **4. Classes that build structure statically** | Policy objects, families, configuration-driven builds | Generator power | Probe L2 shows modules straining on a real block; a checker for static elaboration |
| **5. C-form** | Untimed behaviour with free choice | Room to refine down from | The C-form language is not chosen ([07-cform](../lrm/07-cform.md)) |

**Why classes start inside P-form.** The LRM already decides it: "any construct that only lowering can make
synthesizable belongs in P-form, not G-form" ([00-index](../lrm/00-index.md)). G-form must be synthesizable as
written (G.10), and stock synthesis other than Vivado doesn't accept objects (E10). So rung 3 is not a preference;
it follows from G.10.

**Why this order.** The bottom rungs cost designers nothing new, and they deliver the anchor, DV on the logical
design, and early emulation. Each rung up adds tool surface that must be built, so taking rungs only when a block
needs them keeps the lowering ahead of the users.

### 5.1 A second track: movable components

Some components sit on different sides of a mediated link on different platforms: in software for simulation,
in hardware on an emulator or FPGA. Classes, lowerable to synthesizable hardware, suit them better than modules:

- **Efficient as software where they already run.** In an SV simulator a class with method-level APIs runs as
  function calls, with no per-cycle evaluation, and sits naturally in the testbench, where a factory can choose
  its placement. A module always runs as hardware in a simulator.
- **Swappable without changing callers.** Callers hold an API handle; the software implementation and the bridge
  to the lowered hardware implement the same API ([xtor-shell-plan.md](xtor-shell-plan.md): core, shell and bridge
  from one class).
- **No testbench port to acceleration.** Porting a UVM testbench to transaction-based acceleration means splitting
  it into HDL and HVL halves by hand (E3); a component that lowers to either side avoids that rewrite.

For design blocks the module route also gives placement freedom, through the software-model emitter; what classes
add is native execution in the SV simulator with no emitter and no DPI.

| Component | Hardware placement | Software placement | Form |
|---|---|---|---|
| Design blocks for silicon | ASIC, emulation | Software and performance models | Modules (the anchor); software via the emitter |
| Transactors, BFMs | Emulator side of the link | Simulation | Classes (exists today) |
| Traffic generators, impairment | Emulator or FPGA at line rate | Simulation | Classes |
| Memory, peripheral and reference models | Emulator, to avoid host round trips | Simulation or host | Classes |
| Checkers, scoreboards, coverage | Emulator (synthesized) | Host | Classes |
| Blocks in hybrid emulation | Emulator | Virtual prototype | Either |

**What makes a component movable:**

1. Its boundaries are method-level APIs or channels, so a mediated link can be inserted there.
2. Its meaning is item streams on those boundaries, not timing, so its two placements are compared by the same
   refinement check.
3. Pin-level, timing-critical behaviour stays in hardware; only the transaction-level part moves.
4. Its resources are bounded and its elaboration static, so it can be lowered.
5. Its moving parts work per method call, not per cycle, or software placement loses its speed.

These components need not be design quality; they need to work on the box
([emulation-target-profiles.md §6.2](emulation-target-profiles.md)). That makes them the best early use of classes
and of LLM authoring: lower stakes, high volume, every output checked against its other placement. Which side
each sits on is a profile setting chosen by the cut analysis
([mediated-link-partitioning.md](mediated-link-partitioning.md) §4).

## 6. Invariants every rung keeps

- **Ports and channels don't change when a block changes form.** A G-form block and its P-form rewrite swap in
  place; the bench, the neighbours and the emulation build don't notice.
- **Meaning is the item streams on each channel** (P.9, with §8.2). The refinement check therefore compares a
  block's old form with its new one, just as it compares logical with implementation. Moving up a rung is itself a
  checked refinement; it needs no separate act of trust.
- **The elaborated graph and instance paths are static** (§4), so performance analysis and annotations stay valid.
- **Annotations keyed to channels survive a change of form.** Knobs that exist only in one form, such as P-form
  scheduling, are added when a block moves up and never invalidate existing ones.

## 7. Verified RTL earlier, for emulation

The point is not producing synthesizable RTL faster; it is having **verified** synthesizable RTL earlier. DV
develops against the logical design, and lowering with default knobs gives RTL whose function matches it, by
construction and checked by refinement. So the RTL is emulation-ready as soon as the logical design passes DV, and
software and system teams get a hardware platform before anyone tunes the micro-architecture. Each refinement
after that is a knob change gated by the refinement check, so the platform improves without software teams losing
it. Lowering can also tune each build to the emulator it runs on; see
[emulation-target-profiles.md](emulation-target-profiles.md).

A G-form block reaches emulation with no lowering at all. For other rungs, how early this happens depends on how
much of the form lowering covers, which is another reason to keep the bottom rungs small and complete.

## 8. The construct set

### 8.1 Design source (owned by the design team)

| Area | Constructs | LRM |
|---|---|---|
| Communication | `rv_if #(T)` with the G API (`room`, `load`, `has`, `item`, `pop`) and the P API (`put`, `get`); `rv_vec_if` for variable-index lanes | CH.* |
| Leaf forms | G-form module, P-form module, RTL module; `fw_form` marker | G.*, P.*, R.*, S.1.3 |
| Structure | Structural modules of channel instances; generate; one producer and one consumer per channel; per-instance parameters | N.* |
| Types and data | Packages, parameters, packed structs, enums, unpacked arrays as state (SRAM vs registers is a knob) | S.3, S.4 |
| Subroutines | Functions; tasks without timing control | S.7 |
| Verification text | Immediate assertions, SVA, the channel's built-in assertions | S.8, G.11 |
| Value classes (rung 3, P-form only) | Created at declaration; non-virtual methods, or virtual ones resolved at elaboration; no handle stored in another object or passed across a module boundary | to be added under P.* |

### 8.2 Two additions the oracle needs

Both are interface parameters, attributes or library modules, not new syntax, so stock simulators still run the
source as one legal ordering.

- **Per-key ordering on a channel.** For example `rv_if #(.T(req_t), .ORDER("per_key"), .KEY("id"))`. P.9's meaning
  becomes "the order and content of items per key value". It matches AXI IDs and CHI TxnIDs (E8). Proposed rule
  prefix CH.10.
- **A free-choice merge.** A library module whose declared meaning is any fair interleaving of its inputs; in
  simulation it behaves as round-robin. Without it, a logical merge with fixed priority makes every arbiter change
  fail the refinement check.

And one obligation on lowering: **check for deadlock when buffering changes in a cycle of channels.** Half relay
stations in loops can deadlock [33]; interconnects such as chi_ic are cyclic.

### 8.3 Excluded from the design source, on purpose

- Classes outside P-form; virtual interfaces; dynamic allocation; handles crossing a module boundary.
- `#` delays and any timing outside `get`/`put`.
- Micro-architecture pragmas or hints in the source. Keeping them out keeps the anchor stable.

### 8.4 Around the source

| Artifact | Language | Owner |
|---|---|---|
| Annotations: knob settings and the knob space (domains, constraints, budget) | YAML or TOML, keyed by instance and channel path; never SV, so changing it never changes the source's hash | Design and PD |
| Scenarios | PSS | DV and architects |
| Analysis scripting, the C-form spec layer | Python / Zuspec | Architects, methodology |
| Proofs the solvers can't finish | Lean | Formal |
| Testbenches | UVM (SV classes) via `rv_if` virtual interfaces; cocotb on module ports | DV |

### 8.5 Generated, never written by hand

RTL; the C++ or Python software model; the performance model and timing annotations; refinement checkers.

## 9. Probes

| ID | Question | Method | Decides |
|---|---|---|---|
| **L1** | Do LLMs fail more safely in the module forms or in a class form? | About 10 blocks from the reference suite. Ask for a P-form module and a statically built class version of each, with and without in-context examples. Measure first-pass subset conformance, functional pass rate, and kinds of error. | Whether rung 3–4 needs heavier prompting and checking |
| **L2** | Where do modules strain? | Write two or three generator-heavy blocks both ways: a chi_ic slice with N ports and a pluggable arbitration policy; a parameterized crossbar; an axi_dma variant. Compare size, readability of the elaborated view, and how much build evaluation is needed. | Whether rung 4 is worth building now |
| **L3** | Does default lowering reach emulation early? | Lower axi_dma's logical design with default knobs; build for FPGA; record time from passing logical tests to a running board. Platform tuning is characterized separately ([emulation-target-profiles.md](emulation-target-profiles.md) §5). | The early-emulation claim (§7) |

Exit for rung 4: L2 shows a real block that modules express poorly, and L1 shows LLMs cope with the class subset
given in-context examples. Otherwise stay with modules and rung 3 only.

## 10. Risks and open questions

- **P-form's meaning is unfamiliar.** Same syntax, new meaning. Mitigation: a checker diagnostic for every rule,
  and documentation that says so plainly.
- **Known construct gaps:** one clock domain (N.8), so crossings are RTL neighbours; P-form lowering rejects
  function calls (P.7); the top emitter takes two levels of hierarchy (N.7).
- **SV is weak at generating families.** It matters less when LLMs write the code and knobs live outside the
  source; rung 4 is the escape hatch.
- **Frontend dependency.** slang is the reference frontend, pinned by the conformance suite.
- **FPGA audiences.** VHDL dominates FPGA RTL in Europe (§2.2). Open: a VHDL G-form subset, or RTL neighbours only.
- **Value classes before lowering.** Rung 3 code must still simulate unlowered; Verilator's class support needs
  checking against the subset.
- **C-form language** remains open ([07-cform](../lrm/07-cform.md)); candidates are SV classes, Python/Zuspec
  ([lean-positioning.md §8](lean-positioning.md)) and PSS-style actions. Head-room you refine down from is more
  useful than head-room built into the anchor.

## Sources

1. Batten et al., "PyHDL-Eval", MLCAD 2024. <https://www.csl.cornell.edu/~cbatten/pdfs/batten-pyhdl-eval-mlcad2024.pdf>
2. ReChisel, arXiv 2505.19734. <https://arxiv.org/html/2505.19734v1>
3. Siemens EDA / Wilson Research Group, 2024 IC/ASIC functional verification trend report.
   <https://static.sw.cdn.siemens.com/siemens-disw-assets/public/1NyfMZJ3nuPhMGQCGFDITG/en-US/ic-asic-functional-verification-trend-report-wp-86424-d3.pdf>
4. DVCon, "Off to the races with your accelerated SystemVerilog testbench".
   <https://dvcon-proceedings.org/wp-content/uploads/off-to-the-races-with-your-accelerated-systemverilog-testbench-a-methodology-for-hardware-assisted-acceleration-of-systemverilog-testbenches.pdf>
5. DVCon, "UVM and emulation: how to get your ultimate testbench acceleration speed-up".
   <https://dvcon-proceedings.org/wp-content/uploads/uvm-and-emulation-how-to-get-your-ultimate-testbench-acceleration-speed-up.pdf>
6. University of Florida, reuse of RTL assertion checkers in TLM. <https://www.cise.ufl.edu/research/cad/Publications/vlsi13assertion.pdf>
7. DVCon, "Bridging the gap between TLM-2.0 AT models and RTL".
   <https://dvcon-proceedings.org/wp-content/uploads/bridging-the-gap-between-tlm-2-0-at-models-and-rtl-experiments-and-opportunities.pdf>
8. US patent 6845341 (TLM performance analysis; prior-art discussion).
   <https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/6845341>
9. Electronic Design, "Is ESL adoption really all that difficult?". <https://www.electronicdesign.com/products/esl-adoption-really-all-difficult>
10. Cornell, ESL and HLS overview (ICSICT 2012). <https://www.csl.cornell.edu/~zhiruz/pdfs/esl-icsict2012.pdf>
11. Kuusela and Smullen, Google VCU, Hot Chips 33 (2021).
    <https://www.hc33.hotchips.org/assets/program/conference/day2/HC2021.Google.AkiKuusela.v03.pdf>
12. Cadence, "A decade of building codecs with high-level synthesis".
    <https://community.cadence.com/cadence_blogs_8/b/di/posts/a-decade-of-building-codecs-with-high-level-synthesis>
13. Harvard, "Learnings from a HLS-based high-productivity digital VLSI flow".
    <https://vlsiarch.eecs.harvard.edu/publications/learnings-hls-based-high-productivity-digital-vlsi-flow>
14. "Graph-based ECO and patch generation for high-level synthesis", arXiv 2604.14248. <https://arxiv.org/pdf/2604.14248>
15. Intel, "Discontinuation of the Intel HLS Compiler".
    <https://www.intel.com/content/www/us/en/docs/programmable/683456/24-1/discontinuation-of-the.html>
16. Carloni, McMillan, Sangiovanni-Vincentelli, "Theory of latency-insensitive design", IEEE TCAD 2001.
    <https://sld.cs.columbia.edu/pubs/carloni_tcad01_lip.pdf>
17. NVIDIA MatchLib. <https://www.github.com/NVlabs/matchlib>
18. Khailany et al., "A modular digital VLSI flow for high-productivity SoC design", DAC 2018.
    <https://research.nvidia.com/sites/default/files/pubs/2018-06_A-Modular-Digital/dac2018.submitted.pdf>
19. Arm, "Updates to AMBA AXI and CHI specifications".
    <https://developer.arm.com/community/arm-community-blogs/b/architectures-and-processors-blog/posts/updates-to-amba-axi-and-chi-specifications>
20. Intel Platform Designer, AXI ordering model.
    <https://intel.com/content/www/us/en/docs/programmable/683609/22-1/ordering-model-01924.html>
21. "Specification for the FIRRTL language". <https://aspire.eecs.berkeley.edu/publication/specification-for-the-firrtl-language>
22. CHIPS Alliance, "Inside the evolution of Chisel: Jack Koenig". <https://chipsalliance.org/news/spotlight-jack-koenig/>
23. Tywaves, arXiv 2408.10082. <https://arxiv.org/html/2408.10082v1>
24. Siemens Verification Horizons, 2022 Wilson study part 10.
    <https://blogs.sw.siemens.com/verificationhorizons/2022/12/26/part-10-the-2022-wilson-research-group-functional-verification-study/>
25. "Effective design verification", arXiv 2407.10312. <https://arxiv.org/pdf/2407.10312>
26. SemiWiki, SystemVerilog wiki. <https://semiwiki.com/wikis/industry-wikis/systemverilog-wiki>
27. Siemens Verification Horizons, FPGA RTL language adoption by region.
    <https://blogs.sw.siemens.com/verificationhorizons/wp-json/wp/v2/posts/13464>
28. Alpinum, "Inside the UK FPGA landscape: DESN industry survey 2025".
    <https://dev.to/alpinumblogs/inside-the-uk-fpga-landscape-insights-from-the-desn-industry-survey-2025-52np>
29. "Research note: an open source Bluespec compiler". <https://ar5iv.arxiv.org/html/1905.03746>
30. slang README. <https://raw.githubusercontent.com/MikePopoloski/slang/master/README.md>
31. slang releases. <https://www.github.com/MikePopoloski/slang/releases>
32. yosys-slang. <https://github.com/povik/yosys-slang>
33. Latency-insensitive design: throughput and deadlock with half relay stations, DATE 2004.
    <https://iris.polito.it/retrieve/handle/11583/1410346/46196/date04.pdf>
