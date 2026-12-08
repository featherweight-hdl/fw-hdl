# wb_dma case study: survey vs. hand-written ground truth

The first design run through `fw-hdl-analyze survey` is the OpenCores `wb_dma` reference
(`packages/wb_dma/rtl/verilog`, parameters as in `analysis/tests/wb_dma/expected.yaml`), with
the OpenSTA/yosys reports in `analysis/tests/fixtures/` and no simulation trace.
The ground truth is `analysis/tests/wb_dma/expected.yaml` (written by hand in 3a, never edited
since). The checks are `analysis/tests/wb_dma/test_acceptance.py`, one test per criterion; the
test writes `analysis/tests/wb_dma/triage.md`, and this document triages every entry of it.

Rerun: `python -m pytest analysis/tests/wb_dma/test_acceptance.py -q -rxX` (environment as
in the repo README). All 10 tests pass.

## Results per criterion

| Criterion | Expected | Result |
|---|---|---|
| held_config | held_read, reader u2 (wb_dma_de), owner u0/u1, rank <= 5 | rank 1 among positives (`held_read:wb_dma_top.u2.adr0`) |
| engine | recurrence on u2 counters, rank <= 5 | rank 2 (`recurrence:wb_dma_top.u2.adr0_cnt`; adr1_cnt, tsz_cnt follow at 3, 4) |
| engine on critical path | some top STA path starts or ends in u2 | pass (u2.state paths credited to the counters as control paths) |
| arbiter | arbiter in u1 (wb_dma_ch_sel), rank <= 10 | rank 9 (`arbiter:wb_dma_top.u1.u1.state`, round robin) |
| poor fit | mmio_regfile on u0 and u0.u0-u3 | pass |
| channels | any elastic label inside the expected channel ports | pass, but vacuous: no trace, so all boundaries are `unknown` |
| negatives | every emitted negative inside the expected kind's ports | pass (two expected negatives not emitted; see below) |
| arbitration prior | priority + round robin | pass: `priority` (u1.u0.pri_out2) and `round_robin` |
| no buffer prior | no fifo_depth prior (ENG_MODE=single) | pass |
| triage written | `triage.md` exists | pass |

## Fixes made during M6

Each fix is structural and has its own pattern fixture; no ground truth was changed.

- **False positive (pattern fixed: recurrence needs a data loop).** At 6a the u0.uN status
  flags (`ch_csr_r`, `int_src_r`, `ch_done`, `ch_dis`) matched as recurrences and outranked the
  engine counters (engine rank 11). They are set/clear flags: they feed back only through their
  own write conditions, with no arithmetic (`ops: []`). A recurrence must now loop through the
  value written (`Block.reg_data_reads`). Fixture `analysis/tests/fixtures/sv/patterns/recurrence_ctl.sv`.
  (u0.u1.ch_dis still matches, because its data reads `sw_pointer`/`cmp_adr`; it ranks below
  the top 10.)
- **Missed payoff (scoring fixed: control credit).** No reported path ended in the engine
  counters; the violating core paths all start at `u2.state`, the FSM that enables them.
  Recurrences are now credited with paths that start at a same-instance register in their
  fan-in (`detail.control_path_ids`). Crediting every pattern this way was tried and dropped:
  it lifted `wide_mux u2.mast0_adr` to rank 5 and pushed the arbiter out of the top 10.
  Check: `test_rank_score.py::test_control_credit`.
- **Missed match (pattern fixed: registered priority encoder).** `wb_dma_ch_pri_enc` was not an
  arbiter, so the prior was round robin only. A grant register that does not hold its value
  now matches when every assignment is a constant and it is narrower than its request count
  (u1.u0.pri_out2: 7 requests, 3 bits, kind `priority`). Fixture `arbiter_enc.sv`.

## Unexpected top-10 positives

Five of the top ten positive matches are not named in the ground truth. Each was checked
against the RTL. None is a false positive; all are recorded as overlooked opportunities, and
two are views of a known one.

- **0 `held_read:wb_dma_top.u1.ch0_adr0` (owner u0, reader u1): overlooked opportunity (recorded).**
  wb_dma_ch_sel reads all four channels' registers (740 bits) combinationally from
  wb_dma_ch_rf, both to form requests (`csr` enable bits) and to mux the selected channel
  (`wb_dma_ch_sel.v:634` on). This is the held_config crossing one hop earlier: u1 is the
  mux in front of u2. It is a real crossing, but the tool reports it as a second finding, and
  it ranks above the u2 view. Recorded as a follow-up: merge held reads along one
  combinational chain (u0 -> u1 -> u2) into one finding.
