# Reference suite and results exchange (open flow vs commercial tools)

Status: proposal, 2026-12-15. Follows from
`docs/design/synthesis-tool-issues.md` §"Approach if open-flow QoR is a
goal", step 0.

Situation (decided 2026-12-15):

- Commercial synthesis **and P&R** are available, in a separate environment.
- **Netlists and layouts cannot leave that environment.** Only results can,
  so our scoring and checking scripts have to run there.
- The run budget depends on run times, so it is set after a pilot (§Run
  budget).

## Goals

1. **Measure the open-flow gap** per design and timing target, and say where
   it comes from: structure vs mapping, and synthesis vs placement vs
   routing.
2. **Make the comparison fair and repeatable.** Same RTL, libraries, cell
   restrictions, constraints and floorplan. Our tools compute the scores.
3. **Keep it cheap to move.** One bundle goes out, which includes our
   scoring kit. A small results bundle comes back.
4. **Keep license-sensitive material out of the repo** (§Licensing).

## Principles

- **Our scoring kit runs on both sides.** We ship a pinned, self-contained
  kit (yosys, OpenSTA, OpenROAD with OpenRCX, iverilog, Python scripts). It
  scores every netlist and layout from either tool the same way:
  - timing: OpenSTA, same script, liberty and SDC;
  - area: liberty cell-area sum;
  - after routing: parasitics extracted by OpenRCX with the PDK's rules.

  The tools' own reports come back too, but only as a cross-check. That way
  we compare tools, not timing engines or extractors.
- **Every result is checked for function before it counts.** The check runs
  in that environment, by the kit or the local LEC tool (§Correctness).
- **Behavioural and structured RTL as separate cases.** Each arithmetic case
  ships as `beh` (plain `+` / `*`; the tool chooses the architecture) and as
  `str` (our generated structure). The four-way comparison (open vs
  reference, `beh` vs `str`) separates the structure gap from the mapping
  gap.
- **Same starting floorplan for P&R.** We ship a floorplan DEF with the die,
  core, rows, tracks and pin positions. Both P&R flows start from it.
- **One format for every producer.** Results use `qor.json` v1 (below), the
  additive successor of `qor/v0`.
- **Diagnostics travel instead of netlists.** Since we can't inspect their
  netlists, the kit extracts what we need for diagnosis: top paths with
  cells and per-stage delays, a cell histogram by function, an area
  breakdown, buffer counts and fanout statistics. Netlists stay there,
  indexed by hash, so we can send a new kit script later to answer a
  follow-up question.

## The suite

### Contents (suite v1, 35 cases)

Picked to cover the kinds of logic we generate, and to probe the known
issues (ids from `synthesis-tool-issues.md`).

| Group | Cases | Count | Probes |
|---|---|---|---|
| Adders | addN W16, W32, W64 x {`beh`, `str` ripple, sklansky, ks} | 12 | A2, D1, D2 |
| Multipliers | mulN {W8 S0, W16 S0, W16 S3} x {`beh`, `str` array, wallace} | 9 | structure vs mapping |
| Multiply-accumulate | mac16 (a*b+c, new) x {`beh`, `str`} | 2 | carry-save merging |
| XOR networks | crc32_8, crcN | 2 | B2 |
| Control / FSM | gcd | 1 | control logic; C1 noise outlier |
| Interface / buffering | skid32; axireg x2 (incl. pass-through); axififo x2 | 5 | A3; control-heavy area |
| Name sensitivity | add32_ripple, `__p1`, `__p2` | 3 | B1 |
| One real block | axi_dma or picorv32 | 1 | whole-design gap |

Each case is a single top module of flat Verilog-2005 RTL (sv2v'd where
needed), with its self-checking testbench. Everything exists except mac16
and the real block.

**Tier tags** (used by §Run budget):

- `probe`: the cases that test a catalogued issue, plus one `beh`/`str`
  pair per family. About 14 cases.
- `core`: everything else.
- `P`: the cases that also go through P&R: the real block, axififo,
  axireg, gcd, mulN W16 `beh`/`str` wallace, addN W32 `beh`/`str` ks,
  crc32_8, mac16 `beh`. 10 cases.

### Targets

Five clock periods per case and PDK:

| Target | Period |
|---|---|
| `T0` | 0.7x our best min period |
| `T1` | our best min period |
| `T2` | 1.25x |
| `T3` | 2x |
| `T4` | 5x (area-dominated) |

