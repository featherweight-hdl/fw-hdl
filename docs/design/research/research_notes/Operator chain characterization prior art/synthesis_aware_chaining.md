# Synthesis-aware chaining: estimating timing and area of multi-operator logic

Scope: ways to estimate the delay and area of operator chains, and of register-to-register subgraphs, more accurately than summing isolated operator delays. Covered: synthesis-feedback scheduling, subgraph characterization and caching, bit-level timing composition, and datapath fusion. Applicability is judged against an open ASIC flow (yosys + ABC + OpenSTA, sky130/asap7).

## 1. ISDC: iterative SDC scheduling with downstream synthesis feedback

### Takeaway
ISDC (Ye, Pan, Leary, Chen, Xu; arXiv 2024) is the most direct prior art. It cuts combinational cones and windows out of the current schedule, synthesizes them with yosys and OpenSTA on sky130, writes the measured delays into a pairwise delay matrix, and rebuilds the SDC timing constraints. Over 17 designs this cut registers by 28.5% on average, at about 41x the scheduling runtime. The code is in google/xls (`xls/fdo/`). It has no result cache.

### Cited findings
- **Paper.** "Subgraph Extraction-based Feedback-guided Iterative Scheduling for HLS", H. Ye, D. Z. Pan, C. Leary, D. Chen, X. Xu, arXiv:2401.12343, January 2024. — [arXiv](https://arxiv.org/html/2401.12343v1)
- **Problem.** Standard SDC estimates each operation's delay in isolation, so it misses the cross-operator optimizations that logic synthesis performs. — [arXiv](https://arxiv.org/html/2401.12343v1)
- **Path ranking (fanout-driven).** Each candidate path gets a score (their Eq. 3) that favours result registers with low fanout and wide bit width, i.e. registers that would be cheap to eliminate. The IR-level user count stands in for fanout. Critical delay divided by clock period breaks ties. The top *m* paths are extracted in each iteration. Fanout-driven ranking converged faster than delay-driven ranking. — [arXiv](https://arxiv.org/html/2401.12343v1)
- **Subgraph forms.**
  - A *path* is a single chain of operators.
  - A *cone* is built by a backward DFS from the endpoint that stops at cycle boundaries or primary inputs. It has many leaves and one root.
  - A *window* merges cones whose leaf sets are identical or overlap, so it can have several outputs.
  - Cones and windows beat paths, which got stuck in local minima. Windows were slightly better than cones. — [arXiv](https://arxiv.org/html/2401.12343v1)
- **Synthesis and measurement.** Each subgraph is emitted as Verilog, run through yosys logic synthesis, and then timed with OpenSTA against the SKY130 library. — [arXiv](https://arxiv.org/html/2401.12343v1)
- **Feedback model.** ISDC keeps a matrix D[u][v] holding the critical-path delay between every node pair. It starts from the additive per-op estimates and uses -1 for unconnected pairs.
  - Alg. 1: for every pair a synthesized subgraph covers, D[u][v] = min(D[u][v], measured subgraph delay). Estimates can only go down.
  - Alg. 2: rebuild the timing constraints in O(n²) with a forward topological pass plus a reverse pass, instead of an O(n³) Floyd–Warshall.
  - Wherever D[u][v] > T_clk, add the SDC constraint s_v − s_u ≥ ⌈D/T_clk⌉ − 1, which the paper writes as s_vi − s_vj ≤ −(⌈D/T⌉−1). Over-conservative constraints from the original estimates are pruned. — [arXiv](https://arxiv.org/html/2401.12343v1)
- **Results.** 17 XLS designs: crc32, binary_divide, hsv2rgb, sha256, fpexp_32, plus industrial ML-core, video-core and datapath blocks. Clock 2500 ps, or 5000 ps when a single op exceeds that, on sky130.
  - Registers: geometric-mean ratio 71.5%, i.e. −28.5%.
  - Pipeline stages: 6.93 → 4.85 (geometric mean).
  - Slack: ISDC uses about 39.1% more of the available slack.
  - Delay-estimation error fell to 3.4% over the iterations.
  - Runtime: about 40.8x the baseline (0.84 s → 34.46 s geometric mean). sha256 took 54.7 min versus 4.7 min.
  - Each benchmark ran 15 iterations with 16 subgraphs per iteration, synthesized in parallel. — [arXiv](https://arxiv.org/html/2401.12343v1)
- **AIG depth as a cheaper proxy.** The authors saw a linear correlation between post-synthesis STA delay and ABC AIG depth. They propose using AIG depth in place of mapping plus STA in future work. — [arXiv](https://arxiv.org/html/2401.12343v1)
- **Design choices.**
  - No back-annotation from place-and-route, because it is backend-specific.
  - The authors argue scheduling at IR level, rather than retiming gates, preserves algebraic structure for equivalence checking.
  - Co-optimizing schedule and logic is left as future work. — [arXiv](https://arxiv.org/html/2401.12343v1)
- **Open source.** The paper says ISDC is fully open-sourced in google/xls. — [arXiv](https://arxiv.org/html/2401.12343v1)
  - The upstream code is `xls/fdo/` (`iterative_sdc_scheduler.cc`, `extract_nodes.cc`, `node_cut.cc`, `delay_manager.cc`, `yosys_synthesizer.cc`, `grpc_synthesizer.cc`, `delay_synthesis_service.cc`). — [GitHub google/xls xls/fdo](https://github.com/google/xls/tree/main/xls/fdo)
  - Scheduling options and their defaults:
    - `use_fdo` (false)
    - `fdo_iteration_number` (5)
    - `fdo_delay_driven_path_number` (1)
    - `fdo_fanout_driven_path_number` (0)
    - `fdo_refinement_stochastic_ratio` (1.0)
    - `fdo_path_evaluate_strategy` ∈ {path, cone, window} (window)
    - `fdo_synthesizer_name` ("yosys", the only one supported)
    - `fdo_yosys_path`, `fdo_sta_path`, `fdo_synthesis_libraries` (Liberty)
    - `fdo_default_driver_cell`, `fdo_default_load`
    - — [scheduling_options.h](https://github.com/google/xls/blob/main/xls/scheduling/scheduling_options.h)
  - The `Synthesizer` interface (`SynthesizeNodesAndGetDelay(set<Node*>)`) returns only an integer delay in ps. I found no result cache or structural-hash lookup in `xls/fdo` (checked with grep). — [synthesizer.h](https://github.com/google/xls/blob/main/xls/fdo/synthesizer.h)
- **Baseline model being corrected.** XLS's own per-op model sweeps each op over bit widths in a synthesis tool and fits `a*bitwidth + b*log2(bitwidth) + c`. Ops with extra attributes get more terms, e.g. one-hot-select adds `c*(#cases) + d*log2(#cases)`. Per its documentation:
  - It does no cell mapping during estimation, so it is pessimistic when gates would merge across ops.
  - It is optimistic about load and wiring.
  - Path delay is accumulated op by op.
  - — [XLS delay estimation](https://google.github.io/xls/delay_estimation)

### Inferences
- ISDC's feedback is **monotone and pairwise**: it only ever lowers D[u][v]. That is the property that lets one measurement override a pessimistic additive estimate without ever making a schedule infeasible. The scheme ports directly to any SDC scheduler, and nothing in the method depends on XLS IR. A Zuspec-IR scheduler could use the same delay-matrix and constraint-rebuild design, with yosys/OpenSTA (or ABC AIG depth) as the measurement oracle behind an engine-neutral interface.
- The 28.5% register reduction comes from operators that fit in fewer cycles once fused logic is measured. The gain therefore comes from the gap between the additive estimate and real fused delay, which is largest for chains of logic, compare and mux ops and for add-into-add or mul-into-add chains (see sections 3–4).
- The ~41x runtime and the missing cache together suggest a clear improvement: memoize subgraph delays by a canonical structural key (see section 5).

### Gaps
- I did not verify per-design numbers, or whether ISDC was evaluated on asap7. The paper reports sky130 only and says it expects similar gains at advanced nodes without testing them.
- The paper reports no area figure beyond register count, i.e. no combinational area change.
- I did not determine whether XLS's current release still maintains or tests the FDO path.

## 2. Other synthesis-in-the-loop and mapping-aware scheduling

### Takeaway
The FPGA lineage (Cong & Zhang SDC 2006; MAPS 2015; mapping-aware pipelining, DAC 2015; Rizzi et al., DAC 2023; GNN delay predictors, ICCAD 2020) shows the same pattern: additive per-op delays are pessimistic, and folding mapping into scheduling saves 10–78% of FFs and up to 60% latency. MAPS's exact cut-based joint mapping and scheduling does not carry over directly to ASIC, where a cell's delay depends on load and there is no fixed unit like a K-LUT. The ideas that do carry over are cut and cone enumeration plus timing labels, and iterating with synthesis feedback.

### Cited findings
- **SDC scheduling.** Cong & Zhang, DAC 2006, cited as [1] in ISDC. Dependence, latency and relative-timing constraints are written as difference constraints s_u − s_v ≤ d. Clock-period constraints are derived from additive path delays. — [MAPS paper, Sec. 3](https://www.csl.cornell.edu/~zhiruz/pdfs/maps-fpga2015.pdf); [ISDC refs](https://arxiv.org/html/2401.12343v1)
- **MAPS** (Tan, Dai, Gupta, Zhang, FPGA 2015) jointly performs technology mapping and scheduling "instead of simply summing up the estimated delay values of individual operations."
  - It enumerates K-feasible cuts and cones over a bit-level graph, then labels nodes with an "L-value" (cycle, LUT level).
  - It deliberately *avoids* SDC clock-period constraints because "such modeling of the clock period constraints assumes additive delay," and handles all other timing requirements as SDC.
  - It is latency-optimal, and an incremental step handles resource constraints. — [MAPS, FPGA'15](https://www.csl.cornell.edu/~zhiruz/pdfs/maps-fpga2015.pdf)
- **MAPS results** against a commercial HLS tool on Xilinx:
  - Latency: up to 60% lower on real applications.
  - At a 5 ns clock: −25% FFs and −9% LUTs on average.
  - Kernels: all registers removed for XORR and GFMUL, and −78% FFs and −40% LUTs for CLZ.
  - LUTs went up in a few cases (SHA, MD5) because of duplication. — [MAPS, FPGA'15](https://www.csl.cornell.edu/~zhiruz/pdfs/maps-fpga2015.pdf)
- **Mapping-aware pipelining** (Zhao, Tan, Dai, Zhang, DAC 2015) gives an exact MILP formulation of throughput-constrained, mapping-aware modulo scheduling with area minimization. — [DAC'15](https://www.csl.cornell.edu/%7Ezhiruz/pdfs/pipemap-dac2015.pdf); [summary](https://rzhao01.github.io/publication/pipelining_dac2015)
- **ISDC's view of MAPS.** The authors note that this MILP mapping-aware line maps operations to LUTs but "cannot capture inter-operation optimizations present in logic synthesis." — [ISDC](https://arxiv.org/html/2401.12343v1)
- **Rizzi, Guerrieri, Josipović, DAC 2023** (dataflow and elastic circuits). Their premise is that pipelining approaches which ignore FPGA-synthesis logic optimization are over-conservative.
  - Method: iterate between FPGA synthesis, critical-path identification and buffer placement.
  - Results: up to −29% execution time and up to −21% area. — [EPFL Infoscience](https://infoscience.epfl.ch/record/307849?ln=en); [dblp](https://dblp.org/rec/conf/dac/RizziGJ23)
- **Learned mapping-aware delay** (Ustun et al., ICCAD 2020). Their premise is that HLS tools use "simple additive delay models based on pre-characterization of individual operations." A GNN that predicts mapping-aware delay improved HLS operation delay prediction by 72% (RMSE) over Vivado HLS's estimates. — [ICCAD'20](https://www.csl.cornell.edu/~zhiruz/pdfs/dsp-gnn-iccad2020.pdf)
- **ASIC-targeted delay prediction.** TU/e compared graph-based and non-graph learning models for ASIC HLS delay. The motivation is that HLS estimates "often deviate significantly" from ASIC logic-synthesis results. — [TU/e](https://research.tue.nl/en/publications/delay-prediction-for-asic-hls-comparing-graph-based-and-nongraph-/)
  - HLS-Timer (ASP-DAC 2026) does path-level GNN delay prediction for Vitis/Vivado and reports Pearson R = 0.94 on unseen designs. It targets FPGA. — [ASPDAC'26 PDF](https://zhaokang-lab.github.io//papers/2026/2026_ASPDAC_HuZiBo.pdf)
- **Routing and net delay.** Static pre-characterized delays miss net delay from data broadcast/fanout (Cornell, DAC 2020). — [DAC'20](https://www.csl.cornell.edu/~zhiruz/pdfs/hls-timing-dac2020.pdf)

### Inferences
- What carries over to ASIC:
  - The iterate-and-correct loop (ISDC, Rizzi), which works with any synthesis oracle.
  - Cone and window enumeration bounded by cycle cuts. This is MAPS's cut enumeration with a standard-cell mapper plus STA in place of the K-LUT depth count.
  - Keeping non-clock constraints in SDC while handling clock-period feasibility with a separate, non-additive oracle. That is the same split MAPS makes.
- What does not carry over: unit-delay LUT levels as the timing metric. For ASIC, ABC AIG depth or mapped-gate depth is a reasonable cheap proxy. ISDC reports a linear correlation, but on sky130 only.
- Learned predictors are the other route. They need training data, which an ISDC-style loop with a cache would produce as a by-product.

### Gaps
- I could not retrieve the 2025 DATE paper "Operation Dependency Graph-Based Scheduling for HLS" (DOI 10.23919/DATE64628.2025.10993042) beyond its title.
- I did not find the TU/e accuracy numbers or its year.
- I found no ASIC-specific analogue of MAPS (joint standard-cell mapping and scheduling) in 2015–2026 literature.
- I did not research Vitis HLS or Catapult internal chaining models. They are not documented publicly in sources I found.

## 3. Bit-level and fine-grained arrival-time models

### Takeaway
Bit-level chaining, where the LSBs of a following op start before the MSBs of the previous one finish, is old work. Most of it comes from the Complutense Madrid group (DATE 2005/2006, ICCAD 2002) and reports cycle-length reductions of 60–70%. In modern flows the same idea appears as per-bit arrival times in bit-heap and compressor-tree construction (FloPoCo; Verma & Ienne). Mainstream HLS has no word-level model of the "multiplier output profile overlaps a following adder" effect. Bit-level graphs (MAPS) or measuring the fused subgraph (ISDC) capture it implicitly.

### Cited findings
- **Ruiz-Sautua, Molina, Mendías, Hermida, "Behavioural Transformation to Improve Circuit Performance in HLS", DATE 2005.** — [arXiv 0710.4801](https://www.arxiv.org/pdf/0710.4801)
  - Operations are split into fragments that can run in non-consecutive cycles, and several data-dependent fragments can be computed in the same cycle.
  - The transformation is driven by latency and per-operation execution time.
  - Circuits were "on average 60% faster" with "only slight increments in the circuit area." One example shows a 62% cycle reduction with 28% area saving.
- **Pre-synthesis multiplication optimization (same group, DATE 2006).** Bit-level chaining lets data-dependent operations such as additions and multiplications execute in the same cycle "with a rippling effect." Reported results: on average 70% faster, with area reductions in most cases. — [DATE'06 PDF](https://past.date-conference.com/proceedings-archive/2017/pyear/PAPERS/2006/DATE06/PDFFILES/11F_3.PDF) (claims from search snippet; full text not read)
- **Bit-level scheduling of heterogeneous specifications** (Molina et al., ICCAD 2002). It combines bit-level scheduling with bit-level hardware reuse and gets smaller datapaths. — [ICCAD'02 PDF](https://cecs.uci.edu/~papers/compendium94-03/papers/2002/iccad02/pdffiles/09a_1.pdf) (snippet only)
- **Carry propagation sets the MSB arrival time.** An operator's propagation delay comes mainly from its most significant bit, which depends on carry propagation. This is why ripple and carry-select trade-offs matter for chaining. — [EURASIP 2011](https://asp-eurasipjournals.springeropen.com/counter/pdf/10.1155/2011/927670) (snippet)
- **Arrival-time-aware compressor trees.** Verma & Ienne (ICCAD 2004) note that compressor trees can be suboptimal when input arrival times differ, and should be built using each signal's arrival time. — [Verma & Ienne ICCAD'04](https://www.epfl.ch/labs/lap/wp-content/uploads/2018/05/VermaNov04_ImprovedUseOfTheCarrySaveRepresentationForTheSynthesisOfComplexArithmeticCircuits_ICCAD04.pdf)
- **FloPoCo bit heaps.** Each bit in the heap carries an arrival time. Multipliers and sub-products throw their partial-product bits onto the heap of an enclosing operator, so compression of the whole computation is deferred and optimized together. The "Arithmetic around the bit heap" framework (de Dinechin et al., FPL 2013) also treats DSP blocks as heap elements. — [HAL ensl-00738412](https://hal-ens-lyon.archives-ouvertes.fr/ensl-00738412v1)
- **Multi-op library components with chaining (1997).** Older work describes library components with built-in chaining, and chained timing tables that give the total delay of two or more serially connected operations. — [ASP-DAC'97, TU Dortmund](https://ls12-www.cs.tu-dortmund.de/daes/media/documents/publications/downloads/1997-asp-dac.pdf); [US patent 6,026,219](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/6026219) (snippets)

### Inferences
- A useful word-level model shape for mul→add or add→add chains, inferred and not taken from a source: model each operator's output as a **per-bit arrival profile** a_i(bit). For example, a ripple or prefix adder gives roughly a + k·i or a + k·log i, and an array or tree multiplier's product bits peak in the middle and upper columns. Compose by taking the max over the input profiles at each bit.
  - The fused mul+add case is not well described by "the multiplier then the adder" at all. The addend goes into the multiplier's partial-product compressor tree, and one carry-propagate adder (CPA) sits at the end (section 4). So the right model is "a tree over more rows + one CPA", not "profile overlap".
- For an open flow, measuring the fused subgraph (ISDC-style) captures these effects without building a bit-level analytical model. A bit-level model is only worth the effort if measurement or caching is too slow.

### Gaps
- I found no 2015–2026 paper giving a validated analytical model of multiplier-output and adder-input arrival overlap for standard-cell flows.
- The DATE'06 and ICCAD'02 numbers come from search snippets. I did not verify them in the full text.

## 4. Datapath merging and carry-save fusion

### Takeaway
Merging add/sub/mul chains into one sum-of-products (SOP) is the biggest structural reason why fused delay is less than the summed delay. Each operator's own carry-propagate addition is replaced by one carry-save compressor tree and a single final CPA. Commercial tools do this routinely (Synopsys DC datapath extraction and the older BOA). Academic restructuring (Verma & Ienne 2004) reaches up to −46% critical path, with −10–20% area in many cases, beyond what Synopsys BOA achieved. Yosys has a limited form: `alumacc` folds $add/$sub/$mul trees into `$macc` cells, which `maccmap` lowers, and `booth` gives radix-4 Booth multipliers. ABC then works only at bit level.

### Cited findings
- **Synopsys datapath extraction.** DC extracts the largest possible sum-of-products blocks and uses carry-save intermediate results, with one final CPA. The guidance: "the most important technique to improve the performance of a datapath is to avoid expensive carry-propagations", and extraction should "extract the biggest possible datapath blocks." `analyze_datapath_extraction` reports RTL coding styles that block extraction, to be fixed first on timing-critical paths. — [Synopsys technical bulletin](https://synopsys.com/designware-ip/technical-bulletin/techniques-for-improving-qor.html); [DC Ultra datasheet](https://origin-www.synopsys.com/content/dam/synopsys/implementation&signoff/datasheets/dc-ultra-ds.pdf)
- **No public numbers from Synopsys.** None of the Synopsys public material I found gives quantified delay or area gains. The Zimmermann & Tran "Optimized synthesis of sum-of-products" paper is the primary reference, but I could not retrieve its text. — [SciSpace record](https://scispace.com/pdf/optimized-synthesis-of-sum-of-products-31q2cbguch.pdf)
- **Verma & Ienne, ICCAD 2004 (EPFL).**
  - Method: restructures dataflow graphs so arithmetic mixed with logic ops, as in bit-level C code, can still be merged into compressor trees.
  - Results: "reduces tangibly the critical path by up to 46%," often matching manual implementations, and reduces cell area "by up to 10–20%" in many cases.
  - Against Synopsys BOA, e.g. on the ADPCM decoder: original 1.92 ns, BOA unchanged (0%), theirs 1.04 ns (−46%). BOA is Synopsys's "Behavioural Optimisation of Arithmetic", and they describe it as similar to earlier CSA-inference work.
  - Some designs trade area for delay, with up to +151% and +833% area at the minimum-delay point.
  - — [Verma & Ienne ICCAD'04](https://www.epfl.ch/labs/lap/wp-content/uploads/2018/05/VermaNov04_ImprovedUseOfTheCarrySaveRepresentationForTheSynthesisOfComplexArithmeticCircuits_ICCAD04.pdf)
- **Bit-heap fusion.** FloPoCo bit heaps generalize SOP fusion: fused multiply-accumulate and dot products become a single heap compression. Kumm & Zipf give ILP-optimal pipelined compressor trees (FPL 2014). — [HAL](https://hal-ens-lyon.archives-ouvertes.fr/ensl-00738412v1); [arXiv 1806.08095](https://arxiv.org/pdf/1806.08095)
- **Yosys cells.**
  - `$macc`: "summing up a sequence of products and other injected summands", "typically created by the alumacc pass, which transforms $add and $mul into $macc cells."
  - `$macc_v2`: "a generic fused multiply-add operation" that supersedes `$macc`.
  - `$alu`: created by alumacc from $add/$sub/compare cells.
  - `$lcu`: fast carry lookahead, created when `$alu` is techmapped.
  - — [Yosys coarse arithmetic cells](https://yosyshq.readthedocs.io/projects/yosys/en/latest/cell/word_arith.html)
- **Yosys `booth`.** Maps `$mul` cells of at least 4x4 operands with an 8-bit or wider result to radix-4 Booth multipliers. `-lowpower` is for signed multipliers only. The example ordering in the source is `opt; wreduce; opt; booth; alumacc; maccmap; opt` (then techmap, dfflibmap, abc). `synth -booth` is the shortcut. — [booth docs](https://yosyshq.readthedocs.io/projects/yosys/en/0.40/cmd/booth.html); [booth.cc](https://git.libre-chip.org/mirrors/yosys/src/branch/emil/bufnorm-notes/passes/techmap/booth.cc)
- **ABC.** ABC operates on AIGs after word-level structure is gone, so any carry-save fusion has to happen before (yosys alumacc/maccmap/booth) or be rediscovered structurally. (Inference from yosys flow order; no source found on ABC doing CSA re-extraction.)

### Inferences
- **Effect on characterization.** Chains that yosys will merge into one `$macc` (a*b+c, a+b+c+d) will measure well below the sum of their parts. Chains split by logic ops, muxes, truncation or registers will not merge. Verma & Ienne show this "scattered logic" case is exactly where simpler extraction fails. A characterization scheme should therefore key on the *fused* pattern that the downstream engine actually forms, not just on operator adjacency.
- **Practical rule for an open flow.** Run characterization with the same yosys script as production, including whether `booth` and `alumacc` run. Otherwise measured chain gains will not show up in the real flow. Recent yosys versions may differ in `maccmap` handling (`$macc_v2`), so pin the version.
- **Bounds on fusion gains.** Expected gains from fusion are significant: on the order of tens of percent delay for add chains and mul+add, which is consistent with the −46% best case. They are bounded by how much carry propagation is removed. Logic-heavy chains gain from ABC restructuring instead, which is where ISDC's register reduction mostly comes from.

### Gaps
- I found no published measurement of yosys `alumacc`/`maccmap` fused versus unfused delay or area on sky130 or asap7. This would need an in-house experiment.
- I could not confirm whether yosys `maccmap` builds a Wallace/Dadda-style tree or an adder chain, or whether it uses arrival times. The docs page does not say. Check `passes/techmap/maccmap.cc`.
- Zimmermann & Tran's quantitative results are not retrieved.

## 5. Caching synthesized fragments by structural hash or canonical form

### Takeaway
At the logic level, caching by canonical form is standard. ABC's "lazy man's synthesis" stores the best AIG structures keyed by the NPN class of each cut function, and exact-synthesis databases do the same. At the HLS level, ISDC's open implementation does not cache, and I found no published HLS work that memoizes subgraph timing by structural hash. The closest precedents are chained-operator timing tables in 1990s HLS libraries, and learned (GNN) predictors, which amortize characterization into a model instead.

### Cited findings
- **Lazy man's synthesis** (Mishchenko et al., IWLS 2012) learns from several synthesis tools' outputs to build a library of AIG structures. Cut functions are hashed by canonical (NPN) class and looked up instead of re-synthesized. It improves delay after LUT mapping for 4- and 6-input LUTs. Earlier work cached decomposable functions of up to 16 inputs to speed up FPGA mapping. — [IWLS'12 LMS](https://people.eecs.berkeley.edu/~alanmi/publications/2012/iwls12_lms.pdf)
- **NPN-keyed exact-synthesis databases.** NPN classification cuts the number of functions that must be synthesized and stored. A cut-based mapper matches each cut against a database of exact-synthesis structures. Exact delay synthesis (ICCAD 2017) found that heuristics miss minimum delay for more than 40% of 4-input functions. — [Versatile mapping, ASP-DAC'22](https://cfaed.tu-dresden.de/files/Images/people/chair-pd/Papers/ASP_DAC22.pdf); [ICCAD'17](https://si2.epfl.ch/demichel/publications/archive/2017/2017_iccad.pdf)
- **Chained-operation timing tables.** HLS libraries in which "chained timing information" gives the total delay of serially connected operations, used by the scheduler to decide what fits in a cycle. — [US 6,026,219 "Behavioral synthesis links to logic synthesis"](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/6026219) (snippet)
- **ISDC has no cache.** It re-synthesizes every extracted subgraph in every iteration. The `Synthesizer` API returns only a delay, and I found no cache in `xls/fdo`. — [xls/fdo](https://github.com/google/xls/tree/main/xls/fdo)

### Inferences
- A practical design for a Zuspec-level characterization cache, inferred and not from a source:
  - **Key:** a canonical form of the *word-level* subgraph: operator kinds, bit widths, signedness, constant operands, internal edge topology, and which boundary pins are registered. Canonicalize commutative operand order. Add the synthesis context: engine and script version, PDK/corner, clock target, and driver and load cell (the same parameters ISDC passes).
  - **Value:** the per-output worst arrival, ideally per bit, and the area.
  - Word-level keys hit far more often across designs than NPN cut keys would, because the repeated unit in HLS is "add16→add16→cmp" rather than a 6-input function.
- ISDC's monotone-min update composes naturally with a cache. A cached measurement is just another upper bound on D[u][v].
- Pattern mining is a natural extension, but I found no source doing it for HLS timing: count frequent subgraph patterns across a corpus and pre-characterize the top-N, like a macro library. The 1997 chained-component library is the nearest analogue.

### Gaps
- I found no 2015–2026 paper on HLS-level subgraph timing caching or pattern-mined characterization libraries for ASIC. This looks like an open niche, or it is published under terms I did not search.
- I did not examine Catapult or Stratus internal characterization caches. No public documentation was found.
