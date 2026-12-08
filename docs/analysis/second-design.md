# Second design: wb_conmax triage

The second design run through `fw-hdl-analyze survey` is the OpenCores `wb_conmax` Wishbone
crossbar (8 masters x 16 slaves; `packages/wb_conmax/rtl/verilog`, top `wb_conmax_top`,
default parameters, so every `pri_sel` is 2). Nothing about it was tuned for: no ground truth,
no STA/area reports, no trace. Plan M8 asks for a hand triage only: patterns are not fixed past
what the triage shows to be wrong. Here every false positive is recorded as a follow-up
instead, because each fix is a ranking or folding change that the owner should decide on.

Rerun (environment as in the repo README; ~2 s):

```
W=packages/wb_conmax/rtl/verilog
fw-hdl-analyze survey $(ls $W/*.v | grep -v defines) --top wb_conmax_top -I $W \
    --keyword-shim 1364-2001 -o /tmp/conmax_out
```

Smoke check: `python -m pytest analysis/tests/wb_conmax/test_smoke.py`.

## What the survey reports

322 boundaries (all `unknown`: no trace), 218 matches, 0 findings (no timing report).
Grouped by pattern and module, the 218 matches are only seven distinct shapes:

| Ranks | Count | Match | Score | Verdict |
|---|---|---|---|---|
| 0-31 | 32 | `arbiter` round robin, `wb_conmax_arb`: `sN.arb` and `sN.msel.arb0` (arb0-arb3 folded, `count` 4) | 0.18 | true positive; half are dead logic |
| 32-48 | 17 | `wide_mux`: `sN.wb_addr_o` (8 masters by `mast_sel`), `rf.rf_dout` | 0.144 | true positive (sN); `rf` is the register file's read mux |
| 49-64 | 16 | `replicated_logic`: 8 x `wb_conmax_pri_dec` in `sN.msel.pri_enc` | 0.12 | technically true, no value |
| 65-192 | 128 | `cross_boundary_waste`: `mJ.sN_cyc_o` -> `sN.mJ_cyc_r` | 0.08 | false positive |
| 193-208 | 16 | poor fit `glue`: `wb_conmax_pri_dec` | 0.014 | correct |
| 209 | 1 | poor fit `mmio_regfile`: `rf` (16 conf registers) | 0.011 | correct |
| 210-217 | 8 | poor fit `pin_interface`: `mJ_ack_o` from `mJ_cyc_i`/`stb_i` | 0.011 | correct |

## Top-10 positives

All ten are `arbiter` on `wb_conmax_top.s0`, `s1`, `s10`, `s11`, `s12` (sorted by name):
`sN.arb.state` and `sN.msel.arb0.state`, five slaves x two instances.

- **`wb_conmax_arb` is a real round-robin arbiter: true positive.** `wb_conmax_arb.v:100-112`
  holds a 3-bit grant `state` over 8 requests; it moves on when the granted request drops or
  `next` is set, checks the others in rotating order, and parks on the last grant. That is the
  shape the pattern looks for, and a procs + channels model would express it as a library
  arbiter in front of a shared slave port. `msel.arb0`-`arb3` (one arbiter per priority level,
  `wb_conmax_msel.v:189-219`) are folded into one match with `count` 4, as designed.
- **Half of the 32 rows are dead logic: false positive by reachability.** In `wb_conmax_slave_if`
  (`wb_conmax_slave_if.v:256-287`) both a plain arbiter `arb` and the priority selector `msel`
  are built, and `mast_sel = (pri_sel == 2'd0) ? mast_sel_simple : mast_sel_pe`. With the
  default `pri_sel` = 2 the plain `arb` drives nothing, and synthesis removes it. The tool folds
  constant conditions on register write paths, but not a parameter-constant select in a
  continuous assign, so it reports `sN.arb` as live. (With `pri_sel` = 0 it is the other way
  round: `msel` is dead.)