- **5 `held_read:wb_dma_top.u3.mast_din` and 7 `held_read:wb_dma_top.u4.mast_din`: overlooked
  opportunity (recorded).** The master write data is combinational in wb_dma_de:
  `mast0_dout = m0_we ? {20'h0, tsz_cnt} : csr[2] ? mast1_din : mast0_din` and
  `mast1_dout = csr[2] ? mast1_din : mast0_din` (`wb_dma_de.v:422-423`), where `mastN_din`
  is the other master's read-data register (`wb_dma_wb_mast.v:149`, written on `wb_ack_i`)
  and `csr` is the selected channel's register through u1. So each master writes data read by
  the other master, with no buffer between them. This is the read -> write data edge the
  fw-hdl design made a buffered channel (expected.yaml channel `rd_wr_buf`, "no buffer in the
  reference (ENG_MODE=single)"), so it has no top-finding entry. The crossing is real; the
  pattern name is not quite right: it is a data hand-off between two masters, read under the
  write master's `mast_go`, rather than configuration held across a busy period. The `csr`
  bits in its source set are the held_config crossing again.
- **6 `shared_state:wb_dma_top.u0.u0.ch_adr0_r` (wb_dma_ch_rf x4): overlooked opportunity
  (recorded).** 11 registers per channel (`ch_adr0_r`, `ch_txsz_s`, `ch_csr_r`, `int_src_r`,
  `pointer_r`, ...) are written both by the WISHBONE slave (`wb_rf_we`) and by the engine
  (`de_adr0_we`, `de_csr_we`, ..., `ptr_set`). That is multi-writer state. The fw-hdl design
  split it into `regs` and `chans` with engine completion events (expected.yaml `unmapped`:
  "one module (wb_dma_ch_rf) holds both visible and shadow registers"; channel `status_irq`).
  The same module is correctly classified as poor fit (mmio_regfile); the two findings agree:
  the register file itself is a poor fit, and its engine-side writes are the opportunity.
- **8 `wide_mux:wb_dma_top.u1.adr0`: overlooked opportunity (recorded).** 8 outputs, 256 bits,
  up to 31 inputs, selected by `ch_sel` from the arbiter grants (`wb_dma_ch_sel.v:634-921`).
  This is the "ch_sel muxes the selected channel's registers" in the held_config note,
  reported as its own shape. It is on no reported path (score 0.10), so it ranks just above
  the arbiter.

## Expected negatives not emitted

Not failures (the acceptance test only requires that emitted negatives are inside the
expected ports), but gaps:

- **dma_handshake_pins, 1 of 4 not marked (`.dma_rest_i`): overlooked negative (recorded).**
  `dma_req_i`, `dma_ack_o` and `dma_nd_i` are marked cycle-counted. `dma_rest_i` is a
  restart pulse with no acknowledge partner (`wb_dma_ch_rf.v:257,269`: `rest_en & dma_rest`
  reloads the channel), so the req/ack-pair test does not see it. A lone event pin on the same
  external handshake group should inherit the group's kind.
- **completion_events, 14 of 14 not marked: overlooked negative (recorded).** The engine's
  write-backs into the register file (`de_csr_we`, `de_txsz_we`, `de_adr0_we`, `de_adr1_we`
  with their data, `ptr_set`, `de_fetch_descr`, `dma_done`, `dma_done_all`, `dma_err`,
  `dma_busy`) are single-cycle events whose order and timing matter. No pattern flags
  internal one-cycle event ports as fixed-delay or no-reorder; the fixed-delay test (3e3)
  looks for register chains. This is the same region as the shared_state finding above,
  seen from the negative side: the events are the opportunity's interface, and they are
  not elastic.

## Other observations

- **Labels:** the acceptance run has no trace, so all boundaries are `unknown` and the channels
  criterion is vacuous. The trimmed reference trace (2c2) exists as a fixture; running the
  survey with it is the next check worth adding.
- **Shape priors:** only `arbitration` is emitted. The ground truth row also lists CH_COUNT,
  PRI_SEL, CH_CONF, ENG_MODE, BUF_DEPTH, ARB_REG, SLV_ACK_REG, PT_REG and RESET_DATA; these are
  parameter values the tool does not derive yet (only arbitration and buffer depth are
  checked).

## Follow-ups recorded

1. Merge held reads along one combinational chain into a single finding (entry 0).
2. A data hand-off between two masters as its own pattern, distinct from held config
   (entries 5, 7).
3. Lone event pins in an external handshake group inherit its negative kind (`dma_rest_i`).
4. Internal one-cycle event ports flagged as fixed-delay / no-reorder (completion_events).
5. Acceptance run with the trimmed trace, so channel labels are tested.
