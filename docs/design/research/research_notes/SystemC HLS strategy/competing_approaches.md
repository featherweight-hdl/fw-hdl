# Competing and adjacent HDL/HLS approaches vs SystemC HLS (as of Nov 2026)

Scope note: research done 2026-11-28 with a limited tool budget (~20 calls). Where a claim
below lacks a URL it is in Gaps, not Findings. Figure-level percentages from the Wilson
Research Group study are images in the PDF and could not be extracted.

## Q1. Adoption signals for open HDLs/HLS (2024-2026), and which interoperate with SystemC

### Takeaway
Among open frameworks, only Chisel (via SiFive) has a sustained industrial tapeout record; the
rest (Bluespec bsc, Spade, Amaranth, SpinalHDL, PyMTL3, Clash) live mostly in research, hobby
(Tiny Tapeout) and niche use. None of them treats SystemC as a primary interop target: they
all emit Verilog, and the only SystemC touchpoints are CIRCT's ExportSystemC (simulation
emission) and Verilator's `--sc` wrapping of the generated Verilog. I found no evidence that
users of these frameworks ask for SystemC.

### Cited Findings
- Chisel: SiFive has taped out chips from Chisel since 2016; "except for SiFive, the professional use of Chisel is rare" (book by Schoeberl, DTU) — [Digital Design with Chisel](https://www.imm.dtu.dk/~masca/chisel-book.pdf)
- Chisel moved its backend to CIRCT `firtool` from Chisel 5; Chisel 6 bundles firtool binaries; Chisel 7.0.0 released 8 Sept 2025 with Scala 3 support — [Wikipedia: Chisel](https://en.wikipedia.org/wiki/Chisel_(programming_language)); [chisel-book](https://www.imm.dtu.dk/~masca/chisel-book.pdf)
- Large open cores (BOOM, XiangShan) are in Chisel but HN commentary notes limited support beyond them (opinion, forum) — [Hacker News](https://news.ycombinator.com/item?id=44292917)
- 2025-era commentary: Chisel "remains niche compared to established HDLs", industry uptake concentrated in RISC-V/accelerator startups (secondary aggregator, low weight) — [Grokipedia: Chisel](https://grokipedia.com/page/Chisel_(programming_language))
- CIRCT has an open RFC (issue #11623) to "infer higher-level hardware from plain RTL, and hand it to generators" — i.e. the CIRCT community is investing in lifting Verilog, not in SystemC — [llvm/circt #11623](https://github.com/llvm/circt/issues/11623)
- Bluespec: Bluespec Inc. open-sourced BSV tools on 31 Jan 2020 (BSD-3); toolchain ~20 years in development, used in Flute, Piccolo, Shakti; release 2025.07 is the latest stable — [Design & Reuse](https://design-reuse.com/news/47348/bluespec-open-source-bsv-high-level-hdl-tools.html); [B-Lang-org/bsc](https://github.com/B-Lang-org/bsc); [WOSET 2021 paper](https://woset-workshop.github.io/PDFs/2021/a02.pdf)
- Spade (Linköping Univ., Rust-inspired type system) has "a small but healthy community with around 300 users in the official chat group"; journal paper in ACM (2026) — [Spade, ACM](https://dl.acm.org/doi/10.1145/3793550); [spade-lang.org](https://spade-lang.org/spade.typ.pdf)
- Tiny Tapeout accepts Verilog, Amaranth, Chisel, SpinalHDL; one submission combined Amaranth, MyHDL, PyCDE, PyRTL and PyMTL3 — hobby/education silicon is where these HDLs get "tapeouts" — [Tiny Tapeout chip page](https://www.tinytapeout.com/chips/ttihp25a/tt_um_htfab_checkers); [MDPI 2026 survey](https://www.mdpi.com/2079-9292/15/5/1048)
- PyMTL3, SpinalHDL and Amaranth are listed in a 2026 survey of open EDA tools — [MDPI Electronics 15(5):1048](https://www.mdpi.com/2079-9292/15/5/1048)
- MLIR HLS: ScaleHLS is MLIR-based, statically scheduled, outputs C++ or LLVM IR for downstream HLS tools; Dynamatic 2.0 (EPFL) is MLIR-based, Apache-2.0, produces dynamically scheduled circuits from C/C++ — [ScaleHLS arXiv](https://arxiv.org/pdf/2107.11673); [Dynamatic](https://dynamatic.epfl.ch/)
- Calyx is being used as a target for PyTorch-to-accelerator flows (Dec 2025 paper) — [arXiv 2512.06177](https://arxiv.org/pdf/2512.06177)
- Julia HLS toolchain (Dec 2025) shows "new language HLS" research continues — [arXiv 2512.15679](https://arxiv.org/html/2512.15679v1)
- SystemC touchpoints in open frameworks: CIRCT has a SystemC dialect and ExportSystemC, "analogous to ExportVerilog", lowering HW+Comb to SystemC-C++ "to interface with the outside world" and "another way to simulate systems compiled with CIRCT"; design principle "as much as necessary, as little as possible" of C++ — [CIRCT SystemC rationale](https://circt.llvm.org/docs/Dialects/SystemC/RationaleSystemC/)
- Verilator `--sc` emits an SC_MODULE that "will attach directly into a SystemC netlist as an instantiation"; with `--sc` the SystemC kernel is not thread-safe so eval and main thread must coincide — [Verilator docs: Connecting](https://verilator.org/guide/latest/connecting.html); [Verilator args](https://veripool.org/guide/latest/exe_verilator.html)

### Inferences
- Every open HDL that gained any traction emits Verilog and leans on Verilator/commercial
  simulators; SystemC exposure comes "for free" through Verilator `--sc`, so no framework has
  needed a bespoke SystemC backend. fw-hdl gets the same thing already by emitting Verilog.
- CIRCT's ExportSystemC is the closest analog to "an open IR emits SystemC models". Its stated
  rationale is interop/simulation, not HLS; I found no evidence of significant downstream use.
- Since none of the frameworks in scope reads SystemC, a SystemC *front end* would make fw-hdl
  unusual. It would not be catching up with peers.

### Gaps
- No reliable 2024-2026 GitHub star/commit counts were gathered for Amaranth, SpinalHDL, Clash,
  PyMTL3, Calyx, Filament, Allo (budget). Allo is only referenced, not characterized.
- No sourced industrial-user lists for SpinalHDL or Clash (QBayLogic) were retrieved.
- No evidence found either way on whether users of these frameworks request SystemC output;
  absence of feature requests was not systematically checked in issue trackers.
- CIRCT ExportSystemC maintenance status / usage in 2026 not verified.

## Q2. Riding on standards; SystemC front-end/back-end attempts

### Takeaway
The pattern that worked was "consume or emit the standard everyone already has": Chisel emits
Verilog, CIRCT took FIRRTL in-house and became Chisel's backend, Verilator rides
Verilog/SystemVerilog and offers C++/SystemC wrappers, and cocotb rides Python and existing
simulators (now tracked by Wilson). The SystemC *front-end* efforts (ICSC, systemc-clang/SCCL)
exist and are technically credible, but their community footprint is small.

### Cited Findings
- CIRCT/firtool became Chisel's compiler backend from Chisel 5, replacing the Scala FIRRTL
  compiler — [Wikipedia: Chisel](https://en.wikipedia.org/wiki/Chisel_(programming_language))
- CIRCT positioned itself as "lifting hardware development out of the 20th century" under LLVM — [LLVM DevMtg 2021 slides](https://llvm.org/devmtg/2021-11/slides/2021-CIRCT-LiftingHardwareDevOutOfThe20thCentury.pdf)
- Wilson 2024 study has "recently started tracking the adoption of Python for testbench development" and "Python-based methodologies, such as cocotb" alongside UVM, so cocotb, which rides on Python and existing simulators, now counts as a methodology in the industry survey — [2024 WRG IC/ASIC report (PDF)](https://static.sw.cdn.siemens.com/siemens-disw-assets/public/1NyfMZJ3nuPhMGQCGFDITG/en-US/ic-asic-functional-verification-trend-report-wp-86424-d3.pdf)
- Verilator is under CHIPS Alliance/Linux Foundation, LGPL-3.0/Artistic-2.0, generates C++ or SystemC models and libraries for linking into other simulators — [Verilator Wikipedia](https://en.wikipedia.org/wiki/Verilator); [pyshine summary](https://pyshine.com/Verilator-Fastest-Open-Source-Verilog-Simulator/)
- Claim: "Verilator on a single thread is over 10x faster than standalone SystemC" (secondary blog; treat as indicative only) — [pyshine](https://pyshine.com/Verilator-Fastest-Open-Source-Verilog-Simulator/)
- ICSC (Intel Compiler for SystemC): translates synthesizable SystemC (method and thread processes; arbitrary C++ in constructors) to human-readable SystemVerilog, translates SystemC assertions to SVA, based on Clang/LLVM 18.1.8 with SystemC 3.0.0, Apache-2.0 w/ LLVM exception — [intel/systemc-compiler](https://github.com/intel/systemc-compiler)
- ICSC's CHIPS Alliance repo: 31 stars, 7 forks, 71 commits on main (as fetched Nov 2026; the
  primary development history may live in the intel/ repo) — [chipsalliance/systemc-compiler](https://github.com/chipsalliance/systemc-compiler)
- ICSC presented at DVCon 2019/2020 and SystemC Evolution Fika (Mar 2021) — [Accellera slides](https://workspace.accellera.org/document/dl/10967); [SCEF 2021](https://systemc.org/events/scef202103/)
- systemc-clang: clang tool parsing SystemC 2.3.3 (RTL and some TLM 2.0); HDL plugin lowers a synthesizable subset to "Hcode", a language-neutral IR transcribed to Verilog — [systemc-clang docs](https://systemc-clang.readthedocs.io/en/latest/plugins/hdl.html)
- SCCL (FCCM 2023, Waterloo/LLNL): "supports a subset of Accellera's SystemC synthesis standard"; "is not an HLS tool and it does not perform optimizations"; supports "complex C++ templated class descriptions, facilitating concise, highly parameterized hardware specifications"; adds `sc_stream` channel mapped to AXI-Stream; case studies incl. ZFP compressor, systolic array, divider; notes that when compared, ICSC's "language support was not complete" at its early release — [SCCL FCCM'23 paper](https://caesr.uwaterloo.ca/assets/pdfs/wu_23_sccl_fccm.pdf); [OSTI LLNL-CONF-843557](https://www.osti.gov/servlets/purl/1974669)
- SCCL's motivation: open tools "that synthesize complex SystemC designs [are] limited"; it frames rewriting in an HDL as lengthening design time — [SCCL paper](https://caesr.uwaterloo.ca/assets/pdfs/wu_23_sccl_fccm.pdf)
- Accellera lists SystemC ecosystem projects (incl. translators) — [systemc.org projects](https://systemc.org/resources/projects/)

### Inferences
- Both open SystemC-to-RTL translators are *translators* (structural, no scheduling), and both
  are backed by a single institution (Intel; Waterloo/LLNL). Low stars and forks suggest little
  community pull even with Intel's name on one of them.
- The case for "riding a standard" works when the standard is where users already *are*
  (Verilog for synthesis/sim; Python for TB). SystemC synthesis users are mostly inside
  Catapult/Stratus flows, a commercial captive audience, so an open SystemC front end mostly
  competes with free translators nobody uses, not with those flows.
- SCCL's "templated classes for parameterized hardware" pitch overlaps strongly with fw-hdl's
  params-struct/factory strengths. That is a sign SystemC-class designers want parameterization,
  and fw-hdl could pitch to them without parsing SystemC.

### Gaps
- No usage/adoption data found for SC2V or for systemc-clang beyond the papers.
- intel/systemc-compiler (original repo) star count and 2025-2026 commit activity not fetched.
- FIRRTL spec "standardization" story (spec repo, CIRCT adoption timeline) not separately sourced.

## Q3. Industry sentiment: SystemC HLS vs C++ HLS vs new HDLs vs LLM-generated RTL

### Takeaway
Commercial C++/SystemC HLS (Catapult, Stratus) has strong flagship references (NVIDIA, Google,
STMicro, NXP), and NVIDIA's open MatchLib is SystemC. The research activity of 2025-2026 is
dominated by LLM-for-HLS papers that use HLS C++ as the generation target or reference. New
HDLs get little mention in industry surveys. I could not extract Wilson's exact SystemC/C++
percentages.

### Cited Findings
- NVIDIA with Catapult C++ HLS: code 5X simpler, 1000X fewer CPUs for regression, 1000X more tests, design time -50%, total dev incl. verification -40% (vendor marketing) — [Siemens/Mentor NVIDIA case](https://mentor.com/hls-lp/success/nvida-hls)
- Catapult customer webinar presenters: Google, NASA-JPL, NVIDIA, NVIDIA Research, NXP, STMicro, Viosoft — [Siemens webinar](https://webinars.sw.siemens.com/it-IT/customers-discuss-their-real-world-use-of-high-level-synthesis/)
- NVIDIA MatchLib: "SystemC/C++ library of commonly-used hardware functions and components that can be synthesized by most commercially-available HLS tools" — [NVlabs/matchlib](https://github.com/NVlabs/matchlib)
- Wilson 2024: only 14% of IC/ASIC projects achieved first-silicon success, the lowest in two decades; UVM near 80% in IC/ASIC; design engineers spend 51% of time on design, 49% on verification — [Verification Academy 2024 study](https://verificationacademy.com/topics/planning-measurement-and-analysis/2024-siemens-eda-and-wilson-research-group-functional-verification-study/); [Sigasi blog](https://www.sigasi.com/news/verification-blog/); [WRG PDF](https://static.sw.cdn.siemens.com/siemens-disw-assets/public/1NyfMZJ3nuPhMGQCGFDITG/en-US/ic-asic-functional-verification-trend-report-wp-86424-d3.pdf)
- Wilson 2024 notes declining Verilog (testbench) adoption, tracks PSS and now Python/cocotb — [WRG PDF](https://static.sw.cdn.siemens.com/siemens-disw-assets/public/1NyfMZJ3nuPhMGQCGFDITG/en-US/ic-asic-functional-verification-trend-report-wp-86424-d3.pdf)
- Siemens Verification Horizons (Sept 2025) on first-silicon success declining for system companies — [Verification Horizons blog](https://blogs.sw.siemens.com/verificationhorizons/2025/09/03/why-first-silicon-success-is-getting-harder-for-system-companies/)
- LLM+HLS research wave 2025-2026: ChatHLS (2025), Bench4HLS (Jan 2026), HLS-Seek (May 2026), FPGAgent (Aug 2026), HLSClaw "vibe coding to HLS" (Nov 2026), CorrectHDL using "HLS as reference" for agentic HDL (Nov 2025) — [ChatHLS](https://arxiv.org/pdf/2507.00642); [Bench4HLS](https://arxiv.org/pdf/2601.19941); [HLS-Seek](https://arxiv.org/pdf/2605.13536); [FPGAgent](https://arxiv.org/pdf/2608.23630); [HLSClaw](https://arxiv.org/pdf/2611.02784); [CorrectHDL](https://arxiv.org/pdf/2511.16395)
- "HLS designs typically underperform compared to hand-crafted RTL implementations" (FPGA hardware-engineer perspective paper, 2025) — [ResearchGate](https://www.researchgate.net/publication/388856979_High-level_Synthesis_for_FPGAs_-_A_Hardware_Engineer's_Perspective)
- LLM-generated UVM/DV research (HAVEN, AgentDV, UVMarvel, 2026) cite Wilson stats as motivation — [HAVEN](https://arxiv.org/pdf/2604.27643); [AgentDV](https://arxiv.org/pdf/2608.27148); [UVMarvel](https://arxiv.org/pdf/2605.04704)

### Inferences
- Industry money in "above-RTL" design flows to C++/SystemC HLS through commercial tools, and
  the new LLM wave is reinforcing HLS C++ as a target language (LLMs know C++). That is the
  strongest argument *for* some SystemC/C++ interop. The interop is on the model/verification
  side, not by replacing the tools.
- For fw-hdl's verification-heavy strengths (class models conformance-tested against RTL,
  generated transactors), Wilson's numbers (49% of time on verification, 14% first-pass
  success) are the more relevant market signal than HLS share.

### Gaps
- Exact Wilson 2024 percentages for SystemC and C/C++ as design or testbench languages: figures
  are raster images in the PDF and could not be extracted. Recommend reading Figures 15-17 of
  the IC/ASIC report and the FPGA report manually.
- No Semiconductor Engineering article on HLS adoption was retrieved (search returned arXiv
  only). No Cadence Stratus usage figures were found.
- No quantitative survey comparing new-HDL usage to HLS usage was found.

## Q4. SystemC <-> SystemVerilog bridges

### Takeaway
The practical bridge is Verilator `--sc` (Verilog becomes an SC_MODULE) for RTL-into-SystemC,
plus commercial mixed-language simulators. For SystemC-to-RTL, the open options are ICSC
(most complete, Intel-backed, SV output with SVA) and systemc-clang/SCCL (academic, Hcode IR);
SC2V is legacy.

### Cited Findings
- Verilator `--sc` SC_MODULE wrapper; library-link co-sim mode for embedding into other simulators — [Verilator connecting](https://verilator.org/guide/latest/connecting.html); [pyshine](https://pyshine.com/Verilator-Fastest-Open-Source-Verilog-Simulator/)
- ICSC: SystemC → readable SV, "tens of seconds" for complex multi-module designs, lint of common coding mistakes, SVA translation — [intel/systemc-compiler](https://github.com/intel/systemc-compiler)
- systemc-clang/SCCL: SystemC → Hcode → SystemVerilog, FPGA bitstream flow included — [SCCL paper](https://caesr.uwaterloo.ca/assets/pdfs/wu_23_sccl_fccm.pdf); [systemc-clang docs](https://systemc-clang.readthedocs.io/en/latest/)
- CIRCT ExportSystemC: HW IR → SystemC C++ (reverse direction; an IR-to-SystemC model generator) — [CIRCT](https://circt.llvm.org/docs/Dialects/SystemC/RationaleSystemC/)

### Inferences
- fw-hdl can offer "SystemC model of an fw-hdl block" today via Verilator `--sc` on its
  Verilog output, at near-zero cost. A native SystemC emission of the cycle-accurate class model
  (à la CIRCT ExportSystemC) would be the only differentiated version, and the evidence of demand
  is weak.

### Gaps
- No usage numbers for any bridge; SC2V status not checked.

## Q5. Cost/benefit evidence for a small project building a C++/clang front end

### Takeaway
The evidence argues against it: Google demoted xlscc to a contributor-maintained, best-effort
frontend; Dynamatic's authors report that MLIR/clang C front ends (Polygeist, ClangIR) are
incomplete and that tracking LLVM versions across projects (notably XLS) is impractical; the
SystemC translators each needed a dedicated institutional team and still support only subsets.

### Cited Findings
- xlscc: "a C++ HLS tool built on top of XLS" from "a subset of C++", libclang-based, "most C++17 language features"; never supports pointers, function pointers, virtual methods; `XlsInt<Width,Signed>` types; loops unrolled or made sequential; `#pragma hls_top` — [xlscc README](https://github.com/google/xls/blob/main/xls/contrib/xlscc/README.md); [XLS[cc] overview](https://google.github.io/xls/tutorials/xlscc_overview/); [xlscc integers](https://google.github.io/xls/tutorials/xlscc_integers/)
- xlscc status: "an alternate XLS frontend, primarily maintained by its original contributor"; "The core XLS authors do not expect to maintain this tool outside of a best-effort basis" — [xlscc README](https://github.com/google/xls/blob/main/xls/contrib/xlscc/README.md)
- XLS docs pitch xlscc as "of particular interest for teams with existing C++ HLS code bases" — [XLS docs](https://google.github.io/xls/)
- Dynamatic (Xu, Murphy, Josipović, arXiv Mar 2026), "Is It a Good Idea to Build an HLS Tool on Top of MLIR?": Polygeist and ClangIR "alone do not provide fine-grained IR optimizations, making them non-competitive with LLVM-based HLS compiler frontends"; "most MLIR-based projects eventually lower their custom dialect to LLVM IR"; "it is impractical for us to constantly update and synchronize Dynamatic's LLVM version with XLS (which is updated daily)" — [arXiv 2603.19856](https://arxiv.org/html/2603.19856)
- ICSC pins Clang/LLVM 18.1.8 and a specific SystemC (3.0.0), so a clang front end means tracking clang versions — [intel/systemc-compiler](https://github.com/intel/systemc-compiler)
- systemc-clang targets SystemC 2.3.3 (older than ICSC's 3.0.0), which suggests version lag in academic front ends — [systemc-clang docs](https://systemc-clang.readthedocs.io/en/latest/)

### Inferences
- A C++/SystemC front end for fw-hdl would (a) duplicate a function Google itself relegated to
  best-effort, (b) tie the project to clang version churn, and (c) still accept only a subset,
  so users would rewrite code anyway. For a small team the cost is high and ongoing.
- A cheaper interop is to reuse an existing translator (ICSC → SV, then fw-hdl-fe-sv) or to
  support SystemC as a *verification/model consumer* via Verilator `--sc` / emitted models.
  This fits the user's Zuspec-first rule: an importer becomes another front end producing Zuspec IR.
- xlscc lives in the XLS repo. fw-hdl's XLS engine adapter could, in principle, accept
  xlscc-produced XLS IR as an opaque block, but that would be an XLS-specific path (note the
  user's non-XLS-centric constraint).

### Gaps
- Bambu (PandA) clang front-end experience was not researched (budget).
- No data on how many external users xlscc has; no download stats.
- Effort figures (person-years) for ICSC or SCCL not found in sources.
