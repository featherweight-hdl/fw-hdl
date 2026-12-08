# fw-hdl-analysis

RTL opportunity analysis: reads existing RTL (pyslang), synthesis reports (yosys, OpenSTA) and
traces (VCD), and ranks places where the latency-insensitive procs-and-channels style would pay.
It never edits the reference RTL.

- Spec: [../docs/design/rtl-opportunity-analysis.md](../docs/design/rtl-opportunity-analysis.md)
- Plan and status: [../docs/design/rtl-analysis-plan.md](../docs/design/rtl-analysis-plan.md)
- Interfaces (annotation, contract, filelist rewrite, report records):
  [../docs/design/analysis-interfaces.md](../docs/design/analysis-interfaces.md)

## Install and test

From the repo root (`.envrc` sources `packages/packages.envrc`):

```sh
direnv exec . uv pip install --python packages/python/bin/python -e analysis   # the venv has no pip
direnv exec . fw-hdl-analyze --help
direnv exec . pytest analysis/tests > logs/analysis-tests.log 2>&1; tail -5 logs/analysis-tests.log
```

Tests marked `eda` need yosys, OpenSTA or Verilator and are skipped when the tool is missing.

## Survey a design

```sh
fw-hdl-analyze survey -f design.f --top my_top -I rtl/ -G N=4 \
    --sta-report sta.txt --regs regs.txt --area-report area.txt \
    [--vcd sim.vcd.gz --vcd-scope tb.dut] -o out/
```

Writes `out/report.json` (schema `report`, byte-identical across runs; see `fw-hdl-analyze
schemas`) and `out/report.md`: summary, top findings with `file:line` and timing path ids,
top positive matches, negative markers, poor-fit regions, unattributed hot paths, shape priors
and boundary labels. Reports are optional; without them matches are ranked on structure only.
Old Verilog may need `--keyword-shim 1364-2001`.

Beside the report, `survey` also writes drafts for the designer to confirm (it never edits
sources): `out/fw_hdl_annotations.yaml` (candidate module annotations, side-file form) and
`out/contracts/<module>.contract.yaml` (a draft boundary contract for each boundary a
critical-path finding names; `label`/`kind` are guesses, `facts` are left empty). Formats:
`docs/design/analysis-interfaces.md` sections 1 and 2.

Other commands take the same design arguments (RTL files, `-f`, or a saved model `--design`):
`model` (the design model as JSON, reusable with `--design`), `patterns` (raw pattern matches),
`labels` (block boundaries with latency-tolerance labels; `--vcd` adds observed labels) and
`traces` (per-handshake stall counts from a VCD).

An agent drives `survey` through the `rtl-survey` skill (`skills/rtl-survey/SKILL.md`), which
summarizes the report for the designer without adding to it.

## Dataset

`analysis/dataset/` aggregates surveys across IPs: per-IP descriptors, generated records (one
per top and model variant), hand triage verdicts, and a generated `summary.md` with
per-pattern precision and what each model variant moves. `fw-hdl-analyze dataset run
<ip.yaml>` and `fw-hdl-analyze dataset summary`; see
[dataset/README.md](dataset/README.md). `--variant` (on every command that loads a design)
selects a model variant for A/B runs.

`confirm` records the designer's answer about one boundary in a draft contract, in place:

```
fw-hdl-analyze confirm out/contracts/wb_dma_rf.contract.yaml --boundary 'wb_dma_de->wb_dma_rf' \
    --fact "descriptor fields stable while dma_busy" --enable dma_busy --by designer
fw-hdl-analyze confirm <contract> --boundary <id> --negative cycle-counted \
    --evidence "sampled exactly 2 cycles after go" --by designer
```

A yes appends a fact with an SVA assertion (held: `--enable`; channel: `--valid`/`--ready`);
a no sets a designer `negative`. `label` is never changed; re-running the same fact is a no-op.
The `rtl-confirm` skill (`skills/rtl-confirm/SKILL.md`) asks the designer one boundary at a time.
