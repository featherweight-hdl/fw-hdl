# Open-source and standards ecosystem around SystemC HLS (as of 2026-11-28)

Method note: repo health numbers (stars, forks, last push, last commit, contributors, licence) were pulled from the GitHub REST API via `gh api` on 2026-11-28 unless marked otherwise. "Contributors" means the GitHub contributors endpoint count, which only counts commits with GitHub-linked authors and so undercounts mirror-style repos. Where GitHub reports licence `NOASSERTION`, the LICENSE file was read directly.

## Q1. NVIDIA MatchLib and the Connections library, and what SC HLS 2.0 msg_lib takes from them

### Takeaway
MatchLib (NVlabs) and Connections (now hosted on hlslibs) are Apache-2.0, small-team, vendor-maintained libraries that are still active in 2025-26. The SC HLS 2.0 reference library says outright that its key msg_lib features come from MatchLib, and it reuses Connections API names (`trace_hierarchy`, `channel_logs`, `add_clock_alias`). msg_lib is Connections standardized under a new vendor-neutral namespace.

### Cited Findings
**MatchLib (github.com/NVlabs/matchlib)**
- 304 stars, 49 forks, 7 contributors, 1 open issue. Last commit 2026-09-02 ("Initial infrastructure for Rise DA HLS", Ben Keller). About 10 commits since 2025-01-01, by Ben Keller, Rangharajan Venkatesan and Stuart Swan. No GitHub releases or tags. — [GitHub NVlabs/matchlib](https://github.com/NVlabs/matchlib)
- Licence: Apache-2.0 (LICENSE header "Copyright (c) 2016-2024, NVIDIA CORPORATION"). GitHub's licence detector shows NOASSERTION. — [MatchLib LICENSE](https://github.com/NVlabs/matchlib/blob/main/LICENSE)
- The README says MatchLib is regressed against Catapult 2025.3, SystemC 2.3.3 and Connections 2.1.1, and that "Currently MatchLib only supports Catapult, so `HLS_CATAPULT` must be set". A `HLS_STRATUS` mode exists but is "not fully tested". — [MatchLib README](https://github.com/NVlabs/matchlib)
- Sim modes: `SIM_MODE=1` is Connections sim-accurate mode ("closely match the cycle-by-cycle behavior of their HLS-generated RTL"). `SIM_MODE=2` is a faster TLM-based mode. `SIM_MODE=0` simulates the synthesized port representation and is not recommended. `RAND_STALL=1` turns on random stalling. Macros `CONNECTIONS_ACCURATE_SIM`, `CONNECTIONS_FAST_SIM`, `CONNECTIONS_SIM_ONLY`, `CONN_RAND_STALL` and `DISABLE_PACER` are defined in Connections. — [MatchLib README](https://github.com/NVlabs/matchlib)
- Component headers in `cmod/include` include Arbiter, ArbitratedScratchpad(DP), crossbar, arbitrated_crossbar, fifo, ReorderBuf, Scratchpad, WHVCRouter, nvhls_serdes/packet/marshaller/annotate/trace/connections_network, and an `axi/` directory. — [MatchLib cmod/include](https://github.com/NVlabs/matchlib/tree/main/cmod/include)
- An interconnect generator built on MatchLib and Connections exists: NVlabs/IPA (Interconnect Prototyping Assistant). It has 16 stars, and its last push was 2024-08-20. — [GitHub NVlabs/IPA](https://github.com/NVlabs/IPA)
- Origin paper: Khailany et al., DAC 2018, "A modular digital VLSI flow for high-productivity SoC design". The SC HLS reference library README cites it as the source of msg_lib's features. — [NVIDIA Research publication](https://research.nvidia.com/publication/2018-06_modular-digital-vlsi-flow-high-productivity-soc-design)

**Connections (github.com/hlslibs/matchlib_connections)**
- Description: "Matchlib Connections Library - latency insensitive channels (from NVlabs/matchlib/connections)". 43 stars, 10 forks. Created 2019-11-21, last push 2026-10-13. The only GitHub contributor is dgburnette. Recent commits are by Siemens staff (David Burnette, Scott Limbeck). — [GitHub hlslibs/matchlib_connections](https://github.com/hlslibs/matchlib_connections)
- Release cadence, as commit messages: 2.2.0 (2024-09-05), 2.3.0 (2025-05-22), 2.4.0 (2025-09-15), then 28.4.0 (2025-11-14), 28.4.1 (2026-01-06), 29.1.0/29.1.1 (2026-05-04), 29.2.0 (2026-05-19), 29.2.1 (2026-07-06), 29.3.0 (2026-09-10) and 29.3.1 (2026-10-13). Release notes ship as `pdfdocs/matchlib_connections_relnotes.pdf`, and a `connections-guide.pdf` is included. — [matchlib_connections commits](https://github.com/hlslibs/matchlib_connections/commits/master)
- Licence: Apache-2.0 text, "Copyright (c) 2016-2019, NVIDIA CORPORATION". — [Connections LICENSE](https://github.com/hlslibs/matchlib_connections/blob/master/LICENSE)
- The MatchLib README says Connections "is included with the Catapult HLS tool and is available open-source on HLSLibs". — [MatchLib README](https://github.com/NVlabs/matchlib)
- From a local grep of `include/` (shallow clone, 2026-11-28), with occurrence counts: `Combinational` (149), `PopNB`/`PushNB`, `CONNECTIONS_ACCURATE_SIM` (37), `CONNECTIONS_FAST_SIM` (16), `CONN_RAND_STALL[_FEATURE]`, `set_rand_stall_seed`, `set_rand_stall_prob`, `channel_logs`, `trace_hierarchy`, `enable_trace`, `annotate_design`, `annotate_vector`, `add_clock_alias`, `Buffer`, `Bypass`, `Pipeline`. — [hlslibs/matchlib_connections include/](https://github.com/hlslibs/matchlib_connections/tree/master/include)

**Evidence that SC HLS 2.0 msg_lib derives from Connections**
- The reference library README has an "Acknowledgement" section: "Many of the key sc_hls::msg_lib library features such as throughput-accurate modeling, latency and capacity back annotation, random stall injection, and transaction recording and tracing are based on the Matchlib library developed by NVIDIA Research", and it links the DAC 2018 paper. — [accellera-official/systemc-hls README](https://github.com/accellera-official/systemc-hls)
- The NOTICE file credits Accellera, Apple, Cadence, COSEDA, NVIDIA, Siemens EDA (Mentor) and Qualcomm, with copyright lines 2024-2026 for each company. — [systemc-hls code/systemc-hls/NOTICE](https://github.com/accellera-official/systemc-hls/tree/main/code/systemc-hls)
- Shared API names. Both trees contain `trace_hierarchy`, `channel_logs` and `add_clock_alias`, and both have a rand-stall feature: Connections `set_rand_stall_*`/`CONN_RAND_STALL`, systemc-hls `sc_hls_rand_stall.h`. Back-annotation is `annotate_design` in Connections and `set_latency_capacity` / `sc_hls_annotate.h` in systemc-hls. Connections' `CONNECTIONS_ACCURATE_SIM`/`CONNECTIONS_FAST_SIM` correspond to systemc-hls's `sim_view_tag` (cycle-accurate) and `tlm_view_tag` (fast functional, sim-only). (Local grep of both repos, 2026-11-28.) — [systemc-hls](https://github.com/accellera-official/systemc-hls); [matchlib_connections](https://github.com/hlslibs/matchlib_connections)
- A Siemens-side bridge exists: Stuart Swan's "Matchlib-Examples-Kit-For-Accellera-Synthesis-WG". It was created 2024-02-14, is very active (commits through 2026-11-27), and has 12 stars. Its README says "Matchlib is starting to be discussed within the Accellera Synthesis Working Group for possible standardization". It bundles ac_types, ac_math, ac_simutils, matchlib, matchlib_connections and Accellera SystemC 2.3.3 so the examples run with no EDA tools. It also ships `HLS_Scheduling_Contract_for_Architects.pdf`, a MatchLib training deck and a reference manual. — [Stuart-Swan/Matchlib-Examples-Kit-For-Accellera-Synthesis-WG](https://github.com/Stuart-Swan/Matchlib-Examples-Kit-For-Accellera-Synthesis-WG)

### Inferences
- Lineage: MatchLib/Connections (NVIDIA, 2016-2019) → Siemens took over maintenance on hlslibs and in Catapult → Stuart Swan (Siemens) demo kit for the SWG (2024) → `sc_hls::msg_lib` (2026), with NVIDIA, Siemens and other members contributing. msg_lib keeps the feature set but renames the classes (`msg_in`/`msg_out`/`msg_channel`/`msg_fifo_channel` instead of `In`/`Out`/`Combinational`/`Buffer`/`Bypass`/`Pipeline`). It replaces compile-time macros with view tags, and it drops the Catapult-specific `ac_types`/`HLS_CATAPULT` dependencies.
- The Connections version jump from 2.4.0 to 28.4.0 in late 2025 looks aligned to Catapult's year.quarter numbering. That suggests Connections is now released in lockstep with Catapult, which is a vendor-maintained cadence rather than a community one. This is inferred from the commit-message version numbers only.
- MatchLib's practical user base is Catapult users, plus NVIDIA Research's own chip projects. The 2026-09 "Rise DA HLS" commit suggests a second HLS backend, Rise Design Automation, which is commercial, is being added.
- Community size is small: fewer than 10 active committers across MatchLib and Connections combined, and few external issues or PRs. Interest (about 300 stars) is real, but it is not a contributor community.

### Gaps
- Who outside NVIDIA uses MatchLib in production. No public adopter list was found. Beyond NVIDIA research chips (DAC 2018 and follow-ups), adoption claims are anecdotal.
- I did not open the Connections relnotes PDF, so per-release feature changes (for example when `add_clock_alias` was added) are unverified.

## Q2. Siemens HLSLibs (hlslibs.org)

### Takeaway
HLSLibs is a set of Apache-2.0 libraries that Siemens maintains and releases in bulk. Every repo was pushed on the same day (2026-10-13), which matches a Catapult-synchronized drop. Interest is moderate (ac_types has 142 stars), and outside contribution is close to zero.

### Cited Findings
- hlslibs GitHub org repos (stars / last push / licence): ac_types 142 / 2026-10-13 / Apache-2.0; ac_math 68 / 2026-10-13 / Apache-2.0; ac_dsp 54 / 2026-10-13; ac_ml 29 / 2026-10-13; ac_ipl 4 / 2026-10-13; ac_simutils 4 / 2026-10-13 ("Algorithmic C and MatchLib Simulation/Modeling Utilities"); matchlib_connections 43 / 2026-10-13; matchlib_toolkit 17 / 2026-10-13 ("example designs leveraging Connections"); ac_comm 0 / 2022-05-12; hls_tutorials 51 / 2020-01-16; hls4ml fork 3 / 2024-07-02; hlslibs.github.io 2 / 2024-02-01. — [GitHub hlslibs org](https://github.com/hlslibs)
- ac_types: 50 forks, 39 open issues, 1 GitHub contributor. Its last GitHub release is tagged v4.0 (2020-06-11), but commits continue (2026-10-13). — [hlslibs/ac_types](https://github.com/hlslibs/ac_types)
- matchlib_toolkit tags: 29.1.0, 29.1.1, 29.2.0, 29.2.1, 29.3.0, 29.3.1, following the Connections version numbers. — [hlslibs/matchlib_toolkit](https://github.com/hlslibs/matchlib_toolkit)
- A MatchLib copy is not hosted on hlslibs. The `hlslibs/matchlib` repo returns 404. MatchLib stays at NVlabs, and hlslibs hosts Connections, the toolkit and ac_simutils. — [GitHub API 404 for hlslibs/matchlib](https://github.com/hlslibs)

### Inferences
- The 39 open issues on ac_types and the single-committer pattern point to "source published, developed in-house". It is open in licence but not in governance.
- ac_types is widely used beyond Catapult (hls4ml relies on it, and Siemens keeps an hls4ml fork). It is the most "ecosystem" piece of HLSLibs, but SC HLS 2.0 msg_lib deliberately does not depend on it.

### Gaps
- I did not fetch hlslibs.org itself. Its listing of supported tools and any non-Catapult claims are unverified.

## Q3. Intel Compiler for SystemC (ICSC)

### Takeaway
ICSC is a live, single-maintainer, open-source (Apache-2.0 with LLVM exception) SystemC → SystemVerilog compiler for the cycle-accurate synthesizable subset, with its own `sct_*` single-source channel library. It is the only fully open tool in this space that actually takes SystemC in and puts RTL out.

### Cited Findings
- Repo stats: 322 stars, 48 forks, 12 contributors, 3 open issues. Last commit 2026-11-10 ("Issue #93 fixed"). 36 commits in the last 12 months, essentially all by Mikhail Moiseev. Version 1.7.12 was committed 2026-08-31. There are no GitHub releases or tags; versions appear in commit messages only. — [GitHub intel/systemc-compiler](https://github.com/intel/systemc-compiler)
- ICSC "translates synthesizable SystemC design into equivalent SystemVerilog code". It supports method and thread processes, plus arbitrary C++ in module constructors. It is based on Clang/LLVM 18.1.8, supports C++11/14/17/20, and bundles SystemC 3.0.1. It claims support for the SystemC Synthesizable Subset draft 1.4. — [ICSC README](https://github.com/intel/systemc-compiler)
- The Common SystemC Library has three parts: the Single Source library ("communication channels with functional interfaces similar to TLM 1.0"), types and utilities, and immediate/temporal assertions synthesizable to SVA. Headers include `sct_buffer.h`, `sct_fifo.h`, `sct_pipe.h`, `sct_register.h`, `sct_initiator.h`, `sct_target.h`, `sct_comb_signal.h`, `sct_signal.h`, `sct_ports.h`, `sct_clock.h`, `sct_assert.h`, `sct_property.h` and `sct_zero_width.h`. — [ICSC README](https://github.com/intel/systemc-compiler); [components/common/sctcommon](https://github.com/intel/systemc-compiler/tree/main/components/common/sctcommon)
- Publications: DVCon 2019 (ICSC), DVCon/SystemC Evolution Day 2020 (temporal assertions), CHIPS tech summit 2022 (common library) and DVCon 2024 (Single Source library). — [ICSC README](https://github.com/intel/systemc-compiler)
- New in 2026: Agent Skills for ICSC semantics (`.github/skills/systemc-tools/SKILL.md`). An HTML user guide was added in 2026-08. — [ICSC README](https://github.com/intel/systemc-compiler)
- Licence: Apache License v2.0 with LLVM Exceptions. — [ICSC LICENSE](https://github.com/intel/systemc-compiler/blob/main/LICENSE.txt)

### Inferences
- ICSC's `sct_*` single-source library is a separate, non-Connections answer to the same question as msg_lib (one source for fast sim and synthesis, with target/initiator ready/valid channels). Intel is not in the systemc-hls NOTICE list, so ICSC's library is apparently not an input to msg_lib.
- The bus factor is 1 (Moiseev). Adoption outside Intel is not documented.

### Gaps
- No public list of ICSC adopters or tape-outs.
- Whether ICSC plans to support `sc_hls::msg_lib` is unknown.

## Q4. Accellera SystemC standards: 3.0, CCI, UVM-SystemC, TLM, and the Synthesis WG

### Takeaway
The SystemC core is healthy and on a regular cadence (3.0.x implementing IEEE 1666-2023, with 3.0.3 in Nov 2026). CCI is quiet, and UVM-SystemC is still officially beta, although its LRM work is active. The Synthesis WG went quiet from 2016 (1.4.7) until the 2.0 public review on 2026-11-19, whose reference implementation (systemc-hls 0.1.0) is on Accellera's GitHub.

### Cited Findings
**SystemC core and TLM (accellera-official/systemc)**
- 696 stars, 210 forks, 40 contributors, 53 open issues. Last push 2026-11-17. 88 commits in the last 12 months. — [GitHub accellera-official/systemc](https://github.com/accellera-official/systemc)
- Tags and tagged-commit dates: 3.0.0 (2024-03-29), 3.0.1 (2024-10-15), 3.0.2 (2025-10-31), 3.0.3 (2026-11-17). There is also a `3.0.0_pub_rev_20231129` tag and the older 2.3.4. — [systemc tags](https://github.com/accellera-official/systemc/tags)
- The 3.0.3 release notes (authors Laurent Maillet-Contoz, STMicroelectronics, and Andrew C. Goodrich) say "This release implements the IEEE 1666-2023 Language Reference Manual", and they include a C++17 support section. — [systemc RELEASENOTES.md](https://github.com/accellera-official/systemc/blob/main/RELEASENOTES.md)
- The current LRM is IEEE Std 1666-2023 plus 1666-2023/Cor 1-2025. AMS is IEEE 1666.1-2016. CCI 1.0 is an Accellera LRM. The synthesis standard is the Synthesis Subset 1.4.7. TLM ships inside the SystemC reference implementation. — [systemc.org Standards](https://systemc.org/resources/standards/)

**CCI (accellera-official/cci)**: 23 stars, 22 forks, 12 open issues. Release v1.0.2 was published 2025-10-06, and the last commit was 2026-07-07. — [GitHub accellera-official/cci](https://github.com/accellera-official/cci). I found no evidence that CCI has become an IEEE standard. Search results only show CCI 1.0 as an Accellera LRM. — [systemc.org Standards](https://systemc.org/resources/standards/)

**UVM-SystemC (accellera-official/uvm-systemc)**: 23 stars, 72 open issues. The last GitHub release is 1.0-beta6 (2024-07-01); there are also 1.1-alpha1 RC tags from 2017. It is very active right now: PR merges on 2026-11-26 by Thilo Vörtler address LRM issues (for example "LRM issue 11.7.3.3 uvm_callback" and "Remove uvm_top from PoC #341"). — [GitHub accellera-official/uvm-systemc](https://github.com/accellera-official/uvm-systemc)

**Other Accellera SystemC repos**: systemc-common-practices (41 stars, push 2026-02-27); PySysC (56 stars, push 2023-12-26); crave (20 stars, push 2026-08-26); fc4sc (14 stars, push 2023-07-12); fss "Federated Simulation Standard" (0 stars, push 2026-10-28, BSD-3). — [GitHub accellera-official org](https://github.com/accellera-official)

**SystemC Synthesis Working Group**
- Chair: Frederic Doucet (Qualcomm). Vice-chair: Rauf Salimi (Apple). The scope is "the SystemC High-Level Synthesis (HLS) Standard, which covers the standard text and the SystemC HLS Library". — [Accellera SWG page](https://accellera.org/activities/working-groups/systemc-synthesis)
- History: the Accellera board approved the SystemC Synthesis Subset Standard 1.4.7 in March 2016, based on IEEE 1666-2011 and C++03. The 2.0 draft is a major update based on ISO C++17 and IEEE 1666-2023. — [Accellera SWG page](https://accellera.org/activities/working-groups/systemc-synthesis)
- Public review runs "November 19, 2026 continuing until February 17, 2027". Comments go to the SystemC Community public-review forum. — [Accellera SWG page](https://accellera.org/activities/working-groups/systemc-synthesis); [Accellera drafts under review](https://www.accellera.org/downloads/drafts-review)
- Accellera's framing is that 2.0 "expands beyond language syntax to establish a standardized interpretation for high-level synthesis", with a new Communication Library for throughput-accurate modeling. — [Accellera home/news](https://www.accellera.org/)
- The reference implementation is hosted at github.com/accellera-official/systemc-hls (Apache-2.0). The repo was created 2026-11-03, and its single commit is "public review release, first version" by Frederic Doucet (2026-11-19), carrying a `Swg-Commit:` trailer, which means it is mirrored from a private WG repo. It has 2 stars, 0 forks and 3 issues (2026-11-28). Release v0.1.0-pub_rev was published 2026-11-19 with `systemc-hls-lib-0.1.0-pub_rev.tar.gz` and `systemc-hls-std-2_0-public-review_1.pdf`. The standard text is also in Markdown, one file per clause (`doc/systemc_hls_std/`). — [accellera-official/systemc-hls](https://github.com/accellera-official/systemc-hls)
- Comment process: post on the forum (forums.accellera.org forum 65, "SystemC High-Level Synthesis (HLS) 2.0 Draft Public Review") or open GitHub issues with section numbers. PRs are accepted against both the library and the standard text and must carry an Accellera DCO sign-off (`git commit --signoff`). WG membership requires an Accellera member company. — [systemc-hls README](https://github.com/accellera-official/systemc-hls); [SC HLS forum](https://forums.accellera.org/forum/65-systemc-high-level-synthesis-hls-20-draft-public-review/)
- Library facts (0.1.0 release notes): header-only `<systemc-hls>`, needs SystemC ≥ 2.3.4 and C++11. Namespace `sc_hls::msg_lib`, with `sc_hls::axi_lib` and `sc_hls::mem_lib` "reserved for future use". Protocols: msg (dat/vld/rdy), msg_dv (dat/vld, with an experimental `dv_overrun_policy` that is not in the draft) and sync (rendezvous). FIFOs: `msg_fifo_module`, `msg_fifo_channel`. Views: `sim_view_tag`, `tlm_view_tag` (sim-only), `default_view_tag`, plus a vendor extension point for synthesis views. Always-available features: VCD tracing, transaction logging with a user emitter, random stall, and latency back-annotation (text and JSON). Other API: `enable_port_access()`, `add_clk()`, `add_clock_alias()`. Checks: SC_HLS-101/102/ANNOTATE. It ships 17 examples and 7 test suites, and was tested with SystemC 2.3.4/3.0.1, GCC 11.4 and Verilator 5.051 (example 17, mixed-language co-sim). Open topic: "A common base class for modular ports". — [systemc-hls RELEASE_NOTES.md](https://github.com/accellera-official/systemc-hls/blob/main/code/systemc-hls/RELEASE_NOTES.md)

### Inferences
- The reference library is a proof of concept with one external committer of record and about 9 days of public life. Any community around it will have to form during the review window (to 2027-02-17). Contributors listed in NOTICE (Apple, Cadence, COSEDA, NVIDIA, Siemens, Qualcomm) suggest that both of the two big commercial SystemC HLS vendors (Siemens Catapult and Cadence Stratus) are on board.
- There is no published 1.5. The jump is 1.4.7 (2016) → 2.0 draft (2026). I found no evidence of an intermediate release.
- The reserved `axi_lib`/`mem_lib` namespaces signal that protocol libraries are planned but not yet standardized. That is a possible opening for protocol-kit contributions.
- A Verilator mixed-language example in the reference library means the WG treats Verilator as a first-class open co-sim path, which matches fw-hdl's Verilator-only setup.

### Gaps
- I did not read the forum to see review traffic. Only 3 GitHub issues exist (2026-11-28).
- I did not find the timeline for IEEE adoption of SC HLS 2.0 after the Accellera review.
- I did not verify whether CCI is in IEEE balloting in 2026.

## Q5. Other open-source HLS and adjacent compilers: which accept SystemC?

### Takeaway
Among open HLS tools, only ICSC and (for analysis and translation) systemc-clang take SystemC input. Bambu, XLS, CIRCT/Calyx, ScaleHLS, Dynamatic and SmartHLS take C/C++, DSLX or MLIR. Verilator goes the other way: it emits SystemC from Verilog. The large, active open communities (XLS, CIRCT, Verilator) are not SystemC-centric.

### Cited Findings
GitHub stats are as of 2026-11-28 and come from the GitHub API.

| Project | Input | Stars / forks | Last activity | Latest release | Licence |
|---|---|---|---|---|---|
| [intel/systemc-compiler](https://github.com/intel/systemc-compiler) (ICSC) | SystemC (cycle-accurate) → SV | 322 / 48 | commit 2026-11-10 | v1.7.12 (commit msg 2026-08-31) | Apache-2.0 + LLVM exc. |
| [anikau31/systemc-clang](https://github.com/anikau31/systemc-clang) | SystemC (Clang-based parser; RTL/TLM analysis, HDL translation) | 90 / 24 | last commit 2024-10-08 (push 2026-11-09) | 2.2.0 (2021-01-11) | NOASSERTION |
| [ferrandi/PandA-bambu](https://github.com/ferrandi/PandA-bambu) | C/C++ (GCC/Clang front ends) | 365 / 74 | push 2026-11-28 | 2026.11 (2026-11-04) | NOASSERTION (not checked) |
| [google/xls](https://github.com/google/xls) | DSLX, C++ (XLS[cc]) | 1993 / 341 | 2026-11-28 | rolling nightly tags | Apache-2.0 |
| [llvm/circt](https://github.com/llvm/circt) | MLIR dialects (HLS, Handshake, FIRRTL…) | 2281 / 556 | 2026-11-27 | firtool-1.164.0 (2026-11-16) | NOASSERTION in API (not checked) |
| [calyxir/calyx](https://github.com/calyxir/calyx) | Calyx IR / frontends | 619 / 78 | 2026-11-17 | v0.7.1 (2024-02-29) | MIT |
| [UIUC-ChenLab/scalehls](https://github.com/UIUC-ChenLab/scalehls) (hanchenye/scalehls redirects) | C/C++/PyTorch via MLIR | 307 / 65 | last commit 2024-02-08 | none | NOASSERTION |
| [EPFL-LAP/dynamatic](https://github.com/EPFL-LAP/dynamatic) | C → dataflow circuits | 218 / 59 | 2026-11-25 | dynamatic-v2.0.0 (2024-03-03) | NOASSERTION |
| [verilator/verilator](https://github.com/verilator/verilator) | Verilog/SV → C++ or SystemC model | 4116 / 995 | 2026-11-28 | (tags; not queried) | NOASSERTION in API (not checked) |
| [pymtl/pymtl3](https://github.com/pymtl/pymtl3) | Python HDL (not SystemC) | 473 / 63 | commit 2026-07-02 | v3.1 (2020-06-14) | BSD-3-Clause |

- The `hanchenye/scalehls` API request resolved to UIUC-ChenLab/scalehls, whose last commit was 2024-02-08, so it is effectively dormant. — [UIUC-ChenLab/scalehls](https://github.com/UIUC-ChenLab/scalehls)
- Bambu's front end parses C via GCC/Clang. I found no source claiming native SystemC input. — [Bambu intro (PNNL SODA tutorial)](https://hpc.pnl.gov/SODA/tutorials/2023/01-IntroductionToBambu.pdf); [PandA-bambu releases](https://github.com/ferrandi/PandA-bambu/releases)
- LegUp was acquired by Microchip, and as of 2022.3 "LegUp HLS" was renamed SmartHLS, a commercial tool. Microchip publishes open examples and libraries (fpga-hls-examples, fpga-hls-libraries), but the compiler itself is not open. — [SmartHLS 2022.3 release notes](https://microchiptech.github.io/fpga-hls-docs/2022.3/releasenotes.html); [MicrochipTech/fpga-hls-libraries](https://github.com/MicrochipTech/fpga-hls-libraries)
- Commercial context: Rise Design Automation (IPCreate/IPTransform, DAC 2026) supports C++, SystemC and SystemVerilog input, integrates hls4ml and OpenROAD, and is not open source. — [Semiwiki: Rise DA at DAC 2026](https://semiwiki.com/eda/372254-rise-design-automation-at-dac-2026/); [electronics-insider](https://electronics-insider.com/blog/rise-design-automation-dac-2026-ipcreate-iptransform). MatchLib added "Initial infrastructure for Rise DA HLS" on 2026-09-02. — [NVlabs/matchlib commits](https://github.com/NVlabs/matchlib/commits/main)
- AMD Vitis HLS examples repo (C++ HLS, no SystemC): 826 stars, push 2026-11-19, last release tag 2024.2. — [Xilinx/Vitis-HLS-Introductory-Examples](https://github.com/Xilinx/Vitis-HLS-Introductory-Examples)

### Inferences
- An open SystemC-in synthesis path amounts to ICSC (active, bus factor 1) and systemc-clang (research, code largely idle since 2024). There is no open tool that synthesizes untimed or loosely timed SystemC with scheduling, which is the Catapult/Stratus-style HLS that msg_lib targets. That is a real gap in the open ecosystem: msg_lib's "synth view" can only be exercised by commercial tools today, or by ICSC if it adopts the library.
- The open communities with critical mass (XLS about 2k stars, CIRCT about 2.3k, Verilator about 4.1k) all sit outside SystemC. For fw-hdl, SystemC HLS 2.0 looks better as an interop and export target (emit msg_lib-compatible SystemC models or channel semantics) than as a community to join.

### Gaps
- I did not check whether CIRCT has any SystemC emission dialect today (it had an experimental `systemc` dialect in earlier years), so its current state is unverified.
- Verilator's last release date was not queried.

## Q6. Open-source SystemC protocol libraries and VIP (AXI, AXI-Stream)

### Takeaway
The only notable open, synthesizable SystemC protocol library is MatchLib's `axi/` directory (AXI4 components on Connections). It has received little maintenance since late 2024 and has no AXI-Stream. SC HLS 2.0 reserves `sc_hls::axi_lib` but ships nothing in it.

### Cited Findings
- MatchLib `cmod/include/axi/` contains `axi4.h`, `axi4_configs.h`, `axi4_encoding.h`, AxiAddWriteResponse, AxiArbiter, AxiLiteSubordinateToMem, AxiManagerGate, AxiRemoveWriteResponse, AxiSplitter, AxiSubordinateToMem, AxiSubordinateToReadyValid, AxiSubordinateToReg, and a `testbench/` directory. The last commit touching `axi/` was 2024-10-30. — [MatchLib axi/](https://github.com/NVlabs/matchlib/tree/main/cmod/include/axi)
- Swan's SWG kit and hlslibs/matchlib_toolkit provide example designs built on Connections (including the MatchLib AXI pieces, per the kit's bundling of matchlib-main). — [Matchlib-Examples-Kit](https://github.com/Stuart-Swan/Matchlib-Examples-Kit-For-Accellera-Synthesis-WG); [hlslibs/matchlib_toolkit](https://github.com/hlslibs/matchlib_toolkit)
- ICSC's `sct_initiator`/`sct_target` provide generic ready/valid style single-source channels, not AXI. — [ICSC sctcommon](https://github.com/intel/systemc-compiler/tree/main/components/common/sctcommon)
- systemc-hls 0.1.0 says `sc_hls::axi_lib` and `sc_hls::mem_lib` are "reserved for future use". — [systemc-hls README](https://github.com/accellera-official/systemc-hls/tree/main/code/systemc-hls)
- Accellera's verification-side SystemC repos are UVM-SystemC (beta), CRAVE (constrained random) and FC4SC (coverage, idle since 2023). None of them ship protocol VIP. — [GitHub accellera-official org](https://github.com/accellera-official)

### Inferences
- Protocol-level, synthesizable SystemC IP and VIP is thin and vendor-adjacent: NVIDIA AXI4 on Connections, with no AXI-Stream, no APB/AHB and no Wishbone. A GitHub search for "systemc hls" returns essentially only the Accellera repo plus hobby projects. fw-hdl's protocol kits plus generated transactors could fill `axi_lib` or the protocol space if exported as msg_lib-based SystemC. Today there is no community or competitor there.

### Gaps
- I did not survey TLM-2.0 (loosely timed) AXI models from GreenSocs/Qualcomm (for example the SCP/QBox ecosystem), which are simulation-only, not synthesizable. Their activity is unverified here.
- I did not check MatchLib's AXI test coverage or maturity claims (no papers found specific to the AXI components).
