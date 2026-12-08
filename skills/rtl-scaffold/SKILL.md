---
name: rtl-scaffold
description: Walk a designer from one finding of `fw-hdl-analyze survey` to a draft
  Featherweight-HDL model of the module it names. Runs `fw-hdl-analyze scaffold` (confirmed
  valid/ready boundaries become channels), checks the draft with the fw-hdl Scan, then goes
  through its TODOs with the designer and merges the reference annotation. Use after the
  rtl-survey and rtl-confirm skills, when a designer wants to start re-authoring a module.
---

# Scaffold an fw-hdl model from a finding

`fw-hdl-analyze scaffold` writes a draft of one module in fw-hdl: the ports, one
`fw_signal` per register, and `step()`, `comb()` and `reset_state()` whose bodies are `TODO`s
with the original RTL quoted as comments. **The tool drafts; the designer decides.** You run
it, check the draft parses, and walk the designer through each TODO; you write fw-hdl code only
for what the designer agrees to. You never edit the RTL.

fw-hdl API (components, `fw_signal`, bundles, `fw_rv_if`, `fw_extern_if`):
`packages/fw-hdl-spec/skills/fw-hdl/SKILL.md`. Side-file format:
`docs/design/analysis-interfaces.md` section 1. Survey first: the rtl-survey skill; boundary
answers: the rtl-confirm skill.

## 1. Pick one finding

From the survey's `report.md` (or `report.json` `findings` / `matches`), with the designer:

- Prefer a finding whose module has confirmed boundaries (a `facts` entry in
  `out/contracts/<module>.contract.yaml`): those become channels in the draft.
- `--finding` takes a match key (`recurrence:wb_dma_top.u2.adr0_cnt`) or a finding id
  (`critical_path_at_boundary:0`). The draft is of the module that owns it.
- One module per run. A poor-fit or negative match is not a candidate: say so and pick another.

## 2. Run the scaffold

Use the same design flags as the survey (top, `-I`, `-G`, `--keyword-shim`):

```sh
fw-hdl-analyze scaffold <rtl...> --top <top> --report out/report.json \
    --finding <key> --contracts out/contracts -o out/scaffold
```

It prints the three files it wrote: `<module>_fw_pkg.sv` (package that includes the class),
`<module>_fw.svh` (the class), `fw_hdl_annotations.yaml` (side-file patch). Exit 1 with a
message for an unknown finding: show it and pick again.

## 3. Check with Scan

```python
from fw.hdl.fe.sv.scan import scan
r = scan(["out/scaffold/<module>_fw_pkg.sv"], incdirs=["out/scaffold"])
assert r.ok, [str(d) for d in r.diags]
print(r.classes)   # <module>_fw, plus fw_rv_if#(...) specializations when there are channels
```

Re-run it after every edit in section 4. A draft that does not scan is not handed over.

## 4. Walk the TODOs, one at a time

In file order, show the TODO and the RTL it quotes, ask, then edit:

1. **Boundaries** (header comments, `// Boundary <producer>-><consumer> ...`). A confirmed
   channel is already an `fw_bundle #(fw_rv_if #(T))` (producer) or `fw_mirror` (consumer)
   with its valid/ready/data ports removed. For each other boundary ask: "Does this tolerate
   added latency?" If yes and it was not confirmed, run the rtl-confirm skill for it and
   scaffold again; don't turn ports into a bundle by hand on an unconfirmed boundary.
2. **Children** (`// Child <inst> (<module>): TODO model or wrap`): ask whether to model it
   in fw-hdl too (scaffold it separately) or keep the RTL behind an `fw_extern_if`.
3. **Registers**: one `fw_signal` per RTL register. Ask whether each stays a register, and
   whether a counter or accumulator the finding names should change shape (that is the point
   of the finding: quote its `kind` and evidence).
4. **`reset_state()`**: the reset values, from the reset branches quoted in `step()`.
5. **`step()`** (clocked blocks) and **`comb()`** (combinational): translate the quoted RTL
   with the designer, block by block. Keep the quoted comments until a block is done.

## 5. Merge the annotation

`fw_hdl_annotations.yaml` from the scaffold is a patch: one entry for the RTL module with
`role: reference`, `src: <module>_fw_pkg.sv::<module>_fw` and, when a contract was used,
`contract`. Merge it into the `fw_hdl_annotations.yaml` in the RTL filelist's directory
(create it if missing): add the module's key, or ask before replacing an existing entry. Fix
`src` (and `contract`) to paths relative to that file. The RTL itself is not changed: it stays
the reference the new model is checked against.

## Rules

- Draft only what the designer agreed to; leave the rest as TODO.
- Never edit RTL, `report.json` or a contract; boundary facts come only via rtl-confirm.
- Scan after each edit; at the end list the TODOs still open.

## Worked example: wb_dma

From the repo root (the survey of the rtl-survey worked example, then a draft of the engine):

```sh
W=packages/wb_dma/rtl/verilog; FX=analysis/tests/fixtures/reports/wb_dma
D="$(ls $W/*.v | grep -v defines) --top wb_dma_top -I $W --keyword-shim 1364-2001
   -G rf_addr=4'hb -G pri_sel=2'd1 -G ch_count=4
   -G ch0_conf=4'hf -G ch1_conf=4'hf -G ch2_conf=4'hf -G ch3_conf=4'hf"
fw-hdl-analyze survey $D --sta-report $FX/ref_sta.txt --regs $FX/ref_regs.txt \
    --area-report $FX/ref_area.txt -o out/wb_dma > logs/survey.log 2>&1
fw-hdl-analyze scaffold $D --report out/wb_dma/report.json \
    --finding recurrence:wb_dma_top.u2.adr0_cnt --contracts out/wb_dma/contracts \
    -o out/wb_dma/scaffold
```

The finding is the engine's address counter, so the draft is of `wb_dma_de`:
`wb_dma_de_fw.svh` has `fw_signal #(bit [29:0]) adr0_cnt;`, one `// Boundary` comment per
neighbour (all `label unknown`: wb_dma has no valid/ready boundary, so no channels), and
`// Child u0 (wb_dma_inc30r): TODO model or wrap (fw_extern_if)`. Scan returns
`['wb_dma_de_fw']`. The patch is:

```yaml
wb_dma_de:
  role: reference
  src: wb_dma_de_fw_pkg.sv::wb_dma_de_fw
```
