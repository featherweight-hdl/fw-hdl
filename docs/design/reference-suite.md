# Reference suite and results exchange (open flow vs commercial tool)

Status: proposal, 2026-12-15. Follows from
`docs/design/synthesis-tool-issues.md` §"Approach if open-flow QoR is a
goal", step 0. A commercial tool is available in a separate environment. This
doc defines what we send there, and what comes back.

## Goals

1. **Measure the open-flow gap** per design, per timing target, and say where
   it comes from: structure vs mapping, and synthesis vs physical.
2. **Make the comparison fair and repeatable.** Same RTL, same libraries and
   cell restrictions, same constraints, same timing engine for the scores.
3. **Keep it cheap to move.** One bundle goes out and one comes back. The
   other environment needs no dfm, no Zuspec and no network access to us.
4. **Keep license-sensitive material out of the repo.** EDA licenses commonly
   restrict publishing benchmark results (so-called DeWitt clauses). Results
   stay internal, and the tool identity is recorded as an alias (see
   §Licensing).

## Principles

- **Score both sides with our STA.** The commercial run returns its
  **netlist**. On import we score it with the same OpenSTA script, liberty
  and SDC as our own F2 netlists. Area is the sum of liberty cell areas. The
  tool's self-reported numbers come back too, as a cross-check, but the
  comparison uses our scores. Otherwise we would also be measuring the
  difference between two STA engines.
- **Every returned netlist is equivalence-checked** against the suite RTL
  before its numbers count. A wrong netlist with a good number is worse than
  no data.
- **Behavioural and structured RTL as separate cases.** For arithmetic we
  ship both:
  - `beh`: plain `+` / `*`. The tool chooses the architecture (DesignWare or
    equivalent).
  - `str`: our generated prefix adder or Wallace tree.

  Comparing the four results (commercial or open, `beh` or `str`) separates
  the two gaps in `synthesis-tool-issues.md`. Commercial `beh` vs commercial
  `str` shows how good our structure choice is. Open `str` vs commercial
  `str` shows the mapping gap on a fixed structure. Open `beh` vs commercial
  `beh` is today's gap as the user sees it.
- **One format for every producer.** Results use the existing `qor.json`
  (v0 → v1, below), which was designed so that "a commercial tool is another
  task producing the same schema" (`exploration.md` §dv-flow).

## The suite

### Contents (suite v1, about 20 cases)

Picked to span the kinds of logic we generate, and to probe the known issues
(issue ids from `synthesis-tool-issues.md`).

| Group | Cases | Variants | Probes |
|---|---|---|---|
| Adders | addN W16, W32, W64 | `beh`; `str` ripple, sklansky, ks | A2 (16-bit erasure), D1/D2 |
| Multipliers | mulN W8, W16 S0; W16 S3 | `beh`; `str` array, wallace | structure vs mapping |
| Multiply-accumulate | mac16 (a*b+c), new | `beh`; `str` | carry-save merging, which yosys lacks |
| XOR networks | crc32_8; crcN | `beh` only | B2 (XOR restructuring) |
| Control / FSM | gcd | `beh` only | control logic, the C1 noise outlier |
| Interface / buffering | skid32; axireg (two configs incl. pass-through); axififo (two configs) | `beh` only | A3 (F2 area offset), control-heavy area |
| Name sensitivity | add32_ripple and two renamed copies (`__p1`, `__p2`) | `str` | B1 (pin choice by name) |
| One real block | axi_dma, or picorv32 (`picorv32-reach-plan.md`) | as is | whole-design gap; mixed logic |

