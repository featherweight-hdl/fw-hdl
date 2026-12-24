# 1. Common rules (S.*)

These rules apply at every level unless a level's chapter narrows them. The base language is IEEE 1800-2023
SystemVerilog; anything not allowed here or in a level's chapter is outside fw-hdl.

## S.1 Source text

### S.1.1 Design text

Design text is everything outside verification text (S.1.2). At RTL and G-form it must be synthesizable by an
ordinary SV toolchain as written. At P-form it must be legal SV that simulates (P.1).

- Cases: every `accept` case (elab, lint and synth must pass).
- Caught by: tool.

### S.1.2 Verification text

Verification text is text under `` `ifdef FORMAL `` or `` `ifndef SYNTHESIS ``. It may contain any SV that the
verification tool in use accepts (assertions, `$display`, extra `always` processes, `initial`). The level rules
(processes, ports, actions) do not apply to it. It must not write design state or channel state; it may read
both. A design with all verification text removed must mean the same thing.

```systemverilog
`ifdef FORMAL
    always_ff @(posedge clk) if (!rst) a_n_range: assert (n <= 4'd9);   // ✔ reads state only
`endif
`ifndef SYNTHESIS
    always @(posedge clk) if (i.has) $display("%h", i.item);           // ✔ simulation only
    always @(posedge clk) n <= 0;                                       // ✘ writes design state
`endif
```

- Cases: G-VER-01, G-VER-03 (accept).
- Caught by: checker (a write of design state from verification text is not detected).

### S.1.3 Form marker

A leaf module states its level with an attribute on the module: `(* fw_form = "g" *)`, `(* fw_form = "p" *)` or
`(* fw_form = "rtl" *)`. A module without the attribute and with instances is structural (N.1); a leaf without
it is RTL.

- Cases: every case marks its leaf; no case tests a missing or wrong marker (untested).
- Caught by: checker.

## S.2 Clock and reset

Every G-form and P-form module, and every structural module that contains one, has one clock input named `clk`
and one active-high synchronous reset input named `rst`. All of them are in one clock domain. Other clocks,
asynchronous or active-low resets are adapted in RTL outside the G/P part of the design.

- Cases: every case uses `clk`/`rst`; nothing tests another name (untested).
- Caught by: checker.

## S.3 Packages and parameters

Packages may hold types, `localparam`/`parameter` constants and functions (S.7.1). Modules may have value and
type parameters. Every parameter value must be known at elaboration.

- Cases: N-PARAM-01, G-PORT-04 (parameterized leaves).
- Caught by: tool.

## S.4 Data types

### S.4.1 Integral types

`logic`, `bit`, `reg`, the integer atom types (`byte`, `shortint`, `int`, `longint`), signed and unsigned packed
vectors, and `typedef`s of these. Not allowed in design text: `real`, `shortreal`, `realtime`, `string`, `chandle`,
`event`, class types, dynamic arrays, queues and associative arrays.

- Cases: all cases (accept). No case tests a rejected type (untested).
- Caught by: tool for most (synthesis rejects them); checker for the rest.

### S.4.2 Packed arrays and structures

Packed multi-dimensional arrays, packed structs and packed unions are allowed, and may be selected with variable
indexes. Channel payload types (`rv_if #(.T(...))`) must be packed.

```systemverilog
logic [3:0][7:0] regs;                     // ✔
if (i.has) begin : wr regs[i.item[1:0]] <= i.item; i.pop(); end   // ✔ variable index
```

- Cases: G-TYPE-03 (accept), G-SUB-01 (packed struct).
- Caught by: tool.

### S.4.3 Enumerations

Enum types, enum-typed variables and enum constants are allowed, in guards, `case` items and assignments.

```systemverilog
typedef enum logic [1:0] {IDLE, RUN, DONE} st_t;   // ✔
st_t st;
```

- Cases: G-TYPE-01 (accept).
- Caught by: –.

### S.4.4 Unpacked arrays

Fixed-size unpacked arrays of the types above are allowed as state (a small memory), with variable indexes for
reads and writes. Unpacked structs and dynamically sized arrays are not allowed in design text.

```systemverilog
logic [7:0] mem [4];                                         // ✔
int q[$];                                                    // ✘ queue
```

- Cases: G-TYPE-02 (accept).
- Caught by: tool for dynamic types; checker for unpacked structs.

## S.5 Expressions

All SV operators on the types of S.4 are allowed: arithmetic including `/` and `%` (also by a
non-power-of-two value), shifts, relational including signed compares, logical, bitwise and reduction operators,
`?:`, concatenation, replication, `inside`, part-selects, casts and assignment patterns (`'{a: x, b: y}`). The
constant system functions `$bits`, `$clog2`, `$signed`, `$unsigned`, `$size` may be used. Other system functions
(`$random`, `$time`, ...) are verification text only. An expression must not call a task or have a side effect
other than a function's return.

```systemverilog
o.load({4'h0, x[3:0]} % 8'd5 + (x inside {[1:3]} ? 8'd1 : 8'd0));   // ✔
o.load($urandom);                                                     // ✘ design text
```

- Cases: G-EXPR-01 (accept).
- Caught by: tool for most system functions (synthesis rejects them); checker otherwise.

## S.6 Statements (common)

Within a process, the procedural statements allowed at each level are given by that level (G.7, P.4). No level
allows `fork`, `disable`, `force`/`release`, `assign`/`deassign` in a process, or DPI calls in design text.

- Cases: none (untested).
- Caught by: tool (synthesis) for most.

## S.7 Subroutines

### S.7.1 Functions

Functions declared in a package or a module may be called in design text. A function must be `automatic` or have
no static state, must not contain timing control, and must not write module or channel state: its only effect is
its return value (and `output` arguments). Arguments and return values may be packed structs.

```systemverilog
package p; typedef struct packed {logic [3:0] a, b;} pr_t;
  function automatic pr_t swap(pr_t x); return '{a: x.b, b: x.a}; endfunction endpackage   // ✔
```

- Cases: G-SUB-01 (accept).
- Caught by: tool for timing control; checker for state writes.
- Note: P-form cannot use functions today (an fw-hdl lowering gap, P.7).

### S.7.2 Tasks without timing control

A task with no timing control (`@`, `#`, `wait`) may be called from a G-form or RTL process. It runs in the
caller's process: it may write module state with `<=` and call the channel G API (`load`, `pop`), and the rules
of the calling level apply to its body as if it were written inline (in G-form: G.5.3, G.6). A task with timing
control is P-form only.

```systemverilog
task automatic fwd(); o.load(i.item); i.pop(); n <= n + 1; endtask         // ✔
if (i.has && o.room) begin : mv fwd(); end
task automatic wait_fwd(); @(posedge clk); o.load(i.item); endtask         // ✘ timing control
```

- Cases: G-SUB-02 (accept); P-SYN-01 (timing control in a task rejected by synthesis).
- Caught by: tool.

## S.8 Verification constructs

### S.8.1 Immediate assertions and system tasks

Immediate assertions (`assert`, `assume`, `cover`, with or without a label), `$display`, `$error`, `$fatal` and
similar may appear in verification text (S.1.2): in a clocked block of their own, or inside a subroutine under
`` `ifdef FORMAL ``. An assertion in design text outside such a guard is not allowed.

```systemverilog
`ifdef FORMAL
    always_ff @(posedge clk) if (!rst) a_n_range: assert (n <= 4'd9);   // ✔
`endif
    always_ff @(posedge clk) assert (n <= 4'd9);                          // ✘ not under a guard
```

- Cases: G-VER-01 (assertion proven by BMC), G-VER-03 (`$display`, simulation only).
- Caught by: checker.
- **Tool status (yosys-slang 0.71).** A *labelled* immediate assertion inside a task that is called twice in one
  process crashes yosys-slang (`Assert count_id(id) == 0`). The LRM allows it. Until the tool is fixed, label
  assertions in clocked blocks only, and leave assertions inside subroutines unlabelled; `rv_if` does this, so
  BMC reports its assertions by source line. Repro: `docs/gpform/probes/yosys-slang-task-label` at the
  workspace root.

### S.8.2 Concurrent assertions

Concurrent SVA (`assert property`, `assume property`, `cover property`, sequences and properties) is allowed in
verification text, including in `bind`-ed checker modules.

```systemverilog
`ifdef FORMAL
    a_hold: assert property (@(posedge clk) disable iff (rst) o.valid && !o.ready |=> o.valid);   // ✔
`endif
```

- Cases: G-VER-02 (accept; `xfail bmc`).
- Caught by: –.
- **Tool status.** yosys-slang 0.71 rejects concurrent SVA under BMC (`unsupported SVA feature`), so G-VER-02 is
  an expected failure. `rv_if` itself uses immediate assertions in clocked blocks for this reason.