All are frozen in the manifest from the phase-1/2 data, after the 2.0 rerun.

### PDKs, libraries, physical data

sky130hd (tt_025C_1v80) and asap7 (the ORFS corner). For each PDK the
bundle carries:

- the exact liberty files, the platform `DONT_USE` list and tie cells;
- for P&R: the tech LEF and cell LEF, the min and max routing layers, the
  OpenRCX rules, and the CTS buffer list and root buffer;
- all of it with sha256 hashes.

### Constraints: a portable SDC per case and target

Static SDC using commands both tools accept: clock, virtual clock, I/O
delays at 20 % of the period, **`set_driving_cell` and `set_load`**, and
explicit units. P&R also gets clock uncertainty and a max-transition cap,
taken from the ORFS platform defaults.

### Floorplan (stage P)

One floorplan DEF per (case, PDK). It is generated by our flow at the
case's ORFS utilization (axireg 8 %, others 40 %). It holds the die and core
areas, rows, tracks, I/O pin placement, and tap/endcap cells where the PDK
needs them. Both flows must keep the die and the pins. Power grid: use the
ORFS PDN config. The reference side builds an equivalent grid and reports
it as a deviation if it differs.

### Tool settings (the "rules")

| Setting | Rule | Why |
|---|---|---|
| Hierarchy | flatten allowed | match ORFS |
| Retiming | off; a separate `+retime` pass on pipelined cases only | C2: measured on its own |
| Clock gating, scan, DFT | off | not in our flow |
| Synthesis effort | the tool's standard high-effort, timing-driven mode | best-effort reference |
| Physical-aware synthesis | off in stage S; allowed in stage P | keeps S comparable to our F2 |
| P&R flow | place, CTS, route, post-route optimisation; no ECO by hand | comparable to ORFS F4 |
| Hold fixing | on (both sides) | ORFS repairs hold |
| Antenna and fill | antenna repair on; no fill | fill is noise for QoR |

### Stages

| Stage | Reference side | Our side | Scored at |
|---|---|---|---|
| S | synthesis, mapped netlist | F2 (ORFS synth) | kit STA, no wires |
| P-place | placement + optimisation, from the floorplan DEF | F3 | kit STA, placement-estimated parasitics |
| P-route | CTS + route + post-route optimisation | F4 | kit STA, OpenRCX parasitics, propagated clocks; plus DRC count |

Two cross-checks show how much of a difference comes from our scoring
rather than from the tool: P-route is also scored with the reference
extractor's SPEF, and every stage is also scored by the tool's own STA.
This is the self vs kit difference.

### Replicates

k = 3 using the renamed copies (`__p1`/`__p2`), only where the budget
allows (§Run budget). They give each tool's noise band, which tells us
how many differences are real.

## Correctness

A result counts only if its netlist matches the suite RTL. Check in this
order, all inside that environment:

1. **The commercial LEC tool**, if available there (RTL vs netlist). It
   handles multipliers, which open equivalence checkers often can't finish.
   Its pass/fail and a tool alias go into `equivalence`.
2. Otherwise **the kit's yosys equivalence check** (`equiv`/eqy), with a
   time limit.