All of these exist except mac16 and the real block. Each case is one top
module, flat RTL, Verilog-2005 (sv2v'd if necessary) so that any tool reads
it. Each case ships with its self-checking testbench, so the other side can
sim-check if it wants to.

### Targets

Per case and PDK, **five clock periods**:

- `T0`: below our best min period (0.7x);
- `T1`: our best min period;
- `T2`: 1.25x;
- `T3`: 2x;
- `T4`: loose (5x, area-dominated).

They come from the phase-1/2 data, frozen in the manifest. That gives an
area-delay curve per tool rather than one point. Commercial tools trade
area for delay much harder near the limit, so a single target would
misstate the gap.

### PDKs and libraries

sky130hd (tt_025C_1v80) and asap7 (the corner ORFS uses, `FF_nldm` today).
Both ship the **exact liberty files and the platform `DONT_USE` list** that
our flow uses, with sha256 hashes. Tie cells, and whether buffer insertion
on ports is allowed, are stated per PDK in the manifest. Neither tool may
use cells the other may not.

### Constraints: a portable SDC per case and target

The current harness SDC reads `ABC_CLOCK_PERIOD_IN_PS` from the environment
and calls `::sta::` commands, so it isn't portable. The suite ships plain,
static SDC, one file per (case, target), using only commands both tools
accept:

- `create_clock` on `clk` at the target period;
- a virtual clock;
- input and output delays at 20 % of the period (as today);
- **`set_driving_cell` and `set_load`**, which we don't set today, so both
  tools see the same port environment.

Units are explicit (`set_units -time ps` where accepted). Otherwise there is
one SDC per PDK, in that library's time unit.

### Tool settings (the "rules")

Stated once in the manifest. The commercial side reports any deviation in
its run record.

| Setting | Rule | Why |
|---|---|---|
| Hierarchy | flatten allowed (ORFS flattens) | match our flow |
| Retiming | off; a separate `+retime` pass on the pipelined cases only | C2: measure retiming separately |
| Clock gating, scan, DFT | off | not in our flow |
| Effort | the tool's standard high-effort timing-driven synthesis | best-effort reference |
| Physical-aware synthesis | off for stage S; allowed in stage P | keep S comparable to F2 |
| Ungroup or boundary optimisation of `keep_hierarchy` cases | per case flag | for later structure-preservation cases |

### Stages

- **S (synthesis only, required).** Mapped netlist, no wires. This is the
  counterpart of our F2. It is the cheap, clean comparison, and it is where
  all our catalogued issues sit.
- **P (placed, optional, later).** Commercial placement and optimisation vs
  our F3. It needs LEF and tech files from the PDK too. Do this only if
  stage S shows the synthesis gap is small, or explains too little of the
  whole-design gap.

### Replicates

k = 3 per (case, target) on the commercial side, using the renamed copies
`__p1`/`__p2`. We already have them, and the probe for B1 needs them anyway.
That gives the commercial tool's own noise band, which tells us how many of
our differences are real. Our side uses the phase-0 bands.

## Formats

### Suite bundle (out)

A tarball, `refsuite-v<N>.tar.gz`, plus its sha256:

```
refsuite-v1/
  suite.json                 # the manifest (below)
  RULES.md                   # the tool-settings table above, in plain words
  pdk/sky130hd/  *.lib  dont_use.txt
  pdk/asap7/     *.lib  dont_use.txt
  cases/<case_id>/
    rtl/*.v
    tb/ (tb.v, run.sh)
    sdc/<pdk>_<target>.sdc
  templates/                 # example run scripts; vendor-neutral names
  tools/refsuite.py          # stdlib-only: verify bundle, pack results, validate
  schema/qor.v1.schema.json
```

`suite.json`:

```json
{
  "schema": "refsuite/v1",
  "suite": "fwhdl-ref", "version": 1,
  "rules_sha256": "…",
  "pdks": {
    "sky130hd": {"corner": "tt_025C_1v80", "liberty": [{"file": "…lib", "sha256": "…"}],
                  "dont_use_sha256": "…", "time_unit": "ns",
                  "driving_cell": "sky130_fd_sc_hd__buf_2", "load_pf": 0.005}
  },
  "cases": [
    {"id": "addN_w32_str_ks", "top": "addN", "group": "adders",
     "rtl_style": "str", "family": "addN_w32",
     "rtl": [{"file": "rtl/addN.v", "sha256": "…"}],
     "rtl_sha256": "…",
     "pdks": ["sky130hd", "asap7"],
     "targets_ps": {"sky130hd": {"T0": 3780, "T1": 5405, "T2": 6756, "T3": 10810, "T4": 27025},
                     "asap7":    {"T0": 416, "T1": 594, "T2": 743, "T3": 1188, "T4": 2970}},
     "replicates": ["", "__p1", "__p2"],
     "stages": ["S"],
     "flags": {"retime_pass": false}}
  ]
}
```

`family` links the `beh` and `str` cases of one function, so the report can
build the four-way comparison. `rtl_sha256` is the same RTL hash the explore
DB keys on, so imported results land on the existing variants.

### Results bundle (back)

`refresults-<suite>-v<N>-<alias>-<date>.tar.gz`, produced by
`refsuite.py pack`:

```
results.json                       # index: suite id+version, alias, list of runs
runs/<case>/<pdk>/<target>/<rep>/
  qor.json                         # qor/v1, as reported by the tool (self-scored)
  netlist.v                        # mapped netlist, liberty cells only
  run.log.sha256                   # hash only; logs stay in the other environment
```

`refsuite.py pack` validates every `qor.json` against the schema, checks
that each netlist's module and port list match the case, and refuses a
bundle with missing runs unless they are marked `status: error`.

### qor.json v1 (changes from v0)

Additive, so v0 producers stay valid as v1 with defaults:

| Field | Meaning |
|---|---|
| `schema: "qor/v1"` | |
| `run.source` | `open` or `reference` |
| `run.tool_alias` | e.g. `ref-A`; the real tool and version go in `run.tools`, which the importer moves to a private side file (§Licensing) |
| `run.suite` | `{id, version, case_id, target, replicate}` |
| `run.scored_by` | `self` (the producing tool's STA) or `opensta-rescore` (our import) |
| `run.dont_use_sha256`, `run.rules_sha256` | so mismatched setups can't be compared silently |
| `run.deviations` | list of free-text departures from RULES.md |
| `netlist_sha256` | ties the numbers to the netlist |
| `equivalence` | `{method, result: pass, fail or unknown, tool}`, filled on import |
| `area_breakdown_um2` | `{comb, seq, buf_inv}`: shows buffering differences (A3) quickly |
| `critical_path` | `{startpoint, endpoint, levels, cells: [..]}`: the top path, for diagnosis |
| `runtime_s` | tool wall time |

## Import and comparison (our side)

`refsuite import <bundle>` (a zuspec-synth `explore` subcommand):

1. Check the bundle hash, suite id and version, and every RTL, liberty and
   rules hash in the run records against the manifest.
2. **Equivalence.** yosys `equiv`/eqy, or SBY, on returned netlist vs suite
   RTL, using the liberty cells' functions. A fail marks the run invalid.
3. **Rescore.** Run our OpenSTA script and liberty area sum on the netlist.
   Write a second `qor.json` with `scored_by: opensta-rescore`.
4. Load both into the explore DB as evaluations at a new rung, **R-S**
   (reference, stage S), keyed on the same RTL hash. Netlists go under
   `explore/refresults/` (gitignored), never into git.
5. Run our own flow on the same (case, pdk, target, replicate) grid with the
   same portable SDCs, so the open side is scored from identical inputs.
   Existing F2 rows don't count: they use the old SDC, which has no drive or
   load.

`refsuite compare` writes `explore/results/refsuite-v<N>.md`:

- per case and PDK: area-delay curves for both tools (the median of k), the
  noise bands, and the ratio at each target (area, achieved period);
- per family: the four-way table (`beh`/`str` x open/reference). It reports
  the structure gap and the mapping gap separately;
- a self-score vs rescore check per reference run, i.e. how well the two
  STAs agree;
- the issue probes: A2, A3, B1, B2 cases, each with a one-line verdict.

## Licensing and handling

- Check the commercial tool's license for benchmarking and publication terms
  before the first run. Until that's done, assume results are internal only.
- Store the tool as an alias (`ref-A`) in everything under git and in the
  DB. Keep the alias → tool and version mapping in one file outside the
  repo.
- Returned netlists are our RTL mapped onto open liberty, so nothing
  proprietary is in them. Keep them out of git anyway: they are bulky and
  regenerable. Raw tool logs stay in the other environment; we keep only
  their hashes.

## Work plan

| Step | What | Done when |
|---|---|---|
| R1 | Portable SDC generator (clock, virtual clock, I/O delay, drive, load) per (case, pdk, target); check that OpenSTA gives the same slack as the harness SDC when drive and load are zero | identical WNS on gcd, addN at three targets |
| R2 | qor/v1 schema in liborfs; v0 docs validate as v1 | schema + tests |
| R3 | Case set: add `beh` variants for addN/mulN, mac16 and the real block; sv2v-flatten every case; freeze the targets from phase 1/2 data (after the 2.0 rerun) | `suite.json` lists ~20 cases; every case's tb passes on its RTL |
| R4 | `refsuite.py` (stdlib-only): `verify`, `pack`, `validate`; bundle builder | round trip on a fake results bundle made from our own F2 netlists |
| R5 | Run-script templates for the reference side (vendor-neutral) | reviewed by whoever runs the tool |
| R6 | Import: equivalence, rescore, DB at rung R-S | our own F2 netlists imported as `ref-self` reproduce their F2 numbers exactly |
| R7 | Our flow on the grid; `compare` report | `explore/results/refsuite-v1.md` from a self-vs-self run shows ratios ~1.0 within noise |
| R8 | Ship v1; import the reference results; write the gap report | the report answers step 0's three questions |

R6/R7 use a **self-vs-self dry run**: our own netlists, packed as if they
were reference results. It tests the whole loop before spending any time on
the commercial tool.

## Open questions

- Which commercial tools are available: synthesis only, or P&R too (stage P)?
- Can netlists leave that environment? If not, the import has to rely on
  self-scores, and fairness drops a lot. Then the alternative is to ship our
  OpenSTA script to run there.
- How many runs is reasonable there? v1 at full size is 20 cases x 2 PDKs
  x 5 targets x 3 replicates, about 600 synthesis runs, mostly seconds each.
  Cutting to k = 1 on non-probe cases brings it to ~250.
