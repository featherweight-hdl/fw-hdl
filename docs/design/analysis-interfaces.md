# RTL analysis: the four shared interfaces

Status: **proposed (owner review)**, 2026-12-08. Implements spec §9 of
[rtl-opportunity-analysis.md](rtl-opportunity-analysis.md); decisions and defaults are in
[rtl-analysis-plan.md](rtl-analysis-plan.md) section 4 (owner decisions D2, D3). These are the
contract between the analysis and the lowering work (S5 / zuspec-synth). They are small and can be
revised; the schemas are the source of truth.

| Interface | Schema (`analysis/src/fw/hdl/analysis/schemas/`) | Example (`analysis/tests/fixtures/interfaces/`) | Written by | Read by |
|---|---|---|---|---|
| 1. Module annotation | `annotation.schema.json` | `fw_hdl_annotations.yaml` | analysis (as a patch, `candidate` only); designer; lowering (`lowered`) | analysis, lowering |
| 2. Boundary contract | `contract.schema.json` | `wb_dma_de.contract.yaml` | analysis (`label`, `evidence`); `rtl-confirm` skill (`facts`, designer `negative`) | lowering (bind-file assertions) |
| 3. Filelist rewrite record | `filelist-rewrite.schema.json` | `fw_hdl_analysis.json` | `fw.hdl.analysis.filelist.rewrite` | lowering, flows |
| 4. Report records | `report-records.schema.json` | `report_records.json` | report parsers (yosys, OpenSTA; later DC/PrimeTime) | analysis ranking; S5 shape table |

All schemas are JSON Schema 2020-12. Human-edited files may be YAML and are validated against the
same schema (`fw.hdl.analysis.schemas.validate(name, obj)`; `fw-hdl-analyze schemas` lists them).

## 1. Module annotation

SV attribute instances on the module declaration, one per field, prefix `fw_hdl_`:

```systemverilog
(* fw_hdl_role = "candidate", fw_hdl_src = "src/fw/wb_dma_fw_pkg.sv::eng_c",
   fw_hdl_shape = "ov4", fw_hdl_contract = "contracts/wb_dma_de.contract.yaml",
   fw_hdl_region = "engine" *)
module wb_dma_de (...);
```

| Field | Required | Values |
|---|---|---|
| `role` | yes | `reference` \| `lowered` \| `candidate` |
| `src` | no | fw-hdl source, `<file>::<component>` |
| `shape` | no | shape id (e.g. `ov4`) |
| `contract` | no | path to the module's contract file |
| `region` | no | analysis region name |

- Side-file alternative (for lint that rejects unknown attributes):
  `<filelist dir>/fw_hdl_annotations.yaml`, a map `module -> {role, src, shape, contract, region}`.
  If both forms exist and disagree: error `FW-A-ANNOT-CONFLICT`.
- The analysis **emits** `candidate` annotations only as a patch (unified diff or side-file entry);
  it never edits sources. It **reads** `reference` / `lowered`; a `lowered` module, or one with an
  fw-hdl `src`, is evidence for `proven` (spec §5 row 1).

## 2. Boundary contract (`<module>.contract.yaml`, next to the SV module)

| Field | Written by | Meaning |
|---|---|---|
| `module`, `src` | analysis | module name; fw-hdl source when one exists (checked for agreement, D3) |
| `boundaries[].id` | analysis | stable `<producer port group>-><consumer>` |
| `boundaries[].signals` | analysis | signals crossing the boundary |
| `boundaries[].label` | analysis | `proven` \| `observed` \| `handshake-shaped` \| `unknown`; the tool never promotes on its own |
| `boundaries[].kind` | analysis | `channel` \| `held` \| `negative` |
| `boundaries[].facts[]` | `rtl-confirm` only | `{stmt, by: designer, date, assertion}`; the schema rejects any `by` other than `designer` |
| `boundaries[].negative` | analysis (`by: tool`) or `rtl-confirm` (`by: designer`) | `null` or `{reason: fixed-delay\|cycle-counted\|multi-writer, evidence, by}` |
| `boundaries[].evidence[]` | analysis | `{kind: structural\|trace\|report\|formal, ref}` |

The lowering side turns `facts[].assertion` into bind-file assertions (in `sim_extra.f`, below).

## 3. Filelist rewrite

- Reads/writes `.f`: one path per line, `+incdir+`, `+define+`, nested `-f`; `-v`/`-y` and
  comments pass through verbatim.
