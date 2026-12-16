# G-form / P-form front end into Zuspec IR: scoping

2026-12-16. This is a read-only scoping pass that feeds an implementation plan. Sources:
fw-verilog-axi `docs/gform-lowering-plan.md` (cited below as "the plan"), `docs/elastic-rtl-{logical-style,dual-model-plan}.md`,
`logs/t1/README.md`, and this workspace's `docs/design/run-lowering-plan.md`. Branches: zuspec-synth and
zuspec-ir-core are on `gpform-sync`; fw-hdl-fe-sv and zuspec-fe-sv are on `main`. Paths are abbreviated:
`FE=packages/fw-hdl-fe-sv/python/fw/hdl/fe/sv`, `ZS=packages/zuspec-synth/src/zuspec/synth`,
`ZF=packages/zuspec-fe-sv/src/zuspec/fe/sv`, `AX=/packets/featherweight-ip/fw-verilog-axi`.

Sources under test: the P-form is `AX/arch/axi_dma/mod/spec/*.sv` (with `speclib/src`, the same files built on the
library rv_if). The G-form is `AX/arch/axi_dma/mod/glib/src/*.sv`. `gact`, `gpipe` and `pnet` are other G variants.
The channel library is `AX/arch/elastic/rtl/rv_if.sv`. The types packages are the frozen fw-hdl emits,
`AX/arch/axi_dma/hand/base/p.<cfg>-emit/{rd,wr}_eng_top_types_pkg.sv`, put together by `mod/mk.sh` or
`logs/t1/tool/gmk.sh`.

## 1. The plan's code pointers (§0-§2) against the current tree

No commits have landed in fw-hdl-fe-sv or zuspec-fe-sv since 2026-12-12. In zuspec-synth, the files the plan
cites were last touched by the 2026-12-13 merges into gpform-sync (`a4e2198`, `45df91c`). Their line numbers have
moved by 0-4 lines.

| plan pointer | status | current location / note |
|---|---|---|
| fw-hdl-fe-sv `dfm.py:107` (Elaborate -> `to_ir`) | holds | `FE/dfm.py:107-108` `r.to_ir(..., lower_run=...)` |
| `elab.py` `to_ir` | holds | `FE/elab.py:87` |
| `ir_map.py:1008 _procs` | holds | `FE/ir_map.py:1008` (builds `ProcMapper(lower_run=)` at :1041) |
| zuspec-fe-sv `proc_mapper.py` StmtMapper/ExprMapper -> `ProcBlock(kind=TASK)` | holds | `ZF/proc_mapper.py:710` (`run`), :724 (other tasks); `_ProcExprMapper` :433, `_ProcStmtMapper` :510 |
| EmitSV `emit.py:152-180` -> run_lower | moved | `FE/emit.py:143-173`: `RunLowerOptions` :163, `lower_sync_xings(ctxt, ropts)` :173. run_lower is reached through `sync_xing_lower._lower_runs` (`ZS/passes/sync_xing_lower.py:668,898,911`) |
| `run_lower.py` `_st_schedule` :237, `STAGES` :280, `lower_runs` :616, `project` :691 | moved +3/+4 | :240, :282, :620, :695 (`_st_task_design` :204) |
| `from_core.py` `task_design` :2607 | holds | `ZS/proc/from_core.py:2607` |
| from_core queues :30-45 | moved | docstring :28-49, plus a new paragraph at :43-49: "API port on pins: a get port has **no queue**; a put whose item reads held registers has no item register" |
| from_core try_get rejected :77 | holds | :77 (subset list :74-81) |
| FIFO form `qvars` :1371, `update` :1439, `_pins` :2057 | holds | depth-n FIFO for a std pin port at :1384-1399 (`self.depths`, `self.fifo`) |
| `_posted` :2047 (depth-1 put) | holds | :2047; the put path is at :2034-2040 (a posted put pays one edge first, then loads) |
| sdc I/O and seen rules :261-268, `_seen` :413 | holds | I/O :261-264, seen :265-268, `_seen` :413 |
| `edge_points` `random.py:91` | holds | `ZS/proc/sched/random.py:91`. sdc and random un-time a proc (`sdc.py:106`, `random.py:75`) and keep `Region(timed or call)` atomic (`sdc.py:127`) |
| `sync_xing_lower.py:950-985` lifting as `<child>_<port>_*` | moved | `ZS/passes/sync_xing_lower.py:968-985` (the name is built at :971). :952-967 is new: P6 joins inlined API ports on nets |
| bound lowered port rejected :925 | narrowed | :937-943. A bound port is now rejected only when P6 (`_inline_api_calls` :736) cannot inline the call into the bound export |
| core `DataTypeGetIF/PutIF` | holds | `zuspec-ir-core/.../data_type.py:522,528` |
| `ExprStructLiteral` not mapped by ExprMapper or from_core | still true | the IR is at `expr.py:369`. Only `class_mapper.py:888` (constants) and be-sv `expr_emit.py:299` use it |
| `Base.annotations` | holds | `base.py:118` |
| `threeaddr.split_assign` | holds | `ZS/proc/threeaddr.py:36` |
| `lifuzz.check_li` | holds | `ZS/proc/lifuzz.py:208` |
| `arch/elastic/chk/miter.py` | holds, but **`--flat` does not exist** | it takes only `--depth`/`--param` (`miter.py:30-33`). It miters two G modules whose ports are `rv_if`, so a lowered pin-level module needs an rv_if wrapper first |
| baseline glib4 | holds | `AX/logs/t1/check_g/glib4.out`: gate 12/12, cyc_p70 1.674, cyc_p100 1.876, 5.600 ns, 36544 |
| §1 `logs/t1/tool/gmk.sh` | holds | it exists, and `gderive.sh` too |
| §6 `glower.sh`, `logs/m5/gemit.sh` | do not exist | to be written (`logs/m5/emit.sh` is the run() emit) |
| new `ProcBlock.guarded`, `fw_action` | do not exist | `ProcBlock` is at `zuspec-ir-core/.../proc_block.py:76`, `lower` at :104 |