- **The top 10 is one finding, repeated.** Ranking scores each instance on its own and does not
  group identical matches in copies of one module, so one arbiter (in its two forms) takes all
  ten places for slaves 0, 1, 10, 11, 12, and the 16 copies of every other shape bury the rest.
  A designer reading the top 10 learns about one module of the eight.

## Below the top 10

- **`wide_mux` on `sN.wb_addr_o` (ranks 32-47): true positive.** The slave port muxes address,
  data, select and `we` from 8 masters by `mast_sel` (`wb_conmax_slave_if.v:294-360`): the
  grant-selected mux that a channel per master would replace. It belongs with the arbiter as
  one finding (arbiter + the mux its grant drives).
- **`wide_mux` on `rf.rf_dout` (rank 48): true but misleading.** It is the read mux of the
  register file that is also (correctly) poor fit `mmio_regfile`. A positive inside a poor-fit
  region should not rank above it on its own.
- **`replicated_logic` on `wb_conmax_pri_dec` (ranks 49-64): technically true, no value.** The
  8 copies are 91% of `pri_enc`'s bits, but each copy is 12 bits of stateless decode, and the
  same instances are poor fit `glue` at ranks 193-208. The two verdicts contradict each other.
- **`cross_boundary_waste` on `mJ.sN_cyc_o` -> `sN.mJ_cyc_r` (ranks 65-192, 8 x 16): false
  positive.** `sN_cyc_o` is a register in the master interface (`wb_conmax_master_if.v:484-502`)
  and `mJ_cyc_r <= mJ_cyc_i` re-registers it in the slave interface with no logic between, which
  is what the pattern tests. But `wb_cyc_o = mJ_cyc_i & mJ_cyc_r` (`wb_conmax_slave_if.v:388-400`)
  uses both the stage's input and its output: it is a deliberate one-cycle qualify (a new cycle
  reaches the slave one clock late), not a stage that could be dropped. The pattern should not
  match a register whose output is combined with its own D input.

## Overlooked opportunities

- **The 16 slave interfaces and 8 master interfaces are not reported as replicated.** The top is
  almost entirely 16 x `wb_conmax_slave_if` + 8 x `wb_conmax_master_if` + `rf`, the clearest
  replicated structure in the design, and the natural procs + channels rewrite (one slave-port
  proc and one master-port proc, generated N times, joined by channels). `replicated_logic`
  tests each module's share of the parent separately against `MIN_FRACTION` = 0.5; neither
  module alone reaches half of the top by bit count (guess: not measured).
- **The crossbar itself is not named.** Master-side address decode (`slv_sel`) feeding slave-side
  arbitration + mux is a crossbar; the tool sees its parts (arbiter, wide_mux) per instance but
  has no pattern joining them across the master/slave boundary.

## Verdict

The survey runs unmodified on an unfamiliar design and its per-match verdicts are mostly right
(arbiter, slave muxes, all poor-fit and pin markers). It is let down by three things, none of
which were visible on wb_dma (one instance of everything): ranking does not group replicated
copies, dead logic behind a parameter-constant select is reported as live, and
`cross_boundary_waste` mistakes a deliberate qualify register for a wasted stage. No pattern or
ranking was changed in this triage.

## Follow-ups recorded

1. Ranking: group matches with the same pattern, module and relative path across copies of one
   module into one row (with the instance count), so replication cannot fill the top 10.
2. Model: fold parameter-constant selects in continuous assigns (`(pri_sel == 0) ? a : b`) and
   drop matches whose results reach no output.
3. `cross_boundary_waste`: do not match a register whose output is combined with its own D input
   (a qualify/edge stage); needs a near-miss fixture modelled on `wb_conmax_slave_if.v:388`.
4. Suppress or demote positives inside a poor-fit region (`rf.rf_dout` in `mmio_regfile`,
   `replicated_logic` over `glue`).
5. `replicated_logic`: consider the sum of all replicated modules under a parent (slave_if +
   master_if) and report the top-level port replication.
