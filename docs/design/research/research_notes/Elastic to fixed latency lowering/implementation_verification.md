# Handshake vs fixed-latency pipelines: implementation cost, cost-reduction patterns, and equivalence verification

Scope: ASIC-focused, 2000-2026. Primary sources were preferred. Where the only source is a blog, tutorial or patent, the finding says so. Quantified ASIC data on "ready removal" turned out to be scarce (see Gaps).

## (a) What do handshakes cost (area, timing, buffering)?

### Takeaway
The main cost of ready/valid is timing, not area. Ready (stall) is a backward signal. Left combinational, it accumulates delay across stages and fans out to every enable in the pipeline. Registering it breaks the chain, but every registered-ready point then needs one extra entry of storage (a skid buffer, roughly doubling the registers at that stage) or else it gives up throughput. The best quantified ASIC area data comes from the latency-insensitive design (LID) literature. In 90 nm, shells cost 13-16% of a 32x32 pipelined multiplier, latch-based elastic wrappers cost 5-10%, and shells are about 1-3% of a whole chip.

### Cited Findings
- **Combinational ready chain.** In a simple STB/BUSY handshake, "BUSY is combinational, so its delay accumulates at each stage moving backward," which limits clock speed in long pipelines. Registering BUSY (a "buffered handshake") enabled a 200 MHz target against a natural 100 MHz on FPGA. Gisselquist estimates the buffered version "at least doubled" the LUT count, though he did not measure it. Registering BUSY *without* a buffer adds an idle cycle between stages, slowing the pipeline "by a factor of two." Holding READY low when idle (common in AXI examples) costs a clock per transfer. — [ZipCPU, "Strategies for pipelining", 2017-08-14](https://zipcpu.com/blog/2017/08/14/strategies-for-pipelining.html)
- **Why a skid buffer is needed.** The ZipCPU's combinational stall rippled back through read-operands, decode and prefetch, leaving little slack at higher clock rates. A skid buffer "lets the stall be registered." Its state is one extra data word plus a valid bit (`r_valid`, `r_data`), and optionally registered outputs (`OPT_OUTREG`). No area figures are given. — [ZipCPU, "Building a Skid Buffer for AXI processing", 2019-05-22](https://zipcpu.com/blog/2019/05/22/skidbuffer.html)
- **Fan-out of a global stall.** A single global stall that must reach every flip-flop in a large module may not get to them all within one cycle, which creates a timing problem. — [US patent 6,885,375 "Stalling pipelines in large designs"](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/6885375)
- **AXI register-slice cost/throughput (AMD).** "Light-Weight" mode is a one-stage register on payload plus VALID/READY. It "minimizes resources while isolating timing paths" but "always incurs one bubble cycle following each transfer," giving a 50% maximum duty cycle. AMD recommends it for AW/AR/B and for all AXI4-Lite channels. — [AMD PG373 AXI Register Slice, Light-Weight](https://docs.amd.com/r/en-US/pg373-axi-register-slice/Light-Weight). "Full" mode registers payload and both handshake outputs at full throughput, i.e. the two-entry skid form, and is the default for W and R in non-Lite AXI. — [AMD PG373 Fully-Registered](https://docs.amd.com/r/en-US/pg373-axi-register-slice/Fully-Registered); [AMD PG059 Register Slice Options](https://docs.amd.com/r/en-US/pg059-axi-interconnect/Register-Slice-Options). The modes available per channel are Bypass, Full, Light, SI_Reg, SLR Crossing, SLR TDM Crossing and Multi-SLR Crossing (PG059).
- **Forward/backward-only slices.** An open AXI register slice (ADI axi_dmac, as packaged in Debian UHD) has separate `FORWARD_REGISTERED` (data+valid) and `BACKWARD_REGISTERED` (ready) parameters. This is the "forward/reverse" split used in Arm CoreLink terminology. — [axi_register_slice.v](https://sources.debian.org/src/uhd/3.15.0.0-4/fpga-src/usrp3/lib/vivado_ipi/axi_dmac/axi_register_slice.v). Lattice's equivalent offers Full-Weight, Light-Weight and Input-Registered modes, with one cycle of latency per slice. — [Lattice AXI Register Slice](https://radiantip.latticesemi.com/IP_Repository/extract/latticesemi.com_axi_register_slice_1.0.0/doc/introduction.html)
- **Chisel Queue knobs expose the same trade-off.** `pipe=true`: "a single entry queue can run at full throughput (like a pipeline). The ready signals are combinationally coupled." `flow=true`: inputs are consumed on the same cycle, and "the valid signals are coupled." Defaults are `entries=2, pipe=false, flow=false`, i.e. a two-entry queue with no combinational paths. — [Chisel3 Queue API](https://www.chisel-lang.org/api/latest/chisel3/util/Queue$.html)
- **Quantified LID wrapper area (90 nm industrial std-cell, Synopsys DC).** Wrapping a DesignWare 32x32 pipelined multiplier (2-6 stages): LID-1ss shell overhead fell from 16% to 13% (queue size 1) as the multiplier grew. The latch-based SEA (SELF-style) wrapper grew from 5% to 10%. Shell area "is dominated by the area of its queues," which scale with channel width. Latch-based elastic buffers cost about 2/3 the area of flip-flop relay stations, because two latches provide the needed 2-token capacity. Slack and wire-length analysis at 500-1250 MHz, 64-bit channels: the SEA two-input join has unavoidable combinational paths between shells, which limits clock frequency or forces extra elastic buffers that cost throughput. — [Li, Collins, Sonalkar, Carloni, "Design, Implementation, and Validation of a New Class of Interface Circuits for Latency-Insensitive Design", MEMOCODE 2007](http://www.cs.columbia.edu/~luca/research/lidArch_MEMOCODE07.pdf)
- **Chip-level LID overhead.** Shells add 1.04% area with queue size 1 and 3.26% with queue size 2, relative to the overall chip. — [Collins & Carloni 2008 / Li & Carloni TCAD (search snippet; full text not read)](http://www.cs.columbia.edu/~luca/research/lidficTranscad.pdf)
- **Elastic (SELF) cost.** An elastic buffer is a pair of elastic half-buffers, analogous to master/slave latches, so a latch-based EB has "no storage overhead" against a flip-flop. — [Cortadella, Kishinevsky, Grundmann, SELF, TAU 2006 / DAC 2006](https://www.cs.upc.edu/~jordicf/gavina/BIB/files/self_tau06.pdf). Eager SELF has no combinational cycles but uses more area and power than lazy SELF. Measured on a MiniMIPS in 0.5 um (snippet only; baseline not confirmed). — [Stevens et al., Springer 2012](https://my.ece.utah.edu/~kstevens/docs/springer12.pdf)
- **Credit/round-trip buffer cost.** For full throughput, each virtual channel needs at least enough buffering to cover the credit round-trip delay: wire both ways plus the processing time at the upstream and downstream router. Buffer area therefore grows linearly with the number of VCs. — [LBL, ICCD 2012](https://CRD.lbl.gov/assets/pubs_presos/dubiccd12.pdf). Rule of thumb from a patent: turnaround of X cycles means a buffer of X flits. — [US 9,515,961](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/9515961)

### Inferences
- A stage with registered ready but no skid entry loses half its throughput (AMD Light mode, ZipCPU "factor of two"). Full throughput with registered ready needs 2 entries per cut point, so storage at that point doubles. This is the "skid doubling" cost.
- For a fixed-latency datapath of depth k, a full elastic implementation adds k-1 to k extra data registers if every stage is skid-buffered. Putting a single output FIFO of depth >= k + round-trip at the boundary moves all of that storage to one place, where it can be SRAM or a latch array.
- The LID numbers (5-16% on a multiplier) are an upper reference for per-module wrapping. Per-stage ready logic inside a datapath is likely cheaper in area but worse in timing.

### Gaps
- No ASIC paper was found that directly compares area and Fmax of "global stall" vs "skid per stage" vs "valid-only + credit/output-FIFO" for the same datapath. The ZipCPU LUT doubling is an estimate on FPGA.
- The Arm NIC-400 / CoreLink "forward / reverse / full" register-slice definitions are in the licensed TRM (DDI 0475), which was not retrievable. Arm community threads only cover the "present / time_closure / bypass" placement options. — [Arm community](https://community.arm.com/support-forums/f/soc-design-and-simulation-forum/51362/what-is-the-difference-between-time_closure-and-present-options-in-nic-400)
- Dally & Harting (2012) was not consulted directly; its textbook treatment of credits and elastic pipelines is uncited here.

## (b) Design patterns that cut handshake cost

### Takeaway
The pattern hierarchy is as follows:
- **Valid-only.** A "traveling CE" / valid-only pipeline with no stall is cheapest.
- **Global stall.** A global clock-enable stall is cheap in logic but has a fan-out and timing problem.
- **Per-stage handshake.** A per-stage combinational ready gives full throughput but a long backward path.
- **Registered ready.** Registered ready plus a skid buffer gives full throughput and short paths at about 2x registers at the cut. A registered ready with no skid halves throughput.

The standard way to remove handshakes from a datapath is to run it valid-only at fixed latency and push back-pressure to the boundary. That means an output FIFO sized at k + round-trip, with entry admission gated by credits or "FIFO has room for everything in flight."

### Cited Findings
- **Global CE.** A single clock-enable gates all stages. It needs almost no logic and suits fixed-rate DSP (filters, NCOs, resamplers). It cannot mark output validity. **Traveling CE** forwards valid with the data. It is "cheap and fast" but "cannot handle stalls," so every stage must always accept. It suits multipliers, FFTs and video chains. — [ZipCPU 2017](https://zipcpu.com/blog/2017/08/14/strategies-for-pipelining.html)
- **Buffered handshake.** Gisselquist says it is rarely needed and has used it mainly in complex Wishbone peripherals such as SDRAM and DDR3 controllers. — [ZipCPU 2017](https://zipcpu.com/blog/2017/08/14/strategies-for-pipelining.html)
- **Partial ready breaking.** Break the ready chain every few stages by registering it. Because the stall arrives a cycle late, the registering stage needs one extra entry to absorb the in-flight item. — [AICLAB tutorial (Medium) — secondary/tutorial source](https://medium.com/@aiclab.official/the-complete-guide-to-hardware-pipeline-design-with-backpressure-41d40ef6818d). The same tutorial recommends updating data registers only on actual transfer, which saves switching, and leaving the wide datapath unreset so only the valid chain needs reset, saving reset routing and area. — [AICLAB](https://aic-lab.com/rtl/pipeline/)
- **Intel guidance.** Skid buffers can pipeline FIFO handshakes and can be cascaded, but almost-full/almost-empty flags are preferred where possible. In other words, push the stall decision early by the in-flight depth. This is the credit / "pipelined valid with FIFO" idea. — [Intel Hyperflex High-Performance Design Handbook, "Flow control with skid buffers"](https://intel.com/content/www/us/en/docs/programmable/683353/21-3/flow-control-with-skid-buffers.html)
- **Credit sizing.** Size buffering to at least the credit round trip for full throughput. — [LBL ICCD 2012](https://CRD.lbl.gov/assets/pubs_presos/dubiccd12.pdf). Network-calculus closed forms for the optimal credit buffer size under latency-rate routers. — [IEICE Trans. Electron. E92.C(10), 2009](https://www.jstage.jst.go.jp/article/transele/E92.C/10/E92.C_10_1276/_article/-char/en). End-to-end credit sizing with TDMA cut NoC buffer area by 84% against prior methods. — [Murali et al., CODES+ISSS 2006](https://si2.epfl.ch/demichel/publications/archive/2006/Murali_Buffer-sizing_codes06.pdf)
- **Clock gating as stall.**
  - Patents describe using the stall to gate stage clocks instead of muxing enables. The stall propagates backward only until it meets an empty stage, and is latched at each stage to keep it in lockstep. — [US 7,308,593 / 7,685,457 "Interlocked synchronous pipeline clock gating"](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/7308593)
  - Gating the downstream clock when the stage holds invalid data removes bubbles, and the pipeline then behaves like a FIFO, so adjacent FIFOs "may be reduced or eliminated." — [US 7,653,807](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/7653807)
  - In LID-1ss, a clock-gating signal "fire" decides when the core advances. This is a stall-by-clock-gate wrapper. — [Li et al. MEMOCODE 2007](http://www.cs.columbia.edu/~luca/research/lidArch_MEMOCODE07.pdf)
- **Latency-insensitive relay stations.** Relay stations (2-entry, full throughput) pipeline long wires between LI modules. Inserting an elastic buffer "introduces a void token and ... may lower system throughput" in loops. — [Li et al. MEMOCODE 2007](http://www.cs.columbia.edu/~luca/research/lidArch_MEMOCODE07.pdf); [Carloni, McMillan, Sangiovanni-Vincentelli, "Latency Insensitive Protocols", CAV 1999 / TCAD 2001](https://ieee-ceda.org/files/ieeeceda/2025-07/3-540-48683-6_13.pdf)
- **Retry relay station / fusion shell.** This variant fuses shells with their input relay stations to save area (no percentage in the snippet). — [Casu & Macchiarulo, "Latency-Insensitive Design: Retry Relay-Station and Fusion Shell"](https://www.researchgate.net/publication/222227089_Latency-Insensitive_Design_Retry_Relay-Station_and_Fusion_Shell)

### Inferences
- The recipe for lowering an elastic spec to a fixed-latency implementation is:
  1. Make the datapath valid-only (traveling CE), with no ready inside it.
  2. Place one output FIFO (or credit counter) at the boundary, of depth >= pipeline depth k + ready round-trip.
  3. Admit input only when the credit count is > 0.

  This removes all per-stage ready logic, skid registers and ready fan-out, at the cost of one FIFO. That FIFO is often already present, and can be SRAM or latch-based, which costs about 2/3 the area of flip-flops per the Li et al. data on latch EBs.
- When stalls are truly rare (or the source can be gated), a global CE/clock-gate stall is cheaper than skid buffers. It needs fan-out buffering or a one-cycle-early stall, since the stall is then effectively registered and needs one entry of slack.

### Gaps
- No vendor app note was found that quantifies "valid-only + output FIFO" against "per-stage skid" for the same block.
- No numbers were found for clock-gating-as-stall area or power against an enable mux in a modern node.

## (c) Verifying a fixed-latency / valid-only implementation against a back-pressured (elastic) specification

### Takeaway
Cycle-accurate SEC does not apply directly, because latency and handshakes differ. Practitioners use one of four approaches:
1. **Transaction-based SEC.** The user declares latency and throughput, or the tool infers them (Calypto/Siemens SLEC; Jasper SEC/C2RTL; VC Formal SEQ/DPV with transaction mapping).
2. **Latency-insensitive equivalence.** Compare the *sequence of valid tokens* at each output, ignoring timing. Academic examples are the Pan & Batten BLEC harness (MEMOCODE 2023, built on JasperGold FPV), ElasticMiter (ASPLOS 2025), and Li et al.'s NuSMV refinement proofs (2007).
3. **SVA protocol checkers** (valid stable until ready, data stable while stalled, no drop/dup) plus formal induction.
4. **Simulation scoreboards** that compare in-order token streams under random stall injection.

### Cited Findings
- **Transaction equivalence (C/C++ vs RTL).** It "ignores these details and checks that the results agree only when both are ready." The RTL may take many cycles while the C result is untimed. — [SemiEngineering, "Faster Formal Verification Closure For Datapaths In AI Designs" (Synopsys-authored)](https://semiengineering.com/faster-formal-verification-closure-for-datapaths-in-ai-designs/)
- **SEC needs user timing annotation.** The user must tell the checker that "the throughput of his transaction is 3 clock cycles with an initial latency of 3 cycles." The checker must also support multi-cycle constraints, don't-cares, output-check conditions and sampling rates. — [EE Times, "Sequential equivalence checking for RTL models"](https://www.eetimes.com/sequential-equivalence-checking-for-rtl-models/)
- **Handshake designs break naive SEC.** When interface validity is governed by handshakes whose timing depends on pipeline depth, the designs are instead "checked to see if they are equivalent on the transaction-level." — [US 7,350,168 "Equivalence checking between designs with sequential differences"](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/7350168)
- **Calypto SLEC (now Siemens).** Used when "sequential behavior is not the same," including HLS C/SystemC to RTL and sequential clock-gating optimizations. SLEC 6.0 (2011) added "automatic inferencing of latency and throughput refinements" for the Cadence C-to-Silicon integration. A Calypto whitepaper recommends transaction/handshake interfaces to localize latency/throughput differences. — [Electronic Design](https://www.electronicdesign.com/news/products/article/21775153/equivalence-checker-handles-sequential-logic); [EDACafe, Calypto SLEC release](https://edacafe.com/nbc/articles/1/964062/Calypto-Announces-Breakthrough-Formal-Verification-Technology-with-Latest-SLEC-Release); [Calypto "Managing Logic Transformations" (Scribd copy)](https://www.scribd.com/document/470573648/ManagingLogicTransformationsFinal)
- **VC Formal SEQ.** It auto-generates output-port checks and also runs internal sequential difference checks, in a hierarchical SoC SEC flow. — [Case study, ResearchGate 2024](https://www.researchgate.net/publication/382847155_A_Case_Study_on_Formal_Sequential_Equivalence_Checking_based_Hierarchical_Flow_Setup_towards_Faster_Convergence_of_Complex_SOC_Designs)
- **Limitation in practice (C-to-RTL, 2024).** "Appropriate latency was easily introduced in model comparisons to properly handle the gap in pipelined designs," but the formal tool "lacked features to enable the C/C++ model to retain past values." — [A Case Study on Formal Equivalence Verification Between a C/C++ Model and Its RTL Design, Springer 2024](https://link.springer.com/chapter/10.1007/978-3-031-71177-0_23)
- **Bounded Latency Equivalence Checking (BLEC).** Pan & Batten, Cornell, MEMOCODE 2023.
  - Defines the *stall-invariant property*: an LI module's sequence of egress informative events (val && rdy transfers) is identical under any ingress/egress stall pattern.
  - The harness instantiates a *strict* DUV copy and a *perturbed* copy, with N-entry FIFOs on every ingress and egress and "perturbers" that inject free stall variables. An equivalence checker asserts `s_val && p_val |-> s_msg == p_msg` when both egress FIFOs are non-empty.
  - Generated automatically by a Verilog parser from port naming, with JasperGold FPV scripts.
  - It found injected bugs in an LI processing element, a GCD unit and a pipelined RISC-V core. One RISC-V counterexample was 27 cycles long.
  - Some bounded proofs took tens of minutes to 1.5 hours. One run took 48 h wall time.
  - Proof acceleration modules were added.
  - The paper notes real bugs "only manifest when there is backpressure on the egress interface," e.g. a stall not propagated to a pipeline-register enable.

  — [Pan & Batten, "Formal Verification of the Stall Invariant Property for Latency-Insensitive RTL Modules", MEMOCODE 2023, doi:10.1145/3610579.3611081](https://www.csl.cornell.edu/~cbatten/pdfs/pan-stall-invariant-memocode2023.pdf)
- **ElasticMiter.** Elakhras, Xu, Erhart, Ienne, Josipović, ASPLOS 2025. "The latency-insensitive nature of dataflow circuits is incompatible with the standard notion of sequential equivalence." The paper defines equivalence on *token sequences*, "regardless of when the token exchanges take place." It builds a miter with sequence generators, nondeterministic wires and output buffers, and uses it to formally verify graph-rewrite patterns for dataflow HLS. — [ElasticMiter, ASPLOS 2025](https://www.epfl.ch/labs/lap/wp-content/uploads/2026/03/ElakhrasMar25-ElasticMiter-Formally-Verified-Dataflow-Circuit-Rewrites-ASPLOS25.pdf)
- **Refinement checking of LI wrappers.** The relay station and shell RTL were proved in NuSMV to be correct refinements of the abstract LID specification. The environment non-deterministically injects void/stop under a fairness constraint, and a monitor plus queue checks the token stream. — [Li et al., MEMOCODE 2007](http://www.cs.columbia.edu/~luca/research/lidArch_MEMOCODE07.pdf)
- **SE3.** Sequential equivalence "without assumption on cycle-accuracy, latch mapping, or I/O interface" of the checked circuits. — [par.nsf.gov 10412505](https://par.nsf.gov//servlets/purl/10412505)
- **SVA protocol checks for a skid/handshake stage.**
  - Assume reset clears valid, and that `valid && !ready |=> $stable(data) && valid`.
  - Assert that every input goes to the output or the buffer (no drop), that the buffer valid clears on accept, and that output data stays stable while stalled.
  - Proven by k-induction (depth 3) across the option combinations, with a 20-step cover trace.

  — [ZipCPU skidbuffer 2019](https://zipcpu.com/blog/2019/05/22/skidbuffer.html)

### Inferences
- A practical recipe for "elastic spec, fixed-latency impl" is a BLEC-style harness:
  1. Drive the elastic spec and the fixed-latency implementation (wrapped with its boundary FIFO/credit logic) from the same token source.
  2. Perturb stalls only on the spec's interfaces, and on the impl's boundary.
  3. Compare in-order output tokens through FIFOs.
  4. Separately prove an SVA "no overflow" invariant: credits >= 0, and the FIFO never overflows given the admission rule. This makes the removed ready provably unnecessary.

  Commercial transaction-SEC (Jasper SEC / C2RTL, VC Formal DPV/SEQ, Siemens SLEC) does the same once latency and throughput are declared or inferred.
- Fixed latency makes the transaction alignment trivial: output token i appears exactly k cycles after input token i is accepted. That allows a cheap cycle-offset SEC on the datapath *core* (spec stage logic vs impl, aligned by k), plus a separate protocol/credit proof at the boundary. This split is likely far more scalable than full BLEC, whose runtimes reach hours on a RISC-V core.

### Gaps
- Cadence Jasper SEC / C2RTL product pages returned HTTP 403. The specific transaction-alignment features (e.g. declaring latency, "transaction-based SEC") could not be cited from primary Cadence material. VC Formal DPV/SEQ transaction-mapping syntax was likewise not found in public docs.
- No published ASIC case study was found that converts an elastic (ready/valid) design to fixed latency and reports area/Fmax gains. Searches returned tutorials and patents only. The closest quantified proxies are the LID wrapper overheads above: 5-16% on a multiplier, 1-3% chip-level.
- Krstic et al. and Suhaib et al. on latency-insensitive / elastic equivalence (FMCAD/DAC) were not retrieved in this pass.