Facts that changed and matter here:
- **P6 is implemented** (fw-hdl-fe-sv `ff4a38a`, 2026-12-07; `tests/e2e/test_run_lower_p6.py`), although the status
  table in `run-lowering-plan.md:132` still says "not started". A lowered run() can now call through a port that is
  bound to another component's API task. The call is inlined down to the callee's crossings, and the parent joins
  the pins on nets. This is how fw/proc's `rd_addr.cmd -> rd_cmd_chan.pe` lowers.
- **Per-port depth exists** (`run_lower.port_depths` :187, passed to `task_design(depths=)` :207). A get port gets a
  depth-n FIFO, and so does a put port with n >= 2. A depth-1 put is "posted" (it pays one edge first).
- **Reductions:** core `UnaryOp.AndReduce/OrReduce/XorReduce` exists (`expr.py:44-45`) and from_core lowers it
  (`from_core.py:569`). The fe-sv ExprMapper still has no mapping for it (`ZF/expr_mapper.py:263-266`), and none for
  `'0`/`'1` (UnbasedUnsizedIntegerLiteral) or assignment patterns. These are the A2r gaps, still open.

## 2. G0 spike result (pyslang forms; done in this pass, read only)

I elaborated glib and spec (rd and wr, with the types package and `HAND_UNAL=0`) with pyslang 12.2. There were 0
errors. The script is in the session scratchpad and is not kept. These are the forms a mapper sees:
- `desc.get(d)` and `cmd.put(c)` (P), and `cmd.load('{..})` and `desc.pop()` (G), are `Call` expressions whose
  `subroutine` is the elaborated rv_if instance's `Subroutine` (`thisClass=None`). The receiver port name comes
  from the call's syntax (`desc.`). The output argument of `get` is an `Assignment` expression.
- `desc.item`, `cmd.room` and `desc.has` are `HierarchicalValue` with symbol `ModportPort`.
- In a top, an rv_if instance passed to a child is `ArbitrarySymbol` (symbol kind `Instance`), and the top's
  `assign desc.valid = ...` is `HierarchicalValue` (a `Variable` of the interface).
- Constructs used, beyond what ProcMapper maps today: `StructuredAssignmentPattern` (G only), `UnbasedUnsized`
  (`'0`/`'1`, both forms), `Timed` (`always_ff @(posedge clk)`), module-local `function automatic` (G), continuous
  `assign`/`wire` (G), and named blocks. Neither form uses `case`, `for` or `fork`.
- P-form bodies are `always begin <static decls>; ... end`. Block variables are static, so they persist across
  iterations, the same as fw/proc's task locals declared before its `forever`.

The plan's G0 is therefore largely answered. What remains is the receiver-from-syntax helper, about 0.25 d.

## 3. P-form against run()

