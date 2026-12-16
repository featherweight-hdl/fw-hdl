# HLS tool delay/area models for operators and operator chains (prior art)

Scope: how production and academic HLS tools estimate the delay and area of datapath operators and of chains of operators within one register-to-register cycle, for scheduling, chaining and pipelining. Researched 2026-12-15. XLS and Bambu facts come from their GitHub `main` branches as of that date, read directly from source. Vendor tools (AMD, Siemens, Cadence) are documented only at marketing or user-guide level, so the notes on them are thinner.

---

## 1. Google XLS: delay model, area model, chaining and synthesis feedback

### Takeaway
XLS characterizes each IR op **alone**, register to register, with Yosys+ABC and OpenSTA (OpenROAD's build) on sky130, asap7 and nangate45. It fits per-op closed-form regressions in bitwidth and operand count, stored as textproto. A chain's delay is the **plain sum** of op delays along the critical path. The docs list the known biases: no cross-op logic merging (pessimistic) and single-flop load with no wires (optimistic). XLS is the only tool found with a real downstream feedback loop: the "FDO" iterative SDC scheduler re-synthesizes extracted multi-op paths/cones with Yosys+STA and replaces the summed estimate with the measured pairwise delay.

### Cited Findings
- **Characterization method (original doc):** for each op, sweep bitwidths (e.g. {2,4,8,...,2048}). At each width find the highest frequency that closes timing, in 100 MHz steps, subtract clock uncertainty, and tabulate. Single process corner and voltage. The sweep deliberately pushes the synthesis tool to its "failure to close" point, where it uses aggressive techniques. — [XLS delay_estimation doc](https://google.github.io/xls/delay_estimation/)
- **Original model form:** delay = `a*bitwidth + b*log2(bitwidth) + c`. The linear term models ripple structures, the log term trees (adder trees, selector fan-out), the constant term bitwise ops. Ops with extra delay-relevant parameters get more terms, e.g. kOneHotSelect adds `(# cases)` and `log2(# cases)` terms. `delay_model_visualizer` plots the fits against the measured points. — [XLS delay_estimation doc](https://google.github.io/xls/delay_estimation/)
- **Current characterization tooling:** `xls/estimators/run_op_characterization.py` "runs timing characterization to generate XLS delay models using Yosys and OpenSTA". With `--openroad_path` it uses OpenROAD-flow-scripts and a hardcoded PDK set: **sky130, asap7, nangate45**. The sweep range is `--min_ps=100 --max_ps=10000` per PDK. `kIdentity` is always characterized. `op_module_generator.py` wraps each op in a module with `clk`, so input and output are flopped. — [run_op_characterization.py](https://github.com/google/xls/blob/main/xls/estimators/run_op_characterization.py), [op_module_generator.py](https://github.com/google/xls/blob/main/xls/estimators/op_module_generator.py)
- **Synthesis recipe used for characterization:** Yosys `synth` → `dfflibmap` → `abc -D <period_ps>` with the script `+strash;fraig;scorr;retime,<D>;strash;dch,-f;map,-M,1,<D>;topo;stime;buffer;topo;stime;minsize;stime;upsize;stime;dnsize;stime`. Then OpenSTA: `create_clock -period`, input/output delay = 0.001 × period, `report_clock_min_period`, `report_worst_slack -max`. Area and sequential area come from Yosys stats. — [yosys_synthesis_service.cc](https://github.com/google/xls/blob/main/xls/synthesis/yosys/yosys_synthesis_service.cc)
- **Grid axes (samples.textproto):** each sample gives `result_width` and `operand_widths`, plus operand count and element count for array ops. For example, kAdd is sampled at widths 6, 8, 10, 12, 16, 20, 24, 32, 40, 64, 128, 256. Mul has separate sample sets, including an `OPERANDS_IDENTICAL` (squaring) specialization. — [delay_model/samples.textproto](https://github.com/google/xls/blob/main/xls/estimators/delay_model/samples.textproto)
- **Model schema (`estimator_model.proto`, package `xls.estimator_model`; one schema covers `DELAY_METRIC` and `AREA_METRIC`):** the estimator kinds are:
  - `fixed`
  - `alias_op` (e.g. kSub aliases kAdd)
  - `RegressionEstimator`: `P0 + Σ Pi·x + Pi'·log2(x)` over factors `RESULT_BIT_COUNT`, `OPERAND_BIT_COUNT`, `OPERAND_COUNT`, `OPERAND_ELEMENT_COUNT`, `OPERAND_ELEMENT_BIT_COUNT`, or nested `EstimatorExpression`s built with ADD/DIVIDE/MAX/MIN/MULTIPLY/POWER/SUB
  - `BoundingBoxEstimator`: first-match lookup in the data points (order-sensitive, a known TODO)
  - `LogicalEffortEstimator` (`tau_in_ps`), for simple logic ops
  - `AreaRegressionEstimator`: adds `x²` and `x·log x` terms
  - per-op `Specialization`s `OPERANDS_IDENTICAL` and `HAS_LITERAL_OPERAND`

  A regression fit must pass K-fold cross-validation (`num_cross_validation_folds` default 5, `max_data_point_error`, `max_fold_geomean_error`). The textprotos per PDK are `models/{asap7,sky130,unit}.textproto`, with precomputed `CompiledEstimatorModel` fits in `computed_estimators/` so that C++ needs no scipy. — [estimator_model.proto](https://github.com/google/xls/blob/main/xls/estimators/estimator_model.proto), [computed_estimators/README.md](https://github.com/google/xls/blob/main/xls/estimators/delay_model/models/computed_estimators/README.md)
- **Published fit error (model vs. its own characterization points, asap7):**

  | op | max % error | mean abs % error | RMSE |
  |---|---|---|---|
  | kAdd | 23.45 | 5.6 | 13.9 ps |
  | kUMul | 43.8 | 10.3 | 75.5 ps |
  | kSMul | 45.9 | 9.5 | 60.0 ps |
  | kOneHot | 36.7 | 9.5 | 18.6 ps |

  The bias is mostly slightly negative. These figures measure **regression fit** quality only, not accuracy on chains or in real designs. — [asap7_delay_model_stats.csv](https://github.com/google/xls/blob/main/xls/estimators/testdata/asap7_delay_model_stats.csv)
- **Area model:** a separate `xls/estimators/area_model/` with `asap7.textproto` and `sky130.textproto`, using the same proto (area_regression estimators keyed by result or operand bit count, with an OPERANDS_IDENTICAL specialization for mul). — [area_model/op_models.textproto](https://github.com/google/xls/blob/main/xls/estimators/area_model/op_models.textproto)
- **Chaining:** ops are packed into cycles atomically (an add is never split across cycles). `benchmark_main` reports the critical path as a list of nodes with incremental delays, e.g. "8351ps over 43 entries", summing per-node estimates. — [XLS delay_estimation doc](https://google.github.io/xls/delay_estimation/)
- **Documented pessimism:** sweep granularity; and "K-map style" logic reduction with adjacent ops is not modeled ("something … that mapped to an AOI21 cell would be the sum of (and+or+invert) delays").
- **Documented optimism:** each op's output is loaded by a single capture flop during characterization, so fan-out between ops is unmodeled. Wire delay, load, congestion and length are not estimated. Fan-out *within* an op (e.g. a 128-bit select) is captured. The docs propose characterizing with about 4 flops of load and capping IR fan-out at 4. — [docs_src/delay_estimation.md](https://github.com/google/xls/blob/main/docs_src/delay_estimation.md)
- **Margin knobs:** `clock_margin_percent` shrinks the effective period, e.g. 800 ps with 20% gives 640 ps. `period_relaxation_percent` relaxes the minimum feasible period. The scheduler is SDC-based (Zhang/Cornell ICCAD'13 formulation). — [docs_src/scheduling.md](https://github.com/google/xls/blob/main/docs_src/scheduling.md)
- **Feedback loop (FDO, `xls/fdo/`):** "the iterative SDC scheduler will refine the delay estimations through low-level feedbacks, e.g., from OpenROAD, and improve the scheduling results iteratively."
  - The `DelayManager` keeps an **all-pairs node-to-node critical-path delay map** and lets measured path delays overwrite pairs. Related pairs are recomputed by propagating in topological and reverse topological order, O(n²) and not optimal like Floyd–Warshall.
  - `node_cut.h` enumerates "maximum cuts" per node within each pipeline stage, with leaves at PIs or pipeline registers.
  - Scheduling options: `use_fdo`, `fdo_iteration_number` (default 5), `fdo_delay_driven_path_number` (default 1), `fdo_fanout_driven_path_number` (default 0), `fdo_refinement_stochastic_ratio` (default 1.0), `fdo_path_evaluate_strategy` ∈ {PATH, CONE, WINDOW} (default WINDOW), and `fdo_synthesizer_name` (default "yosys").

  — [iterative_sdc_scheduler.h](https://github.com/google/xls/blob/main/xls/fdo/iterative_sdc_scheduler.h), [delay_manager.h](https://github.com/google/xls/blob/main/xls/fdo/delay_manager.h), [node_cut.h](https://github.com/google/xls/blob/main/xls/fdo/node_cut.h), [scheduling_options.h](https://github.com/google/xls/blob/main/xls/scheduling/scheduling_options.h)

### Inferences
- XLS's static model is purely additive per op. FDO is the place where chained-op (multi-node) delays are measured as combined subgraphs, on demand per design, not pre-characterized as patterns. The PATH, CONE and WINDOW strategies define which multi-op subgraph is synthesized.
- Characterization at the "failure to close" point, with ABC `retime` and up/downsizing, gives per-op delays near the best achievable. Summing them assumes each op's input arrives at t=0 with all bits simultaneous, so bit-level overlap (e.g. ripple chains) is lost. This is a pessimism source the docs do not list explicitly.

### Gaps
- No published end-to-end accuracy numbers (estimated vs. post-synthesis delay of whole pipeline stages) were found for XLS, nor a paper on FDO. The authorship hint `TODO(hanchenye) 2023-08-14` dates it to about 2023.
- The exact current search (binary vs. stepped) inside the Yosys/STA characterization client was not confirmed. The 100 MHz step comes from the older doc.

---

## 2. AMD/Xilinx Vivado HLS / Vitis HLS (FPGA only)

### Takeaway
Vitis HLS uses per-device pre-characterized operator delays, summed along chains, against an effective period equal to the clock minus `clock_uncertainty` (default **27%**). Independent academic measurement shows large errors in its operator delay estimates when operations cluster into DSP or carry blocks.

### Cited Findings
- "The default clock uncertainty, when it is not specified, is 27% of the clock period." The default clock is 10 ns. "To calculate the clock period used for synthesis the tool subtracts the clock uncertainty from the clock period." The tool "estimates the timing of operations … but it cannot know the final component placement and net routing". The warning "Max operation delay (<op> 2.39ns) exceeds the effective [period]" is issued when a single op exceeds the effective period. — [UG1399 Specifying the Clock Frequency](https://docs.amd.com/r/en-US/ug1399-vitis-hls/Specifying-the-Clock-Frequency)
- The 27% default is the same in the Vivado and Vitis flow targets (`set_clock_uncertainty 27% | 27%`). — [UG1448 2022.2](https://docs.amd.com/r/2022.2-English/ug1448-hls-guidance/Timing-Critical-Path)
- `expression_balance` rearranges operator chains into balanced trees that "can shorten the chain … at the cost of extra hardware". — [UG1399 expression_balance](https://docs.amd.com/r/en-US/ug1399-vitis-hls/pragma-HLS-expression_balance)
- Commercial HLS tools "typically build simple additive delay models where each operation is pre-characterized in isolation and the overall delay is calculated additively". Technology mapping clusters operations into DSP or carry blocks, "invalidating the additive approach". Commercial tools use "hard-coded rules to infer mapping of operations onto DSP or carry blocks through subgraph matching", and these must be regenerated for each new FPGA architecture.
- Measured: for most microbenchmarks, Vivado HLS operation delay estimates had **more than 60% error**, with a maximum of **143%**. The GNN model (D-SAGE) cut most to under 60% (max 88%) and gave a **72% reduction in RMSE** vs. Vivado HLS delay estimation. Adder-cluster mapping (adjacent add/sub on one carry chain) and DSP48E2 pattern mapping were learned as patterns.

  — for both bullets above: Ustun, Deng, Pal, Li, Zhang, "Accurate Operation Delay Prediction for FPGA HLS Using Graph Neural Networks", ICCAD 2020 — [PDF](https://www.csl.cornell.edu/~zhiruz/pdfs/dsp-gnn-iccad2020.pdf)

### Inferences
- The 27% uncertainty is effectively a fudge margin covering routing and the inaccuracy of the additive model.

### Gaps
- AMD does not publicly document its operator characterization grid or file format, or how it adjusts chained delays (e.g. DSP-fused mul+add). I found no primary source on this.

---

## 3. Siemens Catapult and Cadence Stratus (ASIC + FPGA)

### Takeaway
Both vendors say they characterize operators by running real downstream logic synthesis on the target library: Stratus with embedded Genus, Catapult with on-the-fly characterization through physically aware synthesis. Neither publicly documents its chaining model or whether it characterizes multi-operator patterns.

### Cited Findings
- Stratus "uses patented datapath optimization technology and the embedded Genus synthesis to build all datapath components, multiplexers, and registers in the specified technology library to get accurate timing and area models". It "exhaustively analyz[es] each path and schedul[es] operation[s] so they fit in the given clock period", and "the user can control how aggressively Stratus HLS packs these operations into each clock period". — [Cadence Stratus datasheet](https://www.cadence.com/en_US/home/resources/datasheets/stratus-high-level-synthesis-ds.html)
- Catapult's physical flow uses "downstream physically aware synthesis tools to build a complete area/performance tradeoff of every operator needed in your design" (on-the-fly characterization). This is quoted from a search-result snippet; the page now redirects. — [Siemens Catapult physical page](https://eda.sw.siemens.com/en-US/ic/catapult-high-level-synthesis/physical)
- Catapult markets "physically aware multi-VT area and performance optimization". — [Siemens Catapult HLS page](https://www.siemens.com/en-us/products/ic/catapult-high-level-synthesis/hls/)
- Older academic work on "built-in chaining" components (e.g. multiplier-adders) found them denser, lower power and faster than externally chaining separate components ("external chaining will never be as efficient as internal chaining"). — [TU Dortmund ASP-DAC 1997](https://ls12-www.cs.tu-dortmund.de/daes/media/documents/publications/downloads/1997-asp-dac.pdf)

### Inferences
- "Patented datapath optimization technology" in Stratus probably means datapath merging (e.g. carry-save) before characterization, but this is not confirmed by any primary source found.

### Gaps
- No public primary source was found for:
  - Catapult's library builder grid or format
  - Stratus's chaining arithmetic
  - whether either tool characterizes multi-op patterns (MAC, add trees, carry-save merges) as units

  The user guides sit behind vendor support portals.

---

## 4. Bambu / PandA (Politecnico di Milano): Eucalyptus, XML component libraries (FPGA + ASIC)

### Takeaway
The Eucalyptus tool synthesizes each library component (operation × bitwidth template) with the real backend: Vivado, Quartus, etc., or Yosys+OpenROAD for asap7 and nangate45. It records `execution_time`, area and power, and `stage_period`/`cycles` for pipelined variants, in per-device XML. The scheduler chains ops additively, then applies corrections. The characterized time includes setup/hold, which is subtracted. Bambu adds "connection time" terms for fan-out, DSP outputs, carry outputs and muxes. It also has fused **ternary add** units (3-input add/sub) characterized as single cells.

### Cited Findings
- Adding a device means: write a seed XML (vendor, family, LUT size, DSP x/y sizes, BRAM sizes); then run `characterize_device.sh`, which launches Eucalyptus to run "multiple logic synthesis and implementation runs" (can take more than a day); Eucalyptus generates the device XML. — [bambu101 new_device_support README](https://github.com/ferrandi/PandA-bambu/blob/main/documentation/bambu101/new_device_support/README.md)
- XML format, FPGA example (Kintex UltraScale xcku060). A cell `ternary_add_node_FU_0_16_16_16` carries:
  - `area`, `REGISTERS`, `SLICE_LUTS` and `SLICE` attributes
  - `template parameter="0 16 16 16"`
  - a `characterizing_constant_value` (0x5555…)
  - a timestamp
  - `<operation operation_name="ternary_add_node" … execution_time="1.064"/>`

  Pipelined mul variants carry `pipe_parameters`, `cycles`, `initiation_time` and `stage_period`. — [xcku060-3ffva1156.xml](https://github.com/ferrandi/PandA-bambu/blob/main/documentation/bambu101/new_device_support/xcku060-3ffva1156.xml)
- ASIC libraries: `etc/libtech/asic/asap7-{BC,TC,WC}.xml` and `nangate45.xml`, family `Generic-yosysOpenROAD`. They include ORFS variables (`PLACE_DENSITY=0.60`, `CORE_UTILIZATION=10`). The asap7-TC example `ui_add_node_FU_32_32_32` has AREA 96.07, POWER 0.0339 and execution_time 0.280 (timestamp 2026-04-14). Some ternary-add cells keep a stale 2021 timestamp and placeholder area (5598), so the library mixes recharacterized and legacy entries. — [asap7-TC.xml](https://github.com/ferrandi/PandA-bambu/blob/main/etc/libtech/asic/asap7-TC.xml)
- Bambu also lists ASAP7 (BC/TC/WC) and Nangate45 as OpenROAD targets. — [PandA target page](https://panda.deib.polimi.it/?p=1061)
- Chaining correction terms in `AllocationInformation`:
  - `get_correction_time()` starts from `get_setup_hold_time()`, i.e. the characterized register-to-register time minus the flop overhead, with memory-specific corrections.
  - `GetConnectionTime(op1, op2)` adds:
    - a fan-out correction `fanout_coefficient × setup_hold × fanout` (for sign extension), clamped between `connection_offset` and `1.1×(connection_offset+setup_hold)`
    - `output_DSP_connection_time` if op1 is on a DSP
    - `output_carry_connection_time` when op1 is an add, sub, ternary add, compare or gep feeding a non-zero-delay op
    - mux delays (`estimate_muxNto1_delay(prec, n_ins)`)
    - finally `max(connection_time, connection_offset)`
  - Global coefficients: `time_multiplier`, `setup_multiplier`, `mux_time_multiplier`, `DSPs_margin`, `DSPs_margin_stage`, `controller_delay_multiplier`.
  - `CanBeChained(a, b)` gates chaining.

  — [allocation_information.hpp](https://github.com/ferrandi/PandA-bambu/blob/main/src/HLS/module_allocation/allocation_information.hpp), [allocation_information.cpp](https://github.com/ferrandi/PandA-bambu/blob/main/src/HLS/module_allocation/allocation_information.cpp)
- Eucalyptus is "the characterization tool of the PandA framework … used to analyze and populate technology-library information". — [eucalyptus.doc](https://github.com/ferrandi/PandA-bambu/blob/main/src/eucalyptus.doc)

### Inferences
- Bambu's chained-delay model is additive with empirically tuned per-edge connection penalties: one for an edge leaving a carry chain, one for an edge leaving a DSP, one for fan-out. The ternary-add cell is a characterized two-op pattern, add+add fused into one carry-save/3-input adder.

### Gaps
- I found no published accuracy figures for Bambu's estimated vs. post-route timing, and no documentation of how the correction coefficients were calibrated.

---

## 5. LegUp, CIRCT/Calyx, Dynamatic

### Takeaway
All three use per-operator pre-characterized delays summed along combinational paths. CIRCT formalizes this with `incomingDelay`/`outgoingDelay` per operator type. Dynamatic's newer MapBuf work replaces the per-component delays with joint technology mapping, on FPGA.

### Cited Findings
- **LegUp:** the scheduler "will schedule operators into clock cycles using delay estimates for each operator, such that the specified clock period is honored" (`CLOCK_PERIOD`). `set_operation_latency` overrides an operation's cycle count. — [LegUp 9.1 Constraints Manual](https://media-content.s3.amazonaws.com/FPGA/HLS-EAP/docs/legup-9.1-docs/constraintsmanual.html)
- **LegUp**, DATE 2015: de-pipelining and multicycle path constraints generated after scheduling. — [DATE 2015 Multicycle slides](https://cs.stanford.edu/people/shadjis/DATE_2015_Multicycle_Slides.pdf)
- **CIRCT** `ChainingProblem` "models the accumulation of physical propagation delays on combinational paths along SSA dependences. Each operator type is annotated with estimated values for incoming and outgoing delays":
  - `incomingDelay` is the time from inputs to outputs, or to the first internal register
  - `outgoingDelay` is the time from the last internal register, or from the inputs, to the outputs
  - a combinational operator has incoming = outgoing
  - the solution gives each operation a `startTimeInCycle` in continuous units

  `ChainingCyclicProblem` excludes delays along inter-iteration dependences. The simplex scheduler solves ChainingProblem optimally. Operator types are plain `StringAttr`s, and CIRCT has no built-in characterization; delays are supplied by the client. — [Problems.h](https://github.com/llvm/circt/blob/main/include/circt/Scheduling/Problems.h), [CIRCT Scheduling docs](https://circt.llvm.org/docs/Scheduling/)
- **Dynamatic** (EPFL): earlier buffer-placement algorithms "precharacterize the combinational delays of each elastic component". MapBuf (Wang, Rizzi, Josipović, ICCAD 2023) "considers technology mapping and logic synthesis in its timing constraints" in a Gurobi MILP. The MILP selects cuts, places buffers and handles timing jointly; MapBuf-Lite is a faster heuristic. — [MapBuf docs](https://mapbuf.readthedocs.io/en/latest/introduction.html), [Dynamatic MapBuf dev guide](https://epfl-lap.github.io/dynamatic/DeveloperGuide/DynamaticFeaturesAndOptimizations/Buffering/MapBuf/MapBuf.html)
- Per a search summary of the MADBuf project page (not opened directly), per-component precharacterization "isolates components from their loads and drivers", which blocks LUT clustering across component boundaries. The mispredictions can reach about **two logic levels** in high-speed FPGA designs. — [MapBuf GitHub](https://www.github.com/Nozidoali/MapBuf)

### Gaps
- No source was retrieved for LegUp's characterization grid or for Dynamatic's timing-model file format (per-port and per-bitwidth delays). Calyx itself has no physical delay model beyond static latencies, according to the CIRCT docs above.

---

## 6. Pattern-level and bit-level chaining models (academic)

### Takeaway
Several academic lines go beyond summing per-op delays:
- mapping-aware scheduling, which runs cut enumeration on the CDFG (FPGA)
- bit-level chaining and operation fragmentation (ASIC-oriented, UCM Madrid)
- carry-save data-flow transformations that merge add chains (EPFL)
- learned pattern recognition for DSP and carry-chain clusters (FPGA)

### Cited Findings
- **MAPS** (Tan, Dai, Gupta, Zhang, FPGA'15): additive models are "often too pessimistic for logic-operation-intensive applications where a large logic network [maps] to only a few levels of LUTs". MAPS jointly performs K-feasible cut enumeration, at word level with bit-level dependence analysis, together with SDC scheduling. It reduces latency by up to 60% vs. a commercial HLS tool, and FFs by up to 78% and LUTs by up to 40%, while meeting timing. — [MAPS PDF](https://www.csl.cornell.edu/~zhiruz/pdfs/maps-fpga2015.pdf)
- **D-SAGE GNN** (ICCAD'20): learns DSP-mapping and adder-cluster patterns, giving 72% lower RMSE than Vivado HLS (see §2). — [PDF](https://www.csl.cornell.edu/~zhiruz/pdfs/dsp-gnn-iccad2020.pdf)
- **Bit-level chaining / fragmentation** (Ruiz-Sautua, Molina, Mendías, Hermida, DATE'05): rewrites the specification so operations are split into fragments that run over non-consecutive cycles, with several data-dependent fragments in the same cycle. Reported about 60% faster circuits on average with slight area increase. — [arXiv 0710.4801](https://arxiv.org/abs/0710.4801)
- **Carry-save data-flow transformations** (Verma, Brisk, Ienne, TCAD 2008; Verma & Ienne, ICCAD 2004): maximize carry-save use across add chains interleaved with logic ops, so a chain pays one carry-propagate delay. — [ICCAD04 PDF](https://www.epfl.ch/labs/lap/wp-content/uploads/2018/05/VermaNov04_ImprovedUseOfTheCarrySaveRepresentationForTheSynthesisOfComplexArithmeticCircuits_ICCAD04.pdf), [TCAD08 PDF](https://www.epfl.ch/labs/lap/wp-content/uploads/2018/05/VermaOct08_DataFlowTransformationsToMaximiseTheUseOfCarrySaveReresentationInArithmeticCircuits_TCAD.pdf)
- **CSA timing with per-input-position delays** (DAC 2002, author list not checked): "optimal-timing CSA module generation … under a general CSA timing model". — [DAC'02 PDF](https://www.cs.york.ac.uk/rts/docs/SIGDA-Compendium-1994-2004/papers/2002/dac02/pdffiles/14_3.pdf)
- **Multispeculative additive trees** (Del Barrio et al., DATE 2013): carry-prediction units in add trees, with 24% and 38% average execution-time gains for log and linear adders at about 1.5–2% area. This is speculative, variable latency, so marginal relevance. — [DATE'13 PDF](https://past.date-conference.com/proceedings-archive/2013/PDFFILES/03.3_3.PDF)

### Inferences
- No tool found pre-characterizes a library of multi-op **patterns** on a grid (e.g. mul+add, add-chain length × width), except Bambu's ternary_add cell, vendor DSP mapping rules (FPGA) and the learned patterns. The common approaches are:
  - per-op characterization plus additive chaining plus margin (Vitis 27%, XLS clock_margin_percent, Bambu connection_offset)
  - measuring actual subgraphs on demand (XLS FDO)

### Gaps
- I found no published ASIC study comparing summed per-op delay against synthesized chain delay for HLS operator chains. XLS's docs flag the issue (AOI21 example) but give no numbers.
