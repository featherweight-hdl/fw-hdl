# Learned QoR models: predicting post-synthesis timing and area from pre-synthesis representations

Scope: ML and learned-model approaches, 2018-2026, at operator, subgraph and design level. The emphasis is on what transfers to a small team building a learned delay/area estimator for register-to-register datapath subgraphs on yosys+ABC with sky130hd/asap7, using a few thousand synthesis runs. The FPGA-only results are marked **[FPGA]**. All error numbers are the authors' own, on their own benchmarks. None was independently reproduced.

## 1. Operator/subgraph-level learned delay models (Ustun et al. and successors); which features matter

### Takeaway
The canonical operator-level work (Ustun et al., ICCAD 2020, D-SAGE) is FPGA-only. It shows two things. First, per-op additive delay models fail because of how ops are mapped *together* (DSP packing, carry chains, pre/post-adders). Second, a GNN over the dataflow graph does much better. Its features are minimal: op type plus bitwidth per node, with direction-aware neighbour aggregation. It trains on small synthetic microbenchmarks (about 20 ops each) and generalizes to real designs. The ASIC analogue at path level is SNS (ISCA 2022). It also trains on sampled/synthetic paths, not whole designs.

### Cited Findings
- **Ustun, Deng, Pal, Li, Zhang, "Accurate Operation Delay Prediction for FPGA HLS Using Graph Neural Networks", ICCAD 2020.** [FPGA]
  - Motivation: HLS tools use additive delay models built from per-op pre-characterization. These are inaccurate because they miss post-implementation mapping and optimization, such as ops packed into DSPs or carry chains — [paper PDF](https://www.csl.cornell.edu/~zhiruz/pdfs/dsp-gnn-iccad2020.pdf); [ML-for-EDA survey](https://arxiv.org/pdf/2102.03357)
  - Training data: randomly generated combinational C microbenchmarks. Each has 20 ops, 4-8 of them multiplications, and 8-12 inputs. Labels come from matching DFG ops to netlist objects after Vivado HLS and implementation: node labels (LUT/DSP/carry), edge labels (clustered into the same DSP) — [ICCAD'20 slides](https://www.csl.cornell.edu/~eu49/documents/ecenur_ustun_iccad2020.pdf)
  - Representation and features: the HLS IR dataflow graph as an adjacency matrix. Node features are **operation type and bitwidth** only — [slides](https://www.csl.cornell.edu/~eu49/documents/ecenur_ustun_iccad2020.pdf)
  - Model: D-SAGE, a GraphSAGE extended to directed graphs with separate predecessor and successor aggregators/MLPs, so it can tell a pre-adder from a post-adder. Reported 17.3% better accuracy and 1.7x faster convergence than plain GraphSAGE — [slides](https://www.csl.cornell.edu/~eu49/documents/ecenur_ustun_iccad2020.pdf)
  - Results: on microbenchmarks, delay RMSE fell from 3.97 (Vivado HLS) to 1.12, a 72% improvement. Datapath-delay RRSE was 2.56 for HLS, 0.41 for QuickEst, 0.35 for HLS+D-SAGE and 0.28 for QuickEst+D-SAGE. Trained on microbenchmarks and tested on MachSuite (fir, fft, gemm, md, spmv, stencil) at 250 MHz, F1 scores were: DSP mapping 0.43 to 0.63, DSP clustering 0.35 to 0.59, and carry-chain classification 0.23 to 0.72 (in-distribution) — [slides](https://www.csl.cornell.edu/~eu49/documents/ecenur_ustun_iccad2020.pdf)
- **SNS, Xu, Kjellqvist, Wills, "SNS's not a Synthesizer", ISCA 2022 (ASIC).** SNS turns RTL into a graph and samples circuit paths. A Transformer ("Circuitformer") predicts the area, power and timing of each path. An aggregation MLP combines path predictions into design-level numbers — [paper](https://users.cs.duke.edu/~lkw34/papers/xu-sns-isca2022.pdf); [code](https://github.com/Entropy-xcy/sns)
  - Data: 41 open-source or re-implemented designs, synthesized with Synopsys DC on FreePDK 15nm, with a 50/50 train/test split. Designs from the same parameterizable base are never split across train and test. About 20 training designs yield too few unique paths, so they **synthesized 4000+ artificial paths** using a Markov chain (a transition matrix over adjacent vertex types) and SeqGAN — [paper](https://users.cs.duke.edu/~lkw34/papers/xu-sns-isca2022.pdf)
  - Accuracy: mean RRSE of 0.4998 across area, power and timing. Speed is 2-3 orders of magnitude faster than DC. Timing RRSE was 0.83 with 30% of designs used for training, against D-SAGE's 0.82, and 0.68 with 50% — [paper](https://users.cs.duke.edu/~lkw34/papers/xu-sns-isca2022.pdf)
  - Later critique from the same group: SNS v1 timing MAPE was 61.46% on their v2 test set — [SNS v2](https://users.cs.duke.edu/~lkw34/papers/xu-snsv2-micro2023.pdf)
- **Non-learned baseline, Google XLS.** XLS fits delay per op as a·bitwidth + b·log2(bitwidth) + c, because some ops scale linearly with width and others logarithmically. This is a regression-characterized library, not ML — [XLS delay estimation](https://google.github.io/xls/delay_estimation)

### Inferences
- The strongest feature signal is **op type × bitwidth**, plus **directed local context**: which op feeds which, and whether the consumer is an adder that may fuse with a multiplier. On ASIC with yosys/ABC the "mapping pattern" effect shows up differently than on FPGA. There are no DSPs, but `alumacc`/`booth`/`wreduce` and ABC restructuring blur op boundaries. So chain-level context is still the reason per-op additive delay fails.
- D-SAGE's recipe carries over well to a few-thousand-run budget: random small DFG microbenchmarks, labels from synthesis, and generalization to real designs. SNS's recipe is similar: sample paths and generate synthetic paths when real designs are scarce.
- For reg-to-reg datapath subgraphs on ASIC, a sensible baseline is per-op analytic curves (the XLS form) plus a learned correction on chain context, tried before a full GNN.

### Gaps
- I found no published *ASIC* operator-level learned delay model (op type × bitwidth × neighbours) evaluated on open PDKs. The closest are XLS's fitted curves (not ML) and path-level SNS.
- I could not get full D-SAGE dataset counts (number of microbenchmarks) from the slides. The paper PDF was not text-extracted.
- I did not find successors that directly extend D-SAGE to ASIC.

## 2. Design-level QoR predictors from HLS/IR (GNN-DSE, IronMan, Pyramid, HL-Pow/PowerGear, post-implementation bridging, LLMs)

### Takeaway
Nearly all HLS-level learned QoR work is **FPGA-only**: Vivado/Vitis, LUT/FF/DSP/BRAM, post-route timing. Typical self-reported errors are below 10% on resources/latency and 3-9% on power. The useful lessons are about representation: CDFG plus pragma nodes, hierarchical graphs and HLS report features. Most of these works also predict post-HLS rather than post-implementation labels. The LLM-based predictors (2024-2025) target Verilog-to-ASIC area/delay with yosys-style labels, which is closer to this use case. Their accuracy is reported as the fraction of designs within X% error.

### Cited Findings
- **Dai et al., "Fast and Accurate Estimation of QoR in HLS with ML", FCCM 2018** [FPGA]. Uses 87 features from HLS reports; linear regression, ANN and gradient-boosted trees predict post-implementation resources and timing. The HLS baseline errors it improves on are 125% for LUT and 98% for FF. The dataset was released — [paper](https://www.csl.cornell.edu/~zhiruz/pdfs/hls-qor-fccm2018.pdf); [IEEE](https://ieeexplore.ieee.org/document/8457644)
- **Pyramid, Makrani et al., FPL 2019** [FPGA]. Uses HLS-report features with a stacking ensemble. Labels come from Minerva, which searches for optimal tool settings and Fmax. On 90 benchmarks, raw HLS errors were about 88-112% for resources and 17-28% for timing. Pyramid claims over 95% accuracy. Single models in the ensemble had errors of about 23% (linear), 14% (ANN), 19% (SVM) and 15% (random forest) — [arXiv](https://ar5iv.labs.arxiv.org/html/1907.12952); [slides](https://fpl2019.bsc.es/sites/default/files/uploaded/A55.FPL2019-slides-Pyramid.pdf)
- **IronMan (Wu et al., 2021; IronMan-Pro TCAD'22)** [FPGA]. Combines a GNN performance predictor over the DFG, RL-based resource-allocation DSE and a code transformer. The predictor reduces HLS tool error by 10.9x on resources and 5.7x on timing — [arXiv](https://ar5iv.labs.arxiv.org/html/2102.08138); [code](https://github.com/lydiawunan/IronMan)
- **GNN-DSE / HARP / HLSyn (UCLA, 2022-2023)** [FPGA]. HLSyn has 42 kernels and over 42,000 labeled pragma configurations. HARP adds hierarchical auxiliary nodes and a separate pragma transformer. Critics note that GNN-DSE predicts *post-HLS* metrics, which can diverge from post-route results — [HLSyn](https://par.nsf.gov/biblio/10539434); [Gao et al.](https://arxiv.org/pdf/2401.08696)
- **Gao, Zhao, Lin, Guo, "Hierarchical Source-to-Post-Route QoR Prediction in HLS with GNNs", DATE 2024** [FPGA]. Hierarchical CDFG GNN with pragma effects. Under 10% error across post-route QoR metrics and 6.91% ADRS in DSE — [arXiv](https://arxiv.org/abs/2401.08696)
- **HL-Pow (2020) / PowerGear (DATE 2022, TCAD 2025)** [FPGA power]. HL-Pow reaches 4.67% error against on-board measurement, using per-op histogram features. PowerGear uses a heterogeneous edge-centric GNN that models interconnect between ops, with 3.60% error on total power and 8.81% on dynamic. Its authors argue HL-Pow's per-op features miss inter-op effects — [HL-Pow](https://arxiv.org/pdf/2009.00871); [PowerGear](https://past.date-conference.com/proceedings-archive/2022/html/0039.html)
- **LLM-based predictors (ASIC-style, Verilog input):**
  - MetRex (Abdelatty, Ma, Reda; arXiv 2411.03471, 2025): 25,868 Verilog designs labelled with post-synthesis area, delay and static power. SFT with chain-of-thought prompting predicts 17.4% more designs within 5% error than state-of-the-art regression models. The authors say results remain far from optimal on complex designs — [arXiv](https://arxiv.org/html/2411.03471v1)
  - RocketPPA (arXiv 2503.21971, 2025): LoRA-fine-tuned LLM regression. At a 10% error threshold it improves pass rate over MetRex by +13.6% (area), +9.4% (delay) and +14.7% (power) — [arXiv](https://www.arxiv.org/pdf/2503.21971)
  - VeriDistill (arXiv 2411.00843): a small decoder on LLM hidden states, regularized toward a GNN on LUT graphs, predicting area and delay from Verilog alone — [arXiv](https://arxiv.org/pdf/2411.00843v2.pdf)

### Inferences
- HLS-report-feature models (Dai, Pyramid) learn to *correct an existing estimator*. For this project, the equivalent is a residual model on top of an analytic or characterization-based estimate. That is cheap and data-efficient, and it works with tree ensembles (XGBoost/RF) on a few hundred to a few thousand samples.
- LLM predictors need tens of thousands of labelled designs (MetRex has about 26K). They report "fraction within X%" rather than MAPE, so they do not suit a few-thousand-run budget for fine-grained datapath delay.
- PowerGear's main point, that inter-op edges matter beyond per-op histograms, matches D-SAGE's. Chain context is the key signal in both.

### Gaps
- I could not retrieve exact HLSyn/HARP MAPE numbers. Published improvements are relative (for example, ProgSG reports up to 22% RMSE reduction).
- I found no HLS-IR-to-ASIC-QoR learned predictor on open PDKs.
- I did not verify MetRex's synthesis tool and PDK (likely yosys-based) from the full text.

## 3. RTL-level pre-synthesis ASIC estimators (SNS, SNS v2, MasterRTL, RTL-Timer, successors): accuracy and per-bit/per-path prediction

### Takeaway
The current ASIC state of the art, from the HKUST group (MasterRTL, then RTL-Timer, then RTL-Sequencer), lowers RTL to a **bit-level operator graph**. It runs a cheap pseudo-STA on that graph to get path features, then trains **tree models (XGBoost)** on per-endpoint (per-register-bit) arrival times. Design-level WNS/TNS is then aggregated from endpoints. Accuracy is R≈0.88-0.91 with 12-15% MAPE per endpoint or signal, and R=0.91-0.98 with 12-18% MAPE for design-level WNS/TNS. This comes from only 21-90 designs, because each design contributes thousands of endpoint labels. SNS v2 is the strongest evidence for cross-PDK transfer.

### Cited Findings
- **MasterRTL (Fang et al., ICCAD 2023; TCAD 2025 extension).** Converts HDL to a bit-level "simple operator graph" (SOG) of single-bit operators, which sits close to a netlist. On 90 designs it improves correlation over prior state of the art by 0.33 (TNS), 0.22 (WNS) and 0.15 (power). The journal version adds layout-stage prediction, **transfer across technology nodes and process corners**, and data augmentation by graph generation and LLM — [arXiv](https://arxiv.org/pdf/2311.08441); [TCAD](https://users.cs.duke.edu/~lkw34/papers/fang-presynthesis-tcad2024.pdf); code: github.com/fangwenji/MasterRTL
- **RTL-Timer (Fang, Liu, Zhang, Xie, DAC 2024)** — [arXiv HTML](https://arxiv.org/html/2403.18453v2); [code](https://github.com/hkust-zhiyao/RTL-Timer)
  - Representation: four bit-level graph variants (SOG, AIG, AIMG, XAG). Ensembling them beats any single one: bit-wise R of 0.88 against 0.75-0.85 for single variants.
  - Features: design-level (seq/comb/total cell counts, critical rank level), cone-level (number of driving registers) and path-level (pseudo-STA arrival time on the graph, logic levels, operator count, fanout, load cap, slew, with sum/avg/std statistics).
  - Models: XGBoost (100 trees, depth 45) as the main model, with MLP and Transformer variants. LambdaMART learning-to-rank for signal criticality. A GNN baseline adapted from layout-stage work did worse.
  - Data: **21 designs** (ITC'99, OpenCores, Chipyard, VexRiscv; 6K-510K gates), 10-fold cross-validation with disjoint designs. DC, Innovus, NanGate45 and PrimeTime.
  - Accuracy: per-bit endpoint arrival time R=0.88, MAPE 12%. Per-signal R=0.89, MAPE 15%, ranking coverage 80%. WNS R=0.91, MAPE 12%. TNS R=0.98, MAPE 18%. MasterRTL on the same data had WNS MAPE 15% and TNS MAPE 34%; the table was garbled, so this is my best reading.
  - Use case: predicted endpoint criticality drives `group_path` and `retime` in DC, improving TNS by up to 33.5% (average 9.9%) and WNS by up to 16.4% (average 3.1%).
- **SNS v2 (Xu, Sharma, Wang, Wills, MICRO 2023).** Decomposes designs into sampled subgraphs and uses a two-level hierarchical GNN (subgraph GNN plus circuit GNN, GCN layers). Training has three phases, like NLP: contrastive pre-training on unlabeled subgraphs, supervised fine-tuning and domain adaptation. Yosys converts RTL to the graph IR. Contrastive pairs come from **functionally equivalent rewrites**: 4096 sampled subgraphs, each with 5 equivalent variants, for 20,480 samples. Labels come from DC with SAED 90/32/14nm and fast/typical/slow corner and constraint configurations. Timing MAPE is 17.37% against SNS v1's 61.46%, with an average 411x speedup over DC — [paper](https://users.cs.duke.edu/~lkw34/papers/xu-snsv2-micro2023.pdf)
- **RTL-Sequencer (Guo, Fang, Li, Wu, Liu, Xie; DAC 2026, arXiv 2607.15830).** Linearizes logic cones by BFS and applies linear sequence models. It adds sequence shuffling, bidirectional modelling, differentiable modelling and a hybrid graph-sequence architecture, and claims significant gains over state-of-the-art baselines. No numbers were available from the abstract — [arXiv](https://arxiv.org/abs/2607.15830)

### Inferences
- **Per-bit/per-endpoint labelling** is the key data-efficiency trick. Each synthesis run yields many labelled endpoints, so 21 designs suffice for R≈0.9. For reg-to-reg datapath subgraphs, every output-register bit of each synthesized chain is a training sample, and per-bit arrival times can be read from OpenSTA on the yosys/ABC netlist. A few thousand runs then gives on the order of 10^5 or more labels.
- The **pseudo-STA on a bit-blasted graph** used as a feature is cheap with yosys: run `techmap`/`aigmap` without ABC and count levels, or use ABC's unit-delay `print_stats`. This is essentially a physics prior, with ML learning the residual. Tree models on such features beat GNNs in RTL-Timer, which favours a small team.
- Using functional-equivalence rewrites as augmentation (SNS v2) is directly doable with yosys/ABC by applying different `abc` scripts to the same subgraph.

### Gaps
- MasterRTL's absolute MAPEs and its exact cross-node transfer numbers are in the TCAD paper, which I did not text-extract.
- None of these works uses yosys+ABC labels with sky130/asap7. All use Synopsys DC with NanGate45, FreePDK15 or SAED. SNS v2 uses yosys only as a front end.
- RTL-Sequencer's accuracy numbers were not retrieved.

## 4. Active learning / multi-fidelity / transfer learning to reduce synthesis runs; cross-PDK transfer

### Takeaway
Cross-node transfer is the best-supported option. Yu & Zhou transferred an LSTM from 14nm to 7nm with 100 samples and reached 3.7% MAPE. SNS v2 domain-adapted from 32nm to 14nm and other corners using **one design's** labels and reached 21-27% timing MAPE. Active learning and multi-fidelity results are reported mostly for flow-recipe tuning or FPGA HLS DSE, not for estimator training.

### Cited Findings
- **Yu & Zhou, "Performance Estimation of Synthesis Flows cross Technologies using LSTMs and Transfer Learning" (arXiv 2018; MLCAD 2020).** Pre-trained on 14nm and fine-tuned with only **100 data points** on 7nm. Reached ≤3.7% MAPE over about 960,000 7nm test points. The predicted QoR is for synthesis flows/recipes, not design structure — [arXiv](https://ar5iv.labs.arxiv.org/html/1811.06017); [MLCAD'20](https://ycunxi.github.io/cunxiyu/papers/MLCAD2020.pdf)
- **SNS v2 domain adaptation (MICRO 2023).** Fine-tuned on 32nm-typical, then adapted to other nodes/corners with *exactly one design* (for example a RocketCore and its subgraphs). Timing MAPE was 17.37% at 32nm and 21-27% after transfer to 14nm, depending on whether Rocket, Boom or Boom+Hwacha was the adaptation set. The 90nm and 14nm data were used only for evaluation — [paper](https://users.cs.duke.edu/~lkw34/papers/xu-snsv2-micro2023.pdf)
- **MasterRTL TCAD extension** claims adaptation across technology nodes and process corners. I did not retrieve the numbers — [arXiv](https://arxiv.org/pdf/2311.08441)
- **Bulls-Eye (Chowdhury et al., 2022).** Few-shot fine-tuning of a base QoR model on a new design plus active learning to choose which synthesis recipes to run. Reports 2x-10x runtime improvement over prior ML approaches — [arXiv](https://www.arxiv.org/pdf/2204.02368)
- **Multi-fidelity, Sun et al., "Correlated Multi-objective Multi-fidelity Optimization for HLS Directives Design" (TODAES 2022)** [FPGA]. Treats HLS, synthesis and implementation as fidelities with increasing cost and uses a correlated multi-fidelity GP with deep kernels — [paper](https://www.cse.cuhk.edu.hk/~byu/papers/J63-TODAES2022-MultiFidelity.pdf)
- **Prospector (Mehrabi et al., DATE 2020)** [FPGA]. Bayesian optimization finds HLS DSE optima after evaluating under 1% of the space — [paper](https://www.date-conference.com/proceedings-archive/2020/pdf/0542.pdf)

### Inferences
- For sky130hd to asap7, the evidence suggests: train the bulk model on one PDK, then fine-tune or recalibrate on the second with on the order of 100 subgraph runs. Bit-level structural features (levels, fanout, op mix) are PDK-agnostic. The PDK mainly rescales delay per level and area per op.
- Multi-fidelity maps naturally onto the open flow: unit-delay ABC levels (cheap), then ABC with liberty mapping plus OpenSTA (medium), then OpenROAD post-place (expensive). A GP or residual model can co-train across these.
- Active learning (uncertainty sampling over the space of bitwidths and chain shapes) is plausible but has no direct precedent for estimator training in the sources found. Bulls-Eye applies it to recipe selection.

### Gaps
- I found no published cross-PDK transfer specifically between sky130 and asap7, or using open-flow labels.
- I found no study that measures learning-curve size (accuracy against number of synthesis runs) for operator or subgraph delay models.
- I could not confirm a DATE 2021 multi-fidelity HLS paper. The TODAES 2022 journal version is the confirmed citation.

## 5. Open datasets and tools usable as a starting point

### Takeaway
None of the open datasets directly provides reg-to-reg datapath subgraphs labelled with sky130/asap7 delay and area. OpenABC-D is the only large open-flow (yosys/ABC) dataset, but its labels are AIG node count and delay per synthesis recipe on 29 IPs. Code from RTL-Timer, MasterRTL and SNS is the most reusable for feature extraction.

### Cited Findings
- **OpenABC-D (NYU, 2021-22).** 870,000 AIGs from 1,500 synthesis runs (ABC recipes) on 29 open IPs. Labels are optimized node count and delay. PyTorch-Geometric-ready, with a GNN QoR baseline (NetV1) and three split strategies — [arXiv](https://arxiv.org/abs/2110.11292); [GitHub](https://www.github.com/NYU-MLDA/OpenABC); [Zenodo](https://zenodo.org/record/6399454)
- **HLSyn.** 42 kernels and over 42K labelled pragma configurations [FPGA, Vitis] — [NSF PAR](https://par.nsf.gov/biblio/10539434)
- **ForgeHLS (arXiv 2507.03255, 2025).** Large open HLS dataset [FPGA] — [arXiv](https://arxiv.org/pdf/2507.03255)
- **MetRex.** 25,868 Verilog designs labelled with post-synthesis area, delay and power — [arXiv](https://arxiv.org/html/2411.03471v1)
- **Dai et al. FCCM'18 dataset** [FPGA]: released with the paper — [IEEE](https://ieeexplore.ieee.org/document/8457644)
- **Code:** RTL-Timer ([GitHub](https://github.com/hkust-zhiyao/RTL-Timer)), MasterRTL (github.com/fangwenji/MasterRTL), SNS ([GitHub](https://github.com/Entropy-xcy/sns), archived; dataset "pending"), IronMan ([GitHub](https://github.com/lydiawunan/IronMan))

### Inferences
- The most practical route is to generate one's own dataset. Follow D-SAGE and SNS: randomly generated small DFG/chain microbenchmarks over op types and bitwidths, registered at the boundaries, synthesized with yosys+ABC per PDK and clock target, with per-bit endpoint arrival time from OpenSTA as labels. Then reuse RTL-Timer-style features (pseudo-STA levels, fanout, op counts) with XGBoost as the first model and a directed GNN (D-SAGE style) as the second.
- MetRex and OpenABC-D are better suited to pre-training or sanity checks than to direct use.

### Gaps
- CircuitNet: the search returned no usable detail. It is known as a physical-design (placement/routing) dataset, so it is likely irrelevant to pre-synthesis datapath timing, but I did not verify this.
- I did not confirm whether MetRex's labels come from yosys/ABC with an open library.