**P-form is a transliteration of the fw/proc run() bodies.** `logs/j0/README.md` says: "module transliteration of
`arch/axi_dma/fw/proc/{rd,wr}_eng_pkg.sv`". Compare `spec/rd_addr.sv:25-61` with `fw/proc/rd_eng_pkg.sv:105-148`.
The fw/proc model already lowers through run() (T1: as written 6.08 ns / 34170, cyc_p70 1.413). The tops' pinouts
are `<inst>_<port>_{valid,ready,data}` (`spec/rd_eng_top.sv:8-24`, e.g. `a_ar_valid`, `d_axis_ready`), which is
exactly the lifting name (`sync_xing_lower.py:971`).

| P-form construct | maps to | status |
|---|---|---|
| `rv_if.cons p` / `rv_if.prod p` (T from the connected rv_if instance) | `api_endpoints` entry: kind `port`, api `fw_get_if`/`fw_put_if`, scope `fw_hdl_std_pkg`, `api_params.T` (what `from_core.api_port` :1348-1369 expects) | new, small |
| `p.get(x)` / `p.put(x)` | `ExprAwait(ExprCall(ExprAttribute(ExprHierarchical([p]), get/put)))`, the form ProcMapper already emits (`proc_mapper.py:468`) | a hook in `_ProcExprMapper._map_call` for interface-subroutine calls |
| `always begin ... end` | `ProcBlock(name="run", kind=TASK, lower=True, body=[forever ...])` | new: a module walker, with the statement and expression mappers reused |
| block-static variables | fields (state) or task locals, as fw/proc's | small |
| `localparam`, `$bits`, `$clog2`, UNAL | folded by pyslang elaborating from the top | free |
| types package (`import rd_eng_top_types_pkg::*`) | `SVMapper._map_package` (`ZF/mapper.py:132`) / the `type_fn` of ir_map | reuse |
| `'0`, `'1`, reductions | ExprMapper gaps | 0.5 d (shared with G) |
| struct literals | not used by the P-form | - |
| top: rv_if tied to top ports (`PUT_TASK(0)`/`GET_TASK(0)`) | leave the child port unbound; lifting gives the pin names | check only |
| top: `rv_slot` channel (`rd_cmd_chan`, `wr_sts_chan`) | (a) a library component like fw/proc's `rd_cmd_chan` (put/get exports, to_sync/from_sync, step slot) joined by P6; or (b) a pin-level join (§5) to an extern `rv_slot` | (a) reuses P6 as is |
| rv_if BUF = 1 timing | per-port depth 1. A get port gets the FIFO, which matches rv_if. A put port is **posted** (one extra edge per put), so it differs | optional `rv_put` depth-1 mode in from_core, about 1 d |

**Verdict.** A thin module mapper puts the P-form on the existing run() path. Nothing new is needed in zuspec-synth
for a first point. The functional result should match fw/proc. Cycles will be close to fw/proc as written (1.413).
They will not match the P-form simulation at BUF 1 (`logs/j0`: p70 1.069), because a lowered get/put does not have
rv_if's same-cycle return. Getting closer to 1.069 is a depth/posted-put question for from_core, not for the front
end.

**Estimate: about 5 d to a first scored P-form point.** That is 2 d for the module walker and endpoints, 0.5 d for
the mapper gaps, 1.5 d for tops and the channel (option a), and 1 d for glue (CLI/dfm, a gmk-style 8-config emit
script, scoring).

## 4. G-form: the plan's approach vs a run() view

The plan (§1-§2) adds a `guarded` ProcBlock, actions annotated `fw_action`, and a new `proc/from_gform.py` with a
`_GTask(_Task)` dispatcher written directly in proc IR. This is still sound against the current code, but there is
now a cheaper path, and it follows AGENTS.md ("manipulate Zuspec IR, not bespoke code").

**G as a view of run(), done as a Zuspec IR rewrite:**
1. The front end maps `always_ff` like a step block: a sync `ProcBlock`. The reset branch gives reset values. Each
   `if (g) begin : name` becomes a `StmtIf` annotated `fw_action=name`. Channel API calls become
   `ExprCall(ExprAttribute(ExprHierarchical([ch]), has|item|room|load|pop))`. `assign`/`wire` are substituted at
   their uses. Local functions go to `proc_funcs`.
2. An IR pass, `guarded_to_task`, in zuspec-ir-core `xf/` or zuspec-synth `passes/`, emits a TASK block with
   `lower=True`:
   `forever { while (!(g1||..||gn)) tick; snap: h_c=ch.has, r_c=ch.room, i_c=ch.item, f_k=g_k;
   if (f_k) {body_k: x <= v becomes x_n = v}; commits x = x_n; loads/pops; tick; }`.
   This is G's last-nonblocking-wins, with pre-state reads, in run()'s subset (`while` loops that wait are legal,
   `from_core.py:60-61`).