- `rewrite(filelist, substitutions: {module -> generated_path}, out_dir)` replaces only the
  line(s) whose file defines a substituted module; every other line stays byte-identical and in
  order. One `out_dir` per shape.
- Beside the output it writes `<out_dir>/fw_hdl_analysis.json` (this schema): the substitutions
  made, `report_only` paths (never added to the filelist), and `sim_extra`, the path of
  `<out_dir>/sim_extra.f` holding bind-file assertions. The synthesis filelist never references
  `sim_extra.f`.
- This module owns substitution; lowering calls it.

## 4. Report records

One document per tool run: `{provenance, summary, paths[], hier[]}`.

| Record | Fields |
|---|---|
| `provenance` | `tool, tool_version, corner, liberty, constraints {sdc, sha256}, clock_period_ps, flatten, date` |
| `summary` | `wns_ps, tns_ps, area_um2, ff_count` |
| `paths[]` (PathRecord) | `id, startpoint, endpoint, start_clock, end_clock, slack_ps, required_ps, arrival_ps, logic_depth, cells[{inst, cell_type, delay_ps, fanout}], hier_pins[] (RTL-named nets on the path, as model signal ids), attributed {module_inst, always_block_ids[], structure_ids[]} \| null, unattributed_reason? (set when attributed is null), source?` |
| `hier[]` (HierRecord) | `inst_path, module, area_logic_um2, area_ff_um2, area_mem_um2, cell_count, ff_count, power_mw {switching, internal, leakage} \| null, source?` |

- Provenance sits once at the top; a record carries its own `source` only when it differs (e.g.
  hierarchical area from a separate yosys `stat` run beside flattened OpenSTA paths).
- All times in ps, areas in µm², power in mW.
- **For the S5 owner (not edited here):** the S5 shape-table PPA columns should adopt `HierRecord`
  plus `summary` (`wns_ps, tns_ps, area_um2, ff_count`) so sky130 and DC rows compare directly
  (spec §9.4).

## 5. Trace counts (`fw-hdl-analyze traces`)

One JSON document per VCD: `{vcd, scope, clock, handshakes[]}`; one record per model handshake
(producer and consumer side each get one), sampled at each rising clock edge on pre-edge values.

| Field | Meaning |
|---|---|
| `instance, side` | as in the model handshake |
| `valid, ready, data[]` | VCD names counted (`<scope>.<instance below top>.<port>`) |
| `cycles, unknown_cycles` | edges counted; edges where valid or ready is x/z (skipped) |
| `valid_cycles, fire_cycles, stall_cycles` | valid; valid & ready; valid & !ready |
| `max_stall_run, stall_episodes` | longest run of consecutive stall edges; number of runs |
| `consumer_gaps` | !valid & !ready (consumer not ready while producer idle) |
| `held_violations, first_violation_time` | stalls whose next edge drops valid or changes data |
| `data_held_under_stall_observed` | no violation over >= 1 checked stall; null if none checked |
| `observed` | `stall_cycles >= 100` and `stall_episodes >= 20` and data held |

- The `observed` thresholds are the defaults (spec §12 open question 2), set per run with
  `--min-stall-cycles` / `--min-stall-episodes`. A boundary is labelled `observed` only from a
  record with `observed: true`.

## 6. Survey report (`report.json`, `fw-hdl-analyze survey`)

Schema `schemas/report.schema.json` (status: proposed). Written by `emit/report.py`
(`build_report`, `write_report`); canonical text = sorted keys, indent 2, floats rounded to 6
places (integral floats printed as integers), so two runs on the same inputs are
byte-identical. Run-dependent values only in `provenance` (`date` only with `--date`; inputs
recorded as `{role, name, sha256}`, no absolute paths).

| Field | Meaning |
|---|---|
| `format, version` | `fw-hdl-analysis/report`, 1 |
| `provenance` | tool, tool_version, top, params (`-G`), inputs, date |
| `summary` | wns/tns/area/ff from the reports; counts of findings per kind, matches per group, boundaries, paths |
| `findings[]` | `rank.findings.build_findings`; `id` = `<kind>:<n>`; contracts cite `report.json#/findings/N` |
| `matches[]` | scored matches best first: `key` (`<pattern>:<first signal>`, cited by findings and priors), `rank`, `group`, `fit`, `payoff`, `evidence`, `score`, `detail`, `match` |
| `boundaries[]` | every sibling/top boundary with its label and evidence |
| `shape_priors[]` | `{kind fifo_depth|arbitration|boundary_stages, value, match, pattern, instances, findings}` |
| `paths[]` | report-records path records with attribution, without `cells` |
