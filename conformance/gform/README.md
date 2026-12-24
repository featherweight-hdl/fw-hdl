# G-form conformance suite

Small SystemVerilog cases that pin down what the fw-hdl **G-form** level accepts and rejects. The
normative text is the LRM, [`docs/lrm/04-gform.md`](../../docs/lrm/04-gform.md), with the shared rules in
[`01-common.md`](../../docs/lrm/01-common.md), the channel in [`03-channels.md`](../../docs/lrm/03-channels.md)
and the network rules in [`05-network.md`](../../docs/lrm/05-network.md). Each case cites the rule IDs it
tests.

The governing constraint: **G-form source is synthesizable as written** by an ordinary SV toolchain
(here yosys with its slang frontend). Anything that only fw-hdl lowering can make synthesizable is P-form.

## Layout

    run.py          the runner (its docstring is the reference for keys and checks)
    lib/rv_if.sv    the ready/valid channel (rv_if) and the variable-index lane bundle (rv_vec_if)
    lib/fwc.svh     harness macros: FWC_IN/FWC_OUT (pins in the top's port list), FWC_CH_IN/FWC_CH_OUT
                    (an rv_if whose outside side is those pins)
    cases/*.sv      one case per file; the harness top is `conf_top`
    build/<ID>/     logs per case (elab.log, lint.log, synth.log, bmc/, sv2v.log); build/results.md

## Running

The tools must be on PATH: yosys 0.71 (built-in `read_slang`), sby, boolector, Verilator and sv2v. In this
workspace:

    export PATH=$WS/packages/yosys/bin:$WS/packages/verilator/bin:$PATH   # WS = workspace root
    cd packages/fw-hdl/conformance/gform
    python3 run.py -j 8 > build/run.log 2>&1; head -1 build/results.md

Options: `-k SUBSTR` runs the cases whose **file name** contains SUBSTR (lower case: `-k obl`),
`-o DIR` puts the logs elsewhere, `--report FILE` writes the table elsewhere, `--checks elab,lint` runs a subset.
The exit code is non-zero when any case is FAIL.

## Case keys

Each case starts with `// fwc: <key> <value>` lines:

| key | meaning |
|---|---|
| `id` | `G-<area>-<nn>` for module-level rules, `N-…` network, `P-…` P-form boundary |
| `rule` | the LRM rule IDs it exercises, space separated |
| `expect` | `accept` or `reject` |
| `by` | for `reject`: `tool` (a required check must fail) or `rule` (legal, synthesizable SV that a G-form rule rejects; only an fw-hdl checker can reject it) |
| `fails` | for `reject`/`tool`: `<check> [regex]`; that check must fail and its log must match |
| `xfail` | `<check> [reason]`: a known tool gap; the LRM accepts the case but this check fails |
| `top`, `defines`, `files`, `depth`, `note`, `desc` | harness top (default `conf_top`), extra defines, extra lib files, BMC depth (default 12), report note, one-line description |

## Checks

| check | what | role |
|---|---|---|
| elab | `yosys read_slang; hierarchy -check` | required |
| lint | `verilator --lint-only +define+SYNTHESIS` | required |
| synth | `yosys read_slang; synth -flatten; check -assert` | required |
| bmc | SBY BMC, `read_slang -DFORMAL -DRV_IF_POISON`, smtbmc/boolector | required |
| sv2v | `sv2v` then `yosys read_verilog -sv; synth` | informational |

Under `FORMAL`, `rv_if` assumes reset in the first cycle, asserts the producer hold protocol, and asserts
the G-form usage obligations (`load` needs `room`, `pop` needs `has`). `RV_IF_POISON` makes `item` a free
value while `has` is low, so reading `item` without `has` shows up in BMC.

## Verdicts

| verdict | meaning |
|---|---|
| PASS | accept: every required check passed. reject/tool: a required check failed as `fails` says |
| FAIL | anything else: the suite or the tools disagree with the LRM |
| XFAIL | accept case whose only failing required check is the one named in `xfail` (tool gap) |
| RULE | reject/rule case: the tools accept it; the report shows their view. Needs an fw-hdl checker |

## Known tool gaps

- **sv2v cannot parse `modport … import`** (rv_if.sv, the modport lines). Every case fails sv2v, so the
  check is informational. The g-synth probes (`docs/gpform/probes/g-synth` at the workspace root) showed a
  macro form of load/pop works with sv2v; the suite does not use it.
- **Concurrent SVA** (`assert property`) is rejected by yosys-slang 0.71 under BMC: G-VER-02 is XFAIL. The
  LRM allows it in verification text (S.8.2).
- **A labelled assertion inside a task called twice in one process crashes yosys-slang** (`Assert
  count_id(id) == 0`). rv_if's own assertions are therefore unlabelled, so BMC reports them by source line
  (G-OBL-01/02 match `rv_if.sv:`). Repro: `docs/gpform/probes/yosys-slang-task-label` at the workspace root.
- **P-SYN-01**: the P-form `get`/`put` loops exhaust slang's unroll limit, which is the expected rejection.

## Cases

| id | rules | expect | what |
|---|---|---|---|
| G-BASE-01 | G.1 G.3.1 G.5.1 | accept | Minimal G-form module: one always_ff, reset branch, one named guarded action. |
| G-BASE-02 | G.3.2 | accept | No reset branch: every guard starts with !rst. |
| G-BASE-03 | G.3.1 G.5.2 G.5.4 | accept | Several actions in one cycle, an always-true action, last write in text wins. |
| G-EXPR-01 | S.5 | accept | inside, replication, concatenation, reductions, ?:, signed compare, $clog2, / and %. |
| G-OBL-01 | G.6.1 | reject/tool | A load whose guard omits room; BMC must fail. |
| G-OBL-02 | G.6.2 | reject/tool | A pop whose guard omits has; BMC must fail. |
| G-OBL-03 | G.6.3 | reject/rule | Two actions that can load one channel in the same cycle. |
| G-OBL-04 | N.2 G.6.4 | reject/tool | Two producer modules on one rv_if: multiple drivers. |
| G-PORT-01 | G.2.1 | reject/rule | A level input pin read in a guard. |
| G-PORT-02 | G.8.2 | accept | Interface-array port with constant indexes. |
| G-PORT-03 | G.8.2 | reject/tool | Interface-array port indexed by a variable. |
| G-PORT-04 | G.8.3 CH.7 | accept | rv_vec_if consumer side with variable-index has/item/pop. |
| G-PORT-05 | G.8.4 | reject/tool | Virtual-interface array aliasing an interface-array port. |
| G-PORT-06 | G.8.1 | accept | Multiport by lanes: N separate rv_if ports. |
| G-PORT-07 | G.8.3 CH.7 | accept | rv_vec_if producer side with variable-index room/load (lanes to pins). |
| G-PROC-01 | G.3.1 | reject/rule | Two always_ff processes. |
| G-PROC-02 | G.3.1 G.4.3 | reject/rule | An always_comb block. |
| G-PROC-03 | G.4.2 | reject/rule | Power-up value by initializer / initial. |
| G-PROC-04 | G.5.1 | reject/rule | Action without a label. |
| G-PROC-05 | G.5.1 | reject/rule | else branch at action-list level. |
| G-PROC-06 | G.5.3 | reject/rule | Blocking write of a state variable in an action. |
| G-PROC-07 | G.5.1 | reject/rule | Bare assignment at action-list level. |
| G-PROC-08 | G.3.3 | reject/rule | rst read inside an action body. |
| G-STMT-01 | G.7.1 | accept | case, unique case, casez in an action. |
| G-STMT-02 | G.7.2 | accept | Constant-trip for loop, block-local variable, break. |
| G-SUB-01 | S.7.1 | accept | Package function on a packed struct. |
| G-SUB-02 | S.7.2 | accept | Module-local task with no timing control calling load/pop. |
| G-TYPE-01 | S.4.3 G.7.1 | accept | Enum state variable. |
| G-TYPE-02 | S.4.4 G.4.1 | accept | Unpacked-array state (a small memory). |
| G-TYPE-03 | S.4.2 | accept | Packed 2-D state indexed by a variable. |
| G-VER-01 | S.1.2 G.11 | accept | Immediate assertion under `ifdef FORMAL, proven by BMC. |
| G-VER-02 | S.8.2 | accept (xfail bmc) | Concurrent SVA in verification text. |
| G-VER-03 | S.1.2 S.8.1 | accept | $display in a simulation-only block. |
| N-GEN-01 | N.4 N.5 | accept | Generate loop of G-form instances over channel arrays. |
| N-HIER-01 | N.7 | accept | Three levels of structural hierarchy. |
| N-PARAM-01 | N.6 | accept | Two instances with different parameters. |
| N-RTL-01 | N.3 R.2 | accept | RTL module joined to a G-form module through rv_if. |
| P-SYN-01 | P.1 P.10 | reject/tool | A P-form module is not directly synthesizable. |

## Current results

See `build/results.md` (regenerated by every run). Last full run: 37 cases, 26 PASS, 0 FAIL, 1 XFAIL
(G-VER-02), 10 RULE.