3. from_core gains non-blocking ops on FIFO-form ports: `has`/`item` on a get FIFO (wp != rp, m[rp]), and
   `room`/`load` on a put FIFO. `pop` and `load` are pointer and entry updates, wrapped as atomic `Region(call=...)`
   the way get/put are (`from_core.py:2179-2188`). A depth-1 put uses the FIFO form, not the posted form, when the
   port is used non-blockingly. Error if an action does two ops on one channel.

Everything after that is unchanged: Types, inlining, `qvars`/`update`/`_pins`, the run_lower STAGES, sdc/random
(which un-time the proc and keep the atomic regions), and project. The plan's busy flag (§3) is simply the FSM
state of the forever loop. Its dispatcher shape (§2 code block) is what this rewrite produces. The difference is
that it comes out of from_core instead of a parallel `_GTask`.

Cautions:
- Cycle-exact "as written" requires the as-written engine to give 1 dispatch = 1 cycle (one `tick` per iteration,
  plus the idle `while`). It also requires the get-FIFO timing to equal rv_if's (`ready = cnt < D`, `has` seen
  the cycle after the transfer). Check both on `rd_cmd_chan` first.
- from_core's D1 rule (a task reads no field that a step block writes) holds, because all G state moves into the
  task.
- Internal channels in glib have buffers on both sides (`glib/src/wr_eng_top.sv:36-37`, no `*_TASK(0)`). That needs
  the join in §5.

**Re-estimate.** The plan has G0 0.5 d, G1 4 d, G2 4 d, G3 2 d (10.5 d; it says "about 8" for read side only).
- G0: about 0.25 d remaining (§2).
- G1, the front end: 2.5 d on top of the shared walker (§5). That covers the always_ff/reset mapping, action
  annotation, assign/wire substitution, local functions, struct literals in fe-sv and in from_core (about 0.5 d),
  and named-block labels.
- G2', `guarded_to_task` plus the from_core non-blocking ops: 2.5 d. Verification is `check_li` against the glib
  RTL, and `miter.py` after a 0.5 d rv_if wrapper for the lowered module, since `--flat` does not exist.
- G3, the join, gemit and glower.sh: 1 d on top of the shared tops (§5).
- Total: about 6.5 d alone, or about 4.5 d after the P-form's shared pieces. G4 (threeaddr split, sdc directives)
  and G5 stay as planned.

## 5. Shared pieces and build order

| piece | P | G | where |
|---|---|---|---|
| S1: input assembly (rv_if + types package + modules + `HAND_UNAL`), pyslang elaboration from the top | x | x | zuspec-fe-sv `module_mapper.py` (new), or fw-hdl-fe-sv glue |
| S2: module walker: params folded, ports, rv_if.cons/prod -> std get/put endpoints, types package | x | x | zuspec-fe-sv |
| S3: mapper gaps: `'0`/`'1`, reductions, assignment patterns -> `ExprStructLiteral` (+ from_core), typedef alias, interface-subroutine calls with the receiver taken from syntax | x | x | `ZF/expr_mapper.py`, `proc_mapper.py`; `ZS/proc/from_core.py` |
| S4: tops: rv_if instances, top-port assigns -> unbound child ports (lifted names checked against the top pinout), `rv_slot` -> library channel component (P6 join) | x | x | module mapper |
| S5: pin-level channel join: two lowered children's FIFO ports on one rv_if, both sides buffered, no slot | (spec: no) | x (glib internal channels) | `lower_sync_xings` join on `<inst>_{valid,ready,data}` nets, next to the P6 nets at :952-967 |
| S6: CLI `python -m fw.hdl.fe.sv.gemit`/`pemit` -> `emit_sv`, 8-config script like gmk.sh, `score.sh` | x | x | fw-hdl-fe-sv + `AX/logs/t1/tool` |

No XLS anywhere. Everything is Zuspec IR through `emit_sv`.

## 6. Test designs, baselines, first checks

- **Bench:** `AX/arch/axi_dma/bench.sv`, run through `logs/t1/tool/score.sh <run dir> <tag> <emit prefix> <ns>` on 8
  configs (eng/wr × aligned/unal × dw32/dw64). It reports gate 12/12, cyc_p70/p100, STA period, area and E70.
  `heldout.sh` runs held-out seeds.
