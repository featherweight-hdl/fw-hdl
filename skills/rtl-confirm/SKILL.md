---
name: rtl-confirm
description: Confirm the boundaries in the draft contracts that `fw-hdl-analyze survey` wrote,
  one boundary at a time, with the designer. Shows the tool's evidence for each boundary, asks
  the designer whether it tolerates added latency (held stable while busy, or a valid/ready
  channel) or must stay as is, and records the answer with `fw-hdl-analyze confirm`. Use after
  the rtl-survey skill, when a designer wants to make a candidate module's boundaries firm.
---

# Confirm boundary contracts with the designer

`fw-hdl-analyze survey` writes `out/contracts/<module>.contract.yaml`: one draft per module
whose boundary a critical-path finding crosses. Each boundary has the tool's guesses (`label`,
`kind`) and `evidence` pointers into `report.json`; `facts` are empty. **The designer
decides; the tool writes.** You show evidence, ask, and call `fw-hdl-analyze confirm` with the
answer. You never edit a contract by hand, never write a fact the designer did not state, and
never change `label` (the fact is the promotion).

Format: `docs/design/analysis-interfaces.md` section 2. Survey first: the rtl-survey skill.

## 1. One boundary at a time

For each contract in `out/contracts/` (start with the module the top finding names), for each
boundary in file order:

1. **Show** the boundary `id` (`producer->consumer`), its `signals`, the tool's `label` and
   `kind`, and each `evidence` ref resolved in `report.json` (e.g. `report.json#/findings/3`
   is `findings[3]`: give its `kind`, `worst_slack_ps`, instances). Quote, don't interpret.
2. **Ask** one question, in the designer's terms, for the boundary's `kind`:
   - `held`: "While `<busy signal>` is high, do `<signals>` stay stable, so the consumer may
     read them any number of cycles later?" Ask which signal is the busy/enable.
   - `channel`: "Does the producer hold the data and `valid` until `ready`, so a stage may be
     added between them?" Ask which signals are valid and ready.
   - Either: "Or must this boundary stay exactly as is? Why: a fixed delay, a cycle-counted
     protocol, or state written from more than one place?"
3. **Record** the answer (below), show the command's output line, and go to the next boundary.
   "Not sure" records nothing: say the boundary stays a draft and move on.

## 2. Record

A yes (`--fact` is the designer's statement, in their words):

```sh
fw-hdl-analyze confirm out/contracts/<module>.contract.yaml --boundary '<id>' \
    --fact "<statement>" --enable <busy> --by designer          # held
fw-hdl-analyze confirm out/contracts/<module>.contract.yaml --boundary '<id>' \
    --fact "<statement>" --valid <v> --ready <r> --by designer  # channel
```

A no (`--negative` is one of `fixed-delay`, `cycle-counted`, `multi-writer`):

```sh
fw-hdl-analyze confirm out/contracts/<module>.contract.yaml --boundary '<id>' \
    --negative cycle-counted --evidence "<the designer's reason>" --by designer
```

The tool builds the SVA assertion (held: `<busy> |-> $stable({signals})`; channel:
`<v> && !<r> |=> $stable({data}) && <v>`), validates the file and rewrites it in place. It
prints `updated`, or `unchanged` for a fact already there. `--date` defaults to today. Exit 1
with a message (wrong boundary id, missing `--enable`, a fact on a boundary already marked
negative): fix the call, don't edit the file.

## Rules

- `--by designer` only, and only for answers the designer gave in this conversation.
- One question per boundary; don't batch. Don't argue a no: record it.
- Never edit RTL, `report.json` or a contract by hand; never change `label`.
- At the end, list each boundary as confirmed (fact), negative, or still draft.

## Worked example: wb_dma

From the repo root, after the rtl-survey worked example (rerun here so this runs alone):

```sh
W=packages/wb_dma/rtl/verilog; FX=analysis/tests/fixtures/reports/wb_dma
fw-hdl-analyze survey $(ls $W/*.v | grep -v defines) --top wb_dma_top -I $W \
    --keyword-shim 1364-2001 -G rf_addr=4\'hb -G pri_sel=2\'d1 -G ch_count=4 \
    -G ch0_conf=4\'hf -G ch1_conf=4\'hf -G ch2_conf=4\'hf -G ch3_conf=4\'hf \
    --sta-report $FX/ref_sta.txt --regs $FX/ref_regs.txt --area-report $FX/ref_area.txt \
    -o out/wb_dma > logs/survey.log 2>&1
fw-hdl-analyze confirm out/wb_dma/contracts/wb_dma_rf.contract.yaml \
    --boundary 'wb_dma_de->wb_dma_rf' --enable dma_busy --date 2026-12-08 --by designer \
    --fact "descriptor writes from the engine are stable while dma_busy"
```

`wb_dma_rf.contract.yaml` has one boundary, `wb_dma_de->wb_dma_rf` (`kind: held`, `label:
unknown`; evidence: a structural boundary record and the finding that crosses it). Suppose
the designer answers yes, with `dma_busy` as the busy signal (an illustration: the designer's
answer, not the tool's). The command prints `updated`, and the boundary gains a fact whose
assertion begins `dma_busy |-> $stable({de_adr0, de_adr0_we, ...`; its `label` stays
`unknown`.
