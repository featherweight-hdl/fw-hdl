# Commercial SystemC/C++ HLS Tools and Industrial Adoption (as of Nov 2026)

Research date: 2026-11-28. About 20 tool calls. Vendor product pages for Cadence returned HTTP 403, so the Cadence claims below come from blogs and secondary sources. Items are dated where the source is older.

## Q1. Which commercial HLS tools accept SystemC vs only C++, and what does each vendor emphasize?

### Takeaway
Two major commercial ASIC HLS tools still take SystemC as a first-class input: Siemens Catapult (C++ and SystemC, plus the open-source MatchLib/Connections SystemC libraries) and Cadence Stratus (historically SystemC-centric, from Forte). NEC CyberWorkBench also takes SystemC. AMD/Xilinx dropped SystemC in 2020.2 and is C/C++ only. Intel/Altera's HLS line has been deprecated twice: the HLS Compiler after 23.4, then oneAPI FPGA support in 2025. Synopsys has no visible current C/SystemC HLS offering. The FPGA-vendor tools are now C++-only, so SystemC HLS is effectively an ASIC-flow market held by Siemens and Cadence.

### Cited Findings
- **Siemens Catapult**: marketed as "the leading HLS solution for ASIC & FPGA, supporting C++ & SystemC". The vendor claims "up to 10X productivity" and "80% less code" than RTL (marketing claim). — [Siemens Catapult C++/SystemC page](https://www.siemens.com/en-us/products/ic/catapult-high-level-synthesis/hls/c-cplus/); [Catapult HLS/HLV fact sheet](https://static.sw.cdn.siemens.com/siemens-disw-assets/public/2viQ3qHCWJQxzqSkwBauMQ/en-US/Siemens-SW-Catapult-HLS-HLV-Platform-FS-82981-C1_0921.pdf)
- Catapult ships Connections (the NVIDIA-originated latency-insensitive channel library), which is also open source on HLSLibs. MatchLib is described as "synthesizable by most commercially-available HLS tools". — [NVlabs/matchlib GitHub](https://github.com/NVlabs/matchlib); [hlslibs/matchlib_toolkit](https://github.com/hlslibs/matchlib_toolkit)
- Siemens runs an "HLS Academy" with a SystemC modeling guide, and a 2026 Catapult annual training event. — [HLS Academy SystemC modeling](https://hls.academy/topics/systemc-modeling/); [Catapult events](https://www.siemens.com/en-us/products/ic/catapult-high-level-synthesis/events/)
- **Cadence Stratus**: C/C++/SystemC to RTL with a PPA focus, multi-clock-domain support and Genus integration for early congestion feedback (secondary source). — [Grokipedia HLS page](https://grokipedia.com/page/High-level_synthesis) (aggregator, low confidence)
- An April 2026 arXiv paper says Stratus has "the most direct support for HLS-level ECO flows", with a dedicated ECO mode that keeps RTL similar instead of re-optimizing. — [Graph-Based ECO and Patch Generation for HLS, arXiv 2604.14248](https://arxiv.org/pdf/2604.14248)
- Cadence promotes Stratus for AI accelerators and low power: Dave Apte's (Cadence) "TensorFlow to RTL with HLS" and "AI Accelerator Design with Stratus HLS" webinars, which vary bitwidths and synthesis configurations per module without code changes. — [EEJournal Chalk Talk](https://www.eejournal.com/chalk_talks/tensorflow-to-rtl-with-high-level-synthesis-cadence-design-systems/); [Cadence Breakfast Bytes: Stratus NN](https://community.cadence.com/cadence_blogs_8/b/breakfast-bytes/posts/stratus-nn); [Whiteboard Wednesdays: Low-power HLS](https://community.cadence.com/cadence_blogs_8/b/whiteboardwednesdays/posts/whiteboard-wednesdays---low-power-soc-design-with-high-level-synthesis)
- **AMD/Xilinx Vitis HLS**: SystemC design entry for HLS was deprecated and then removed from 2020.2. Users who need SystemC are pointed to third-party HLS tools. Input is now C/C++ only, with ap_types. — [Xilinx AR# 73613 (JP)](https://japan.xilinx.com/support/answers/73613.html); [AMD adaptive support forum](https://adaptivesupport.amd.com/s/question/0D54U00008aH9mFSAS/does-vitis-unified-hls-very-confusing-support-systemc-does-it-support-it-well?language=en_US); [Japanese blog commentary, Aug 2020](https://lsifrontend.hatenablog.com/entry/2020/08/14/094720)
- **Intel/Altera**: the Intel HLS Compiler was "planned to be deprecated after Version 23.4" and users were told to move to oneAPI. oneAPI DPC++/C++ FPGA support was then deprecated, with removal in the Q1-2025 compiler release; oneAPI 2025.2 removed the FPGA options. — [Intel Community: HLS migration to oneAPI](https://community.intel.com/t5/Intel-High-Level-Design/Intel-HLS-migration-to-oneAPI/m-p/1468158); [Altera community deprecation notice](https://community.altera.com/discussions/acceleration/deprecation-notice-for-fpga-support-package-for-oneapi-dpcc-what-is-the-alternat/236543); [Intel oneAPI DPC++ FPGA release notes](https://intel.com/content/www/us/en/developer/articles/release-notes/intel-oneapi-dpcpp-fpga-add-on-release-notes.html)
- **Synopsys**: Synphony C Compiler came from the Synfora (PICO Express) acquisition in June 2010 and took C as input. Synphony Model Compiler was a MATLAB/Simulink DSP flow. The only post-2016 material I found is release notes. — [EEJournal 2009](https://www.eejournal.com/article/20091012_03/); [BDTI Synphony C results](https://www.bdti.com/Resources/BenchmarkResults/HLSTCP/Synphony); [Synphony Model Compiler release notes 2016 (Microchip)](https://ww1.microchip.com/downloads/aemdocuments/documents/fpga/ProductDocuments/ReleaseNotes/synphony_model_compiler_l201603msp1_release_notes.pdf)
- **NEC CyberWorkBench**: a C-based HLS and verification suite for ASIC and FPGA that takes ANSI-C and SystemC. Version 12.x supports and bundles SystemC 2.3.0/2.3.4. It is ISO 26262 tool-certified and generates cycle-accurate SystemC models. NEC also offers an FPGA-dedicated version. — [CWB product page](https://www.nec.com/en/global/prod/cwb/index.html); [CWB system requirements](https://www.nec.com/en/global/prod/cwb/requirement.html); [CWB Technical Report 2025](https://www.nec.com/en/global/prod/cwb/pdf/CWB_technical_detail.pdf); [EE Times, FPGA version](https://www.eetimes.com/nec-releases-first-dedicated-fpga-version-of-cyberworkbench/)
- systemc.org keeps a list of EDA tools that support SystemC, which is useful for completeness. — [systemc.org tools](https://systemc.org/resources/tools/)

### Inferences
- After the FPGA vendors left SystemC (AMD in 2020, Intel deprecating its HLS line in 2023–2025), SystemC synthesis lives in a three-vendor ASIC niche: Siemens, Cadence and NEC. That makes the Accellera standard largely a Siemens–Cadence interoperability contract, driven by ASIC users.
- Siemens' strategy is library-centric: Catapult plus the open MatchLib/Connections. The 2.0 `sc_hls::msg_lib` vld/rdy channel library looks like a standardized Connections equivalent. This is my inference; I did not compare the APIs.

### Gaps
- Could not fetch the Cadence Stratus product page (HTTP 403), so the current Stratus input-language emphasis (SystemC vs C++) is unconfirmed from a primary source.
- No 2024–2026 primary source found on the status of Synopsys Synphony C Compiler. Treat it as dormant, unconfirmed.
- Did not research Microchip SmartHLS, Bambu/PandA, Bluespec or Google XLS in this pass. All are C++/DSL and not SystemC.

## Q2. Who publicly uses SystemC/C++ HLS in production, and for what blocks?

### Takeaway
The public evidence clusters around Catapult users: NVIDIA (video/JPEG codecs, MatchLib-based research SoCs), Google (the VCU/Argos video transcoder), STMicro, NXP, Bosch, plus NASA-JPL and Viosoft. The block types are mostly media/video codecs, image processing, automotive vision and baseband, 5G PHY, and AI/NN accelerators. Much of this evidence comes from Siemens-hosted webinars, so it is vendor-curated.

### Cited Findings
- **Google VCU (Argos)**: presented at Hot Chips 2021, dated. The VCU core (VP9 and AV1 encode/decode) was built with Catapult C++ HLS: about 8M gates and more than 150 leaf blocks with an even datapath/control mix. Google claims 20–33x compute efficiency over the prior optimized server system, and about 10 years of HLS use. — [Hot Chips 33 slides, Aki Kuusela](https://hc33.hotchips.org/assets/program/conference/day2/HC2021.Google.AkiKuusela.v03.pdf); [summary](https://redfire75369.github.io/silicon/events/hot-chips/33/google/argos-video-coding-unit/)
- **NVIDIA**: a 2019 Siemens white paper, dated, says NVIDIA built Tegra X1/GPU multimedia blocks (video decoder, JPEG encoder/decoder) with HLS and that "any new design or component in every NVIDIA product will have HLS blocks inside" (vendor-published claim). — [Working Smart Not Harder: NVIDIA closes design complexity gap with HLS (PDF)](https://electrosource.com/wp-content/uploads/2019/06/Working-Smart-Not-Harder-nVidia-Closes-Design-Complexity-With-HLS.pdf)
- NVIDIA Research: DAC 2018 "Modular Digital VLSI Flow" (MatchLib + Catapult), and IPA (2021), a floorplan-aware SystemC interconnect generator for HLS SoCs. — [Khailany et al., DAC 2018](https://ctorng.com/pdfs/khailany-nvidia-matchlib-dac2018.pdf); [IPA, NVIDIA Research 2021](https://research.nvidia.com/publication/2021-11_ipa-floorplan-aware-systemc-interconnect-performance-modeling-and-generation)
- Siemens webinar "Customers Discuss Their Real-World Use of HLS" (undated page). Speakers: Google (Aki Kuusela, VCU), NASA-JPL (Harris corner detector), NVIDIA (Hai Lin, video codecs/JPEG), NVIDIA Research (Nathaniel Pinckney, IPA), NXP (Reinhold Schmidt, automotive digital baseband), STMicro (contactless thermometer formula, ASK demodulator, about 10 years of Catapult use), Viosoft (5G RAN L1 PHY). — [Siemens webinar page](https://webinars.sw.siemens.com/zh-TW/customers-discuss-their-real-world-use-of-high-level-synthesis/); [English page](https://webinars.sw.siemens.com/en-US/customers-discuss-their-real-world-use-of-high-level-synthesis/)
- **Bosch Visiontec**: automotive camera image-recognition IP with Catapult + PowerPro; several new math-heavy designs in under a year. — [Siemens white paper](https://resources.sw.siemens.com/en-US/white-paper-bosch-visiontec-rapidly-brings-new-automotive-ip-to-market-using-catapult-hls-platform/); [SemiEngineering summary](https://semiengineering.com/bosch-visiontec-case-study/)
- Siemens marketing (2019, dated): "Demanding customers such as Samsung, Google, NVidia, Qualcomm, ARM and more have chosen the Catapult Platform". This is a vendor claim with no block details. — [Siemens HLS blog, July 2019](https://blogs.sw.siemens.com/hlsdesign-verification/2019/07/30/semiwiki-mentorsiemens-eda-highlights-hls-customer-use-in-automotive-applications/)
- **Infineon + COSEDA**: "Facelifting a SystemC system-level model towards physical prototype — adoption of HLS" (Siemens webinar). — [Siemens webinar](https://webinars.sw.siemens.com/uk-UA/infineon-coseda-facelifting-a-systemc-system-level-model-towards-physical-prototype-adoption-of-high-level-synthesis/)
- Historical baseline (Feb 2010, dated; Forte/Cadence authors, so a vendor viewpoint): "at least 24 (over 50%)" of leading semiconductor companies had begun HLS deployment; ST used HLS for 90% of new digital IP; Sony had 30+ designs with 200+ engineers; NEC had used in-house HLS as mainstream since 2002. — [Accellera viewpoint, Meredith & Svoboda 2010](https://www.accellera.org/resources/articles/icdesigntrans)
- **Cadence Stratus users**: the only named public user found was academic (NTHU robot arm). — [Cadence video](https://www.cadence.com/en_US/home/resources/videos/designed-with-cadence/nthu-makes-a-human-like-robot-arm-with-stratus-hls-and-innovus.html)
- Standards-WG participation is itself a sign of user interest: Qualcomm chairs the Accellera Synthesis WG and Apple holds the vice-chair (see Q5). — [Accellera SWG page](https://www.accellera.org/activities/working-groups/systemc-synthesis)

### Inferences
- Production HLS is best documented for dataflow-heavy, algorithm-defined blocks: codecs, imaging, DSP/baseband, NN inference. Control-dominated blocks such as interconnect are the research frontier (NVIDIA IPA). This fits a standard that centers on vld/rdy channels and latency back-annotation.
- Apple and Qualcomm leading the WG suggests large, quiet internal users. Neither has public HLS case studies.

### Gaps
- No primary public evidence found for Samsung, Renesas, NXP beyond the webinar, or for AI-accelerator startups using SystemC HLS. Most public evidence is 2018–2021, and 2024–2026 named production case studies are scarce.
- Cannot tell from public material which named users write SystemC and which write untimed C++ with ac_types.

## Q3. Market size, growth, and share of RTL produced by HLS

### Takeaway
There is no credible public market sizing. The market-research-mill figures vary widely (USD ~1.0–1.3B in 2024/25; forecasts of USD 2.35B by 2032 to 6.8B by 2030) and look inflated against the known size of the EDA segment. I found no independent figure for the share of new RTL produced by HLS.

### Cited Findings
- Market-mill estimates (low-quality aggregators, mutually inconsistent): USD 1.2B (2024), USD 967.8M (2025), USD 1.31B (2025); forecasts of USD 6.8B by 2030 (16.2% CAGR), USD 5.5B by 2035, USD 2.35B by 2032 (13.5% CAGR). — [Verified Market Reports](https://www.verifiedmarketreports.com/product/high-level-synthesis-compilers-market/); [WiseGuy Reports](https://www.wiseguyreports.com/reports/high-level-synthesis-compilers-market); [360 Research Reports](https://www.360researchreports.com/market-reports/high-level-synthesis-compilers-market-210581); [Digital Journal PR](https://www.digitaljournal.com/pr/news/cdn-newswire/high-level-synthesis-compilers-market-riding-towards-improved-performance-2030-intel-xilinx-cadence)
- Vendor productivity claim (not market share): Siemens says up to 10x productivity and 80% less code. — [Siemens Catapult page](https://www.siemens.com/en-us/products/ic/catapult-high-level-synthesis/hls/c-cplus/)
- Historical vendor claim (2010): more than 50% of leading semiconductor companies had begun HLS deployment. — [Accellera viewpoint 2010](https://www.accellera.org/resources/articles/icdesigntrans)

### Inferences
- These "HLS compiler market" reports probably lump in FPGA tool bundles and free compilers. Do not quote them as fact. The real paid SystemC/C++ ASIC HLS market is probably a small slice of Cadence's and Siemens' revenue; neither breaks it out in filings I saw. This is unverified.

### Gaps
- No analyst figure (Gartner, IBS, ESD Alliance) for HLS was found publicly summarized.
- No source quantifies the share of new RTL generated by HLS industry-wide.

## Q4. User-reported pain points; is cross-tool portability a real concern?

### Takeaway
The recurring pain points are the learning curve with new languages and tools, tool-specific coding styles and libraries (lock-in), FPGA-vendor portability, and the gap between Python/ML frameworks and HLS C++. Portability is a long-standing motivation: the OSCI/Accellera synthesizable-subset effort was framed in 2010 explicitly as "transportability between HLS tools", and the AMD and Intel exits from SystemC and HLS stranded users.

### Cited Findings
- Customer feedback says the learning curve of new languages and toolsets holds back broader Stratus HLS adoption (as summarized in the ECO paper). — [arXiv 2604.14248](https://arxiv.org/pdf/2604.14248)
- An academic review (Tampere University) names lack of portability between FPGA vendors as a significant barrier. It calls for a standardized, commonly accepted C++ subset for HLS simulation and synthesis, and says domain scientists working in Python face a large abstraction gap. — [HLS for FPGAs — A Hardware Engineer's Perspective (TUNI)](https://cris.tuni.fi/ws/portalfiles/portal/138717284/High-Level_Synthesis_for_FPGAsA_Hardware_Engineers_Perspective.pdf)
- 2010 vendor viewpoint: non-standard C++ variants cause vendor lock-in. The authors pushed IEEE 1666 SystemC and a "meaningful minimum synthesizable subset" for portability between tools, and argued that SystemC handles concurrency and signal-level verification better than untimed C++. — [Accellera viewpoint 2010](https://www.accellera.org/resources/articles/icdesigntrans)
- Platform churn: Vitis dropped SystemC in 2020.2 citing "lack of interest". The Intel HLS Compiler went to oneAPI, then oneAPI's FPGA support was deprecated. — [Xilinx AR#73613](https://japan.xilinx.com/support/answers/73613.html); [Altera community](https://community.altera.com/discussions/acceleration/deprecation-notice-for-fpga-support-package-for-oneapi-dpcc-what-is-the-alternat/236543)
- Bambu/academic "Building Beyond HLS" (2021) on HLS limits for productivity and control. — [arXiv 2104.02676](https://arxiv.org/pdf/2104.02676)

### Inferences
- The 2.0 additions (a standard msg_lib channel, simulation/synthesis/TLM views, stall injection, latency back-annotation) directly address the "each tool has its own channel library and verification idiom" lock-in. This matches the 2010 portability rationale extended to communication.
- A vendor-neutral front end that emits standard-conforming SystemC HLS would answer the portability pain more directly than anything the vendors provide.

### Gaps
- No 2024–2026 survey (DVCon or Semiconductor Engineering) quantifying HLS pain points was retrieved. A Semiconductor Engineering search returned only academic and old material.
- QoR-vs-hand-RTL complaints and HLS debug pain are widely known anecdotally but were not sourced in this pass.

## Q5. Vendor positions on the Accellera SystemC HLS 2.0 draft; affiliations of the drivers

### Takeaway
The 2.0 draft went to public review on 2026-11-19 (review closes 2027-02-17). Users lead it: Qualcomm chairs and Apple vice-chairs. Both big SystemC HLS vendors (Siemens and Cadence) and NVIDIA Research take part, with COSEDA as a smaller EDA/services voice. No Intel person appears among the 2.0 drivers. I found no public statement of vendor position, such as a press release or a commitment to support the draft.

### Cited Findings
- WG page: Chair Frederic Doucet (Qualcomm), Vice-Chair Rauf Salimi (Apple). 2.0 and the library reference implementation entered public review on 2026-11-19 and run to 2027-02-17. 2.0 builds on ISO C++17 and IEEE 1666-2023. The page credits contributions from "both the user community and tool providers". — [Accellera SWG page](https://www.accellera.org/activities/working-groups/systemc-synthesis)
- The draft (local copy `systemc-hls-std-2.0-public-review.md`, lines 127–135) lists the 2.0 drivers: Thomas Arndt, Stuart Swan, Nathaniel Pinckney, Dave Apte, Ramanan Radhakrishnan, Mike Meredith, Rauf Salimi Khaligh (Vice-Chair) and Frederic Doucet (Chair). Mike Meredith was Vice-Chair for 1.5 and a contributor since 1.0. — local file `/packets/featherweight-hdl/fw-hdl-sync/systemc-hls-std-2.0-public-review.md`
- Affiliations:
  - **Frederic Doucet**: Qualcomm (WG chair). — [Accellera SWG](https://www.accellera.org/activities/working-groups/systemc-synthesis)
  - **Rauf Salimi Khaligh**: Apple (vice-chair). — [Accellera SWG](https://www.accellera.org/activities/working-groups/systemc-synthesis)
  - **Stuart Swan**: Siemens. He presented the "SystemC Synthesis WG update". — [Accellera Feb 2024 newsletter](https://www.accellera.org/news/newsletters/2024-february); [SystemC Evolution Fika May 2024](https://systemc.org/events/scef202405/)
  - **Nathaniel Pinckney**: NVIDIA Research, Senior Research Scientist, since 2015. Co-author of Connections and MatchLib. — [NVIDIA Research profile](https://research.nvidia.com/person/nathaniel-pinckney)
  - **Dave Apte**: Cadence, Stratus HLS / AI-accelerator technical marketing. — [Cadence Whiteboard Wednesdays](https://community.cadence.com/cadence_blogs_8/b/whiteboardwednesdays/posts/whiteboard-wednesdays---low-power-soc-design-with-high-level-synthesis); [EEJournal](https://www.eejournal.com/chalk_talks/tensorflow-to-rtl-with-high-level-synthesis-cadence-design-systems/)
  - **Ramanan Radhakrishnan**: Cadence, Senior Product Engineering Architect, HLS (from ZoomInfo/LinkedIn; medium confidence). — [ZoomInfo](https://www.zoominfo.com/p/Ramanan-Radhakrishnan/5967965808); [LinkedIn](https://www.linkedin.com/in/ramanan-radhakrishnan-680784/?_l=en)
  - **Thomas Arndt**: COSEDA Technologies (Dresden; SystemC/AMS system-level design tools and services), formerly Fraunhofer IIS/EAS. Did HLS adoption work with Infineon. — [LinkedIn](https://www.linkedin.com/in/thomas-arndt-95701532/); [Siemens webinar, Infineon & COSEDA](https://webinars.sw.siemens.com/uk-UA/infineon-coseda-facelifting-a-systemc-system-level-model-towards-physical-prototype-adoption-of-high-level-synthesis/)
  - **Mike Meredith**: historically Forte Design Systems (VP Technical Marketing; OSCI President, 2010), and Forte was acquired by Cadence. — [Accellera viewpoint 2010](https://www.accellera.org/resources/articles/icdesigntrans). His current 2026 affiliation was not verified; Cadence is presumed.

### Inferences
- The vendor mix is three Cadence (Apte, Radhakrishnan, likely Meredith), one Siemens (Swan), one NVIDIA Research (Pinckney), one COSEDA (Arndt), plus Qualcomm and Apple as user leaders. Both main SystemC HLS vendors helped write the draft, so tool support is likely. NVIDIA's role points to MatchLib/Connections concepts feeding msg_lib.
- The "Intel" in the brief appears unfounded for 2.0. No Intel name is among the listed drivers.

### Gaps
- No vendor press release or blog states support or a support timeline for 2.0.
- Mike Meredith's 2026 employer is unverified.

## Q6. AI/LLM-driven HLS trends

### Takeaway
LLM/agentic HLS is a very active 2025–2026 research area. Evidence suggests agents do better working at the HLS level than writing RTL directly. Siemens says its 2026 agentic-AI EDA push covers Catapult. Siemens' Catapult AI NN (2024) productizes NN-to-HLS via hls4ml. The academic work targets HLS C++, mostly Vitis-style, not SystemC.

### Cited Findings
- Ding, Zou, Sun, Cong (UCLA), "Can Agents Design Better Chips with a Higher Level Abstraction?" (arXiv, Sep 2026; ICCAD'26 special session). An agentic HLS + RTL-refinement flow (AHRR) reached a 2.6x geomean speedup over direct agentic RTL design on 11 FPGA tasks. — [arXiv 2609.21157](https://arxiv.org/abs/2609.21157)
- A wave of 2025–2026 papers on LLM-generated HLS: Bench4HLS (Jan 2026), rule-guided repair for LLM HLS generation (Nov 2026), C-to-synthesizable-C conversion agents (Jun 2026), CorrectHDL (HLS as the reference for agentic HDL), Spec2RTL-Agent, and a "From Pragmas to Partners" agentic HLS survey (Feb 2026). — [Bench4HLS](https://arxiv.org/pdf/2601.19941); [arXiv 2611.07324](https://arxiv.org/pdf/2611.07324); [arXiv 2606.28409](https://arxiv.org/pdf/2606.28409); [CorrectHDL](https://arxiv.org/pdf/2511.16395); [Spec2RTL-Agent](https://arxiv.org/pdf/2506.13905); [From Pragmas to Partners](https://arxiv.org/pdf/2602.01401); [Agentic-HLS 2024](https://arxiv.org/pdf/2412.01604)
- Stratus HLS appears in at least one agentic flow, where a code-optimizer agent adapts C++ to the tool's constraints using guidelines extracted from tutorials. — (per search summary of the above papers; specific paper not pinned down — low confidence)
- Siemens Catapult AI NN (announced 2024-05-21, general availability Q4 2024) combines hls4ml with Catapult for ASIC/SoC NN accelerators. Developed with Fermilab; it converts framework NN models to C++ and then to RTL. — [Siemens news](https://news.siemens.com/en-us/siemens-catapult-ai-nn/); [PR Newswire](https://www.prnewswire.com/news-releases/siemens-simplifies-development-of-ai-accelerators-for-advanced-system-on-chip-designs-with-catapult-ai-nn-302149450.html); [hls4ml arXiv 2512.01463](https://arxiv.org/pdf/2512.01463)
- Siemens + NVIDIA at DAC 2026 (July 2026): "self-verifying agentic AI workflows" across Siemens EDA, explicitly including Catapult HLS. Built on the Fuse EDA AI Agent system, using NVIDIA NIM/Nemotron. These are announcements, not shipped results. — [Siemens news, DAC 2026](https://news.siemens.com/en-us/siemens-nvidia-dac-2026/); [PR Newswire](https://www.prnewswire.com/news-releases/siemens-advances-self-verifying-agentic-ai-workflows-for-semiconductor-and-pcb-design-302834767.html); [Embedded.com](https://www.embedded.com/siemens-adds-self-verification-for-long-running-eda-agents/)
- Trade press frames AI as both a promise for and a challenge to HLS's role. — [IndexBox blog](https://www.indexbox.io/blog/ais-promise-challenges-high-level-synthesis-as-chip-design-tool/) (low-quality source)

### Inferences
- If LLMs make RTL writing cheaper, HLS's productivity pitch weakens. But the agent-at-higher-abstraction results suggest HLS-level (and generally higher-level) IR becomes the preferred target for agents. A standardized, tool-portable SystemC HLS subset with a standard channel library is easier for LLMs to target and for tools to check.
- Nearly all LLM-HLS benchmarks use Vitis-style C++ pragmas, not SystemC. There is no public evidence of LLM work on SystemC HLS specifically.

### Gaps
- No Cadence-specific agentic-HLS announcement was retrieved (Cadence.ai and similar programs were not confirmed to cover Stratus).
- No production evidence of LLM-generated HLS code in shipped silicon.