- **LI stall sweep:** `AX/logs/e3/li_axi.sh <A> <B> <tag> [seeds]` takes A/B as `ref`, a flat dir or an emit prefix.
  Traces must be identical under different stalls, giving 32/32 with 2 seeds.
- **Formal:** `AX/arch/elastic/chk/miter.py <orig.sv> <variant.sv> <types_pkg.sv> <out>` (a G module vs a G module;
  bmc + k-induction) and `glint.py` (G lint R1-R5). zuspec-synth `proc/miter.py` miters two netlists, not SV.
- **Unit:** `ZS/proc/lifuzz.check_li` (proc Design vs Design); fw-hdl-fe-sv `tests/e2e/test_run_lower*.py`
  (Verilator vs rt-sv).
- **Baselines:**
  - glib as written (glib4): 12/12, cyc_p70 1.674, p100 1.876, 5.600 ns / 36544 at 4 ns.
  - fw/proc run() as written: 6.08 ns / 34170, cyc 1.413.
  - lp_b: 6.64 / 14075, cyc 1.327.
  - P-form simulation (`logs/j0`, BUF 1): cycles p100 0.936, p70 1.069 vs the reference RTL; 12/12 SAME.
- **First end-to-end check, P-form:**
  1. Unit: the IR of `spec/rd_addr.sv` has the same endpoint and type names as fw/proc's elaborated `rd_addr`.
  2. Read side only (the write side stays base, as `mk.sh <v> rd` does): gate 12/12, `li_axi.sh` 32/32, cyc_p70
     near 1.413. The acceptance bar is function plus LI, not cycle identity with j0.
- **First end-to-end check, G-form:**
  1. `rd_cmd_chan` and `rd_addr` lowered as written: `check_li` and `miter.py` (via the rv_if wrapper) EQUIV
     against the glib source.
  2. Read side scored: gate 12/12 with cyc_p70 identical to glib4's read-side cycles. That point is the G3 row of
     the plan.

## 7. The LLM arms (why the plan was put on hold)

The arms are in `AX/logs/t1/README.md:210-281`.
- **A2gr** (rewrite glib RTL to 4 ns) finished: 4.000 ns, 19123 um2, cyc_p70 1.199, HV 1.18. glib as written is
  5.60 / 36544, and it beats fmax_sk 5.34 / 23978.
- **A2gx** (open fmax): 1.65 ns at 67471 um2, cyc 1.146. 75% of that area is 2-slot FIFOs.
- In the source comparison at 4 ns (3 runs each, same prompt), the G-form (Gr: 27-34k, T70 4.35-4.72) gives no
  quality edge over upstream (U/P: 34-38k) or hand lp_b (L: 14-28k). The README concludes "G-form shows no quality
  edge for LLM lowering".

## 8. Recommended build order and effort

| # | step | check | effort |
|---|---|---|---|
| 1 | S1+S2: module walker, rv_if endpoints, P-form `always` -> TASK block (incl. the receiver helper left over from G0) | unit: spec `rd_addr` IR vs fw/proc's | 2 d |
| 2 | S3 mapper gaps (`'0`/`'1`, reductions, typedef alias; struct literal fe-sv + from_core) | unit tests per construct | 1 d |
| 3 | S4 tops + `rv_slot` as a library channel (P6) + S6 glue; **P-form read side scored** | gate 12/12, LI 32/32, cyc ~1.41 | 2.5 d |
| 4 | P-form write side and all 8 configs | 12/12, held-out | 0.5 d |
| 5 | G front end: always_ff/reset/actions/assign/functions (G1 delta) | IR per glib module | 2 d |
| 6 | `guarded_to_task` IR pass + from_core non-blocking FIFO ops (G2') | `check_li` vs glib, miter via rv_if wrapper on `rd_cmd_chan`, `rd_addr` | 2.5 d |
| 7 | S5 pin-level join of buffered channels; **G read side scored** | 12/12, cyc_p70 = glib4 read side | 1 d |
| 8 | optional: from_core rv_if-style depth-1 put (P-form cycles toward j0's 1.069) | cycles vs `logs/j0` | 1 d |
| 9 | G4/G5 as in the plan (threeaddr split, period/csel/cut, port_depth, commit=early) | per the plan | 5 d |

About 6 d to a scored P-form, plus about 5.5 d to a scored G-form (as written). The plan has about 8.5-10.5 d for
the G-form alone.
