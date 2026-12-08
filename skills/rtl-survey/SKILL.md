---
name: rtl-survey
description: Survey an existing RTL design for places where re-authoring a module in
  Featherweight-HDL pays (timing closure, PPA), using the fw-hdl-analyze tool. Runs
  `fw-hdl-analyze survey` on a filelist plus optional timing/area reports and a VCD, then
  summarizes the ranked findings for the designer with evidence pointers into report.json.
  Use when a designer asks "where would fw-hdl help in this design?" or wants a candidate
  module to convert. Boundary confirmation is the rtl-confirm skill.
---

# RTL opportunity survey

`fw-hdl-analyze` reads the design (pyslang), finds structural patterns, couples them with
timing/area reports and traces, and ranks them. **The tool computes; you report.** Every
claim you make comes from `report.json` (or `report.md`, rendered from it) and cites where:
a finding id, a match key, a boundary id, a path id, a `file:line`. If the report doesn't say
it, don't say it: no extra analysis of the RTL, no guessed slack, no guessed fit. If the
designer asks something the report cannot answer, say so and name what input would answer
it (a timing report, a VCD, a different top).

Background: `docs/design/rtl-opportunity-analysis.md` (adoption model: section 1; fit
criteria: sections 4-6). Report format: `docs/design/analysis-interfaces.md` section 6;
tool usage: `analysis/README.md`.

## 1. Gather the inputs

Ask once for what you can't find. Only the RTL is required.

| Input | Flag | Without it |
| --- | --- | --- |
| RTL files or filelist, top module | `<files>` or `-f design.f`, `--top` | (required) |
| Include dirs, parameter overrides | `-I dir`, `-G NAME=value` | parse errors / default params |
| Old Verilog keyword set | `--keyword-shim 1364-2001` | `int`, `bit`... used as names fail to parse |
| OpenSTA `report_checks` text (or ORFS log) | `--sta-report` | ranked on structure only |
| flop instance -> RTL register map | `--regs` | timing paths are not attributed to RTL |
| yosys `stat -liberty` (hierarchy kept) | `--area-report` | no area payoff |
| VCD trace and the top's scope | `--vcd`, `--vcd-scope`, `--clock` | no observed boundary labels |

## 2. Run

```sh
fw-hdl-analyze survey -f design.f --top my_top -I rtl/ -G N=4 \
    --sta-report sta.txt --regs regs.txt --area-report area.txt \
    [--vcd sim.vcd.gz --vcd-scope tb.dut] -o out/
```

Send the console output to a log file and check the exit status. It writes:

- `out/report.json`: the evidence (schema `report`; `fw-hdl-analyze schemas`).
- `out/report.md`: the same, readable. Start here.
- `out/fw_hdl_annotations.yaml`: candidate module annotations (drafts; nothing is edited).
- `out/contracts/<module>.contract.yaml`: draft boundary contracts, `facts` empty.

Other commands, same design arguments: `fw-hdl-analyze labels` (boundaries only),
`fw-hdl-analyze patterns` (raw matches), `fw-hdl-analyze model` (save the model as JSON, then
pass `--design model.json` to skip re-parsing).

## 3. Summarize for the designer

Read `report.md`, then the `report.json` records it points at. Write a short summary:

1. **Headline**: `summary` (WNS/TNS, area, flops, counts). Say which inputs were missing.
2. **Top findings** (`findings[]`, in order; at most 5): for each, the `kind`, the instances
   and their module (`file:line` from report.md), `worst_slack_ps`, and the `knob` (the
   fw-hdl lever the tool suggests). Cite `report.json#/findings/N` and the match keys.
3. **Best positive matches** (`matches[]` with `group: positive`, lowest `rank` first): the
   pattern, where, and its `fit` / `payoff` / `evidence` / `score`. A high fit with a neutral
   payoff (`detail.payoff_source: neutral`) means "good shape, no report says it matters".
4. **Where not to go**: `group: negative` (cycle-counted pins, fixed delays, multi-writer
   state) and `group: poor_fit` (register files, glue). These are reasons, not failures.
5. **Unattributed hot paths**: critical paths the tool could not map to RTL. Say so plainly;
   they may hide the real problem (often a missing `--regs` entry).
6. **Boundaries**: how many, and their labels. `unknown` is the default until a VCD or the
   designer says otherwise; boundaries named in a contract draft are the ones to confirm.
7. **Next**: name the modules in `fw_hdl_annotations.yaml` and the contract drafts, and offer
   the rtl-confirm skill for the boundaries a top finding crosses.
8. **Dataset**: if the IP is not yet in the fw-hdl analysis dataset
   (`analysis/dataset/ips/`), offer to add it: an `ip.yaml` descriptor, then
   `fw-hdl-analyze dataset run` for `baseline` and `composed-guards`, then
   `fw-hdl-analyze dataset summary` (`analysis/dataset/README.md`). Verdicts the designer
   gives on matches go in that IP's `triage.yaml`, with `by` naming the designer.

Fit criteria, in the tool's terms (don't re-derive them): a good candidate has a positive
match on a critical path (`detail.critical`), a boundary that can be made latency-tolerant,
and no negative marker on the same instances.

## Rules

- Never edit the RTL, the annotations or the contracts in this skill. Confirmation (and
  writing `facts`) is the rtl-confirm skill's job.
- Never promote a boundary label (`unknown` -> `channel`/`held`) from your own reading.
- Quote numbers exactly as the report has them (ps, um2), with their ids.
- Rerun rather than patch: the report is byte-identical for the same inputs, so a stale
  report is detectable by rerunning to a fresh directory and diffing.

## Worked example: wb_dma

From the repo root, with the test fixtures (paths as in `analysis/tests/unit/test_emit_report.py`):

```sh
W=packages/wb_dma/rtl/verilog; FX=analysis/tests/fixtures/reports/wb_dma
fw-hdl-analyze survey $(ls $W/*.v | grep -v defines) --top wb_dma_top -I $W \
    --keyword-shim 1364-2001 -G rf_addr=4\'hb -G pri_sel=2\'d1 -G ch_count=4 \
    -G ch0_conf=4\'hf -G ch1_conf=4\'hf -G ch2_conf=4\'hf -G ch3_conf=4\'hf \
    --sta-report $FX/ref_sta.txt --regs $FX/ref_regs.txt --area-report $FX/ref_area.txt \
    -o out/wb_dma > logs/survey.log 2>&1
```

The top finding is the critical path crossing the engine -> register file boundary
(`critical_path_at_boundary:0`, `u2` -> `u0`, worst slack -10809 ps), and the drafts are
contracts for `wb_dma_rf` and `wb_dma_ch_sel` (boundaries crossed by critical paths).
