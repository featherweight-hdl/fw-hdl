# Analysis dataset

Survey results from `fw-hdl-analyze`, aggregated across IPs so pattern quality and modelling
choices can be judged on more than one design. Each IP we analyze adds a descriptor, its
records and, as its matches are judged, triage verdicts. [`summary.md`](summary.md) rolls all of
them up.

```
ips/<ip>/ip.yaml                       descriptor (hand-written)
ips/<ip>/triage.yaml                   verdicts on match keys (hand-written, optional)
ips/<ip>/records/<top>@<variant>.json  one survey, aggregated (generated)
ips/<ip>/reports/                      timing reports when nowhere else holds them (gzip)
summary.md                             all IPs (generated)
```

Current IPs: `wb_dma` (acceptance design, with timing), `wb_conmax`, `verilog-axi` (45 records:
all 35 tops, with register slices and the DMA also at chosen parameters; 9 with timing).

## Adding or refreshing an IP

```sh
# 1. descriptor: ips/<ip>/ip.yaml (see below)
# 2. records, once per model variant
fw-hdl-analyze dataset run analysis/dataset/ips/<ip>/ip.yaml [--src <checkout>] [--top T]
fw-hdl-analyze dataset run analysis/dataset/ips/<ip>/ip.yaml --variant composed-guards
# 3. verdicts as matches are judged: ips/<ip>/triage.yaml
# 4. roll up
fw-hdl-analyze dataset summary            # writes analysis/dataset/summary.md
```

Records hold no paths or dates and are byte-identical across runs. A diff in a record is a
change in the tool (re-run every IP after a pattern or ranking change, and the diff is its
effect) or in the inputs (`inputs.rtl_sha256`, `inputs.reports`). Re-run both variants of
every IP after a tool change.

The source is not copied here. `source.package` names an ivpm package under
`$IVPM_PACKAGES`. Otherwise pass `--src` with a checkout of `source.repo` at
`source.commit`.

## ip.yaml

```yaml
ip: verilog-axi                      # directory name under ips/
source:
  repo: https://github.com/alexforencich/verilog-axi
  commit: 516bd5dadc3365b7f9e225d2af8fe0b8d804fe53
  license: MIT
  package: null                      # ivpm package name, if fetched by ivpm.yaml
rtl:
  dir: rtl                           # under the source root
  files: ["*.v"]                     # globs under dir (default *.v, *.sv)
  exclude: []                        # file-name globs
  incdirs: ["."]                     # under dir (default ".")
  keyword_shim: null                 # e.g. "1364-2001" for a port named `int`
tops:
  - top: axi_dma
    params: {}                       # -G overrides
    name: axi_dma                    # optional, default the top: record file name and the
                                     # summary's row; needed when one top appears twice
    reports:                         # optional; relative to this file, or to --reports
      sta: reports/axi_dma/ref_sta.txt.gz
      regs: reports/axi_dma/ref_regs.txt.gz
      area: reports/axi_dma/ref_area.txt.gz
```

Report files may be gzip (`.gz`). Store reports under `ips/<ip>/reports/` only when they have
no other home, gzipped, with a `PROVENANCE.md` giving the flow that made them. wb_dma's are
the acceptance fixtures, which already have a home.

## Records

Schema `dataset-record` (`fw-hdl-analyze schemas`). The fields:
- `source`, `params`, `tool_version`, and `inputs` digests;
- `design` sizes (instances, modules, blocks, registers, handshakes, memories);
- `timing` (WNS, TNS, paths, area, flops; null without STA);
- `boundaries` by label;
- `counts` of matches (group -> pattern) and findings (kind);
- `matches`: every scored match in rank order, with `key`, `group`, `pattern`, `score`,
  `module` (of its first instance), `count` (folded copies) and `slack_ps`;
- `findings`, except `slack_histogram`.

Keys are not unique within a top: the same key on several matches is the same shape.

**Protocol kits.** Records are made with the shipped kits
(`analysis/src/fw/hdl/analysis/kits/`: `rv`, `axi4`, `axi4l`, `axi4s`), which change them in
three ways (measured in [docs/kit-results.md](../../docs/kit-results.md)):
- Kit ports are channels, never `pin_interface`. Kit channels count under the structural
  `unknown` label in `boundaries`; the kit typing shows in boundary reports and contracts.
- Register stages and FIFOs fold per channel: one AXI AW slice is one `handshake_register`
  match, keyed by the channel's valid (`...s_axi_awvalid`), not one per payload port.
- A clock-crossed handshake is a `cdc_channel` match, not a `fixed_delay` negative.

The wb_dma and wb_conmax records are byte-identical with and without the kits.

## Model variants

`--variant` selects a model variant (`analysis/src/fw/hdl/analysis/model/variants.py`), an
alternative reading of the RTL whose effect on ranking is still being measured:
- `baseline` is the default model.
- `composed-guards` lets every pattern see guards composed through two-process `x_next`
  comb blocks. Today only the handshake detectors use them; see follow-up 4 in
  [docs/analysis/verilog-axi.md](../../docs/analysis/verilog-axi.md).

The summary's "Variants against baseline" section lists what each variant moves in or out
of a top 10, with verdicts. That is the evidence for promoting a variant to the default or
dropping it.

## triage.yaml

```yaml
verdicts:
  - {key: "held_read:wb_dma_top.u2.adr0", verdict: tp, by: expected.yaml, date: 2026-12-08,
     note: "held_config"}
  - {match: "pin_interface:.*axi*", verdict: fp, by: verilog-axi.md, date: 2026-12-08,
     tops: [axi_dma], note: "AXI channels are latency-insensitive"}
```

- **Fields:** `key` (exact) or `match` (an `fnmatch` glob, case-sensitive; `[` starts a
  character class, so use `key` for keys with `[0]`). `tops` limits an entry to those tops.
  An exact key wins over a glob, and otherwise the first glob that matches wins.
- **Verdicts:**
  - `tp`: real and worth acting on (for poor-fit and negative markers: a correct
    classification);
  - `noise`: real but of no value;
  - `fp`: wrong.
- **Provenance:** `by` names who or what judged it (a person, or a document holding the
  argument), and `note` says why in a line.

The summary's precision is tp over labelled matches, per pattern. "Stale verdicts" lists
entries that no longer label any match, after a tool change or a typo.