3. Otherwise, or on timeout, **gate-level simulation** of the case
   testbench (iverilog with the PDK's cell Verilog models), corners plus
   random vectors. It is recorded as `method: sim`, a weaker guarantee.

Post-route netlists (with CTS buffers and hold cells) go through the same
check.

## Formats

### Suite bundle (out)

```
refsuite-v1/
  suite.json                  # manifest (below)
  RULES.md                    # the settings table, in plain words
  pdk/<pdk>/  lib/ lef/ rcx/ dont_use.txt  pdn.tcl  cts.json
  cases/<case>/
    rtl/*.v   tb/
    sdc/<pdk>_<target>.sdc
    fp/<pdk>.def              # P cases only
  templates/                  # example synthesis and P&R scripts; vendor-neutral names
  kit/                        # scoring kit (below)
  schema/qor.v1.schema.json
```

**Scoring kit.** It comes in two forms, depending on what that environment
allows:

- an **Apptainer/Docker image** with pinned yosys, OpenSTA, OpenROAD,
  iverilog and Python;
- or a **source build script** for the same pinned versions.

Its entry point is `refkit`:

| Command | What it does |
|---|---|
| `refkit verify` | checks the bundle hashes |
| `refkit score --case C --pdk P --target T --stage S\|P-place\|P-route --netlist N [--def D] [--spef X]` | equivalence or simulation check, STA, area, diagnostics → `qor.json` |
| `refkit self --report-json J` | merges the tool's own numbers (written by the template scripts as a small neutral JSON) into the same `qor.json` as `scored_by: self` |
| `refkit pack` | validates everything and writes the results bundle |

We run the **same kit on our own netlists**. Then both sides' scores come
from identical code and identical versions.

`suite.json` (abridged):

```json
{
  "schema": "refsuite/v1", "suite": "fwhdl-ref", "version": 1,
  "rules_sha256": "…", "kit": {"version": "1.0", "image_sha256": "…"},
  "pdks": {"sky130hd": {"corner": "tt_025C_1v80", "time_unit": "ns",
                         "liberty": [{"file": "…", "sha256": "…"}], "lef": […],
                         "dont_use_sha256": "…", "driving_cell": "sky130_fd_sc_hd__buf_2",
                         "load_pf": 0.005, "route_layers": ["met1", "met5"]}},
  "cases": [
    {"id": "addN_w32_str_ks", "top": "addN", "group": "adders", "family": "addN_w32",
     "rtl_style": "str", "rtl_sha256": "…", "tiers": ["probe", "P"],
     "pdks": ["sky130hd", "asap7"],
     "targets_ps": {"sky130hd": {"T0": 3780, "T1": 5405, "T2": 6756, "T3": 10810, "T4": 27025}},
     "replicates": ["", "__p1", "__p2"],
     "floorplan": {"sky130hd": {"file": "fp/sky130hd.def", "util_pct": 40}}}
  ]
}
```

`rtl_sha256` is the explore DB's RTL hash, so imported results attach to the
existing variants.

### Results bundle (back)

```
results.json                                   # suite id+version, tool alias(es), kit version, run index
runs/<case>/<pdk>/<target>/<rep>/<stage>/
  qor.kit.json                                 # scored_by: kit
  qor.self.json                                # scored_by: self
  qor.kit_refspef.json                         # P-route only: kit STA on the reference SPEF
```

Results only: no netlists, DEFs, SPEFs or logs. Each record carries
`netlist_sha256` (and `def_sha256`), so a follow-up question can name the
exact artifact kept in that environment.

### qor.json v1 (additive over v0)

| Field | Meaning |
|---|---|
| `schema: "qor/v1"` | |
| `run.source` | `open` or `reference` |
| `run.tool_alias` | e.g. `ref-A`; the real tool and version are kept outside the repo |
| `run.suite` | `{id, version, case_id, target, replicate, stage}` |
| `run.scored_by` | `kit`, `self` or `kit_refspef` |
| `run.kit_version` | version of the kit that scored the run |
| `run.dont_use_sha256`, `run.rules_sha256`, `run.floorplan_sha256` | so mismatched setups can't be compared silently |
| `run.deviations` | free-text list of departures from RULES.md |
| `run.runtime_s` | tool wall time for the stage (and kit time separately) |
| `netlist_sha256`, `def_sha256` | identify the artifact kept in that environment |
| `equivalence` | `{method: lec, yosys or sim, result: pass, fail or unknown, detail}` |
| `area_breakdown_um2` | `{comb, seq, buf_inv, clock_tree, hold}` |
| `cell_histogram` | counts by function class (adder/FA, mux, xor, nand/nor, aoi/oai, inv/buf, dff, other) and by drive strength |
| `paths` | top 10 setup paths: start, end, slack, levels, and per stage `[cell, arc, delay_ps, fanout]` |
| `hold_wns_ps`, `hold_tns_ps` | stage P |
| `wirelength_um`, `drc_count`, `clock_skew_ps`, `utilization_pct` | stage P |

## Import and comparison (our side)

`refsuite import <bundle>` (zuspec-synth `explore`):

1. Check the suite id and version, the kit version, and every hash in the
   run records against the manifest. Refuse a mismatch.
2. Load all records into the explore DB as evaluations at new rungs **R-S,
   R-P-place and R-P-route**, keyed on the case's RTL hash. A run with
   `equivalence.result` other than `pass` is stored but flagged invalid.
3. Run our flow on the same grid, with the same SDCs and floorplans and the
   same kit. Existing F2-F4 rows don't count: they use the old SDC, which
   has no drive or load, and a different floorplan.

`refsuite compare` writes `explore/results/refsuite-v<N>.md`:

- per case and PDK: area-delay curves per tool and stage (the median of k),
  with the noise bands;
- per family: the four-way `beh`/`str` x open/reference table, giving the
  structure gap and the mapping gap;
- stage attribution: how the gap changes from S to P-place to P-route;
- the scoring cross-checks: kit vs self, and OpenRCX vs reference SPEF;
- the issue probes: A2, A3, B1, B2, each with a one-line verdict;
- cell histograms and top paths side by side wherever the gap exceeds
  noise.

## Run budget

Run times decide the budget, so it starts with a pilot.

**Pilot: 32 reference runs, plus a kit check.** 4 cases (addN W32 `beh`,
mulN W16 `beh`, gcd, axififo) x 2 PDKs x 2 targets (T1, T3) x stages {S,
P-route}. It measures the per-run time of each stage on each PDK, plus kit
time. The equivalence check on mulN shows whether multipliers need the
commercial LEC tool. The pilot also shakes out the templates and the kit
install in that environment.

**Then choose a tier.** The run counts are fixed. Time is
runs x per-run time / parallel licenses:

| Tier | What | Stage-S runs | Stage-P runs |
|---|---|---|---|
| 1 | `probe` cases, T0/T1/T3, k = 1; `P` cases at T1/T3 | 14 x 2 x 3 = 84 | 10 x 2 x 2 = 40 |
| 2 | all 35 cases, 5 targets, k = 1; `P` cases at T0/T1/T3 | 350 | 60 |
| 3 | tier 2 + k = 3 on `probe` cases | 350 + 280 = 630 | 60 + 40 (k = 3 on 5 `P` probe cases at T1/T3) = 100 |

As a guide only, before the pilot: if stage S takes ~2 min and P-route
~15 min per small block on one license, tier 1 is ~13 h and tier 2 ~27 h.
Most of that is P&R. If P&R is slow, cut P to the real block plus 3 others
before cutting anything in S.

## Licensing and handling

- Before the first run, check each tool's license for benchmarking and
  publication terms. Until that's done, results are internal only.
- Under git and in the DB, tools appear only by alias (`ref-A`, `ref-B`).
  The alias → tool and version mapping lives in one file outside the repo.
- The results bundle holds only numbers, cell names from open libraries,
  and hashes. Confirm with whoever runs the environment that this may
  leave it.

## Work plan

| Step | What | Done when |
|---|---|---|
| R1 | Portable SDC generator (clock, virtual clock, I/O delay, drive, load, uncertainty, max transition) | OpenSTA gives the same WNS as the harness SDC with drive and load set to zero, on gcd and addN at 3 targets |
| R2 | qor/v1 schema in liborfs; v0 docs validate as v1 | schema + tests |
| R3 | Floorplan DEF export per (case, PDK) from our flow; our F3/F4 accept it as input | our P&R from the exported DEF matches our normal flow within noise |
| R4 | Scoring kit: `refkit score/self/pack/verify`, the diagnostics (paths, histogram, breakdown), pinned image + source build | the kit scores our own F2/F3/F4 netlists and reproduces our existing numbers when given the harness SDC |
| R5 | Case set: `beh` variants, mac16, the real block, sv2v-flattened; targets frozen after the 2.0 rerun | ~35 cases in `suite.json`; every tb passes |
| R6 | Vendor-neutral template scripts (synthesis, P&R) that write the neutral self-report JSON | reviewed by whoever runs the tools |
| R7 | Import + compare, tested with a **self-vs-self dry run**: our own results packed as `ref-self` | the report shows ratios ~1.0 within noise |
| R8 | Pilot bundle out → results back → choose a tier | pilot report with per-stage run times |
| R9 | Ship the chosen tier; write the gap report | the report answers step 0's three questions |

R1-R5 and R7 need nothing from the other environment, so they can start now.

## Open questions

The full questionnaire for the reference environment is
`docs/design/reference-env-questions.md`. The main ones:

- What can run in that environment: containers (Apptainer/Docker), or only
  a source build? Linux? Is there network access, for fetching sources?
- Is a commercial LEC tool available there?
- Who runs the bundle there: us, with access, or someone else? This decides
  how much the templates and `RULES.md` must spell out.
- How many parallel licenses for synthesis and for P&R?
