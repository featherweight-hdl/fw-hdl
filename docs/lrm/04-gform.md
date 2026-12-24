# 4. G-form (G.*)

A G-form module states what happens in each cycle as a set of **named guarded actions** in one `always_ff`.
Every action whose guard holds fires in the same cycle. G-form modules exchange data only through channels
(03-channels).

**The governing constraint (G.10): G-form source is synthesizable as written** by an ordinary SV toolchain.
Anything that only fw-hdl lowering can make synthesizable is P-form (06-pform).

## G.1 A G-form module

A G-form module is a module marked `(* fw_form = "g" *)` (S.1.3) whose design text consists of: ports (G.2),
parameters, `import`s, declarations of state (G.4.1), continuous assignments and initialised `wire`s (G.4.3),
subroutine declarations (S.7), and exactly one `always_ff` process (G.3). Verification text (S.1.2) may be added.

```systemverilog
(* fw_form = "g" *)
module pass_g (input logic clk, input logic rst, rv_if.cons i, rv_if.prod o);    // ✔
    logic [3:0] n;
    always_ff @(posedge clk)
        if (rst) n <= '0;
        else begin
            if (i.has && o.room) begin : mv
                o.load(i.item); i.pop(); n <= n + 1'b1;
            end
        end
endmodule
```

- Cases: G-BASE-01 (accept).
- Caught by: the parts are caught as their own rules say.

## G.2 Ports

### G.2.1 Only clock, reset and channels

A G-form module's ports are `clk`, `rst` (S.2), and channel ports: `rv_if.prod`, `rv_if.cons`, `rv_vec_if.cons`,
and arrays of these (G.8). No other port is allowed. Configuration and status travel as channel items; a level
signal from outside must enter through a channel (or an RTL wrapper that turns it into items).

Why: a pin read in a guard has no defined cycle once lowering is free to re-time the module; a channel item does.

```systemverilog
module ok_g  (input logic clk, input logic rst, rv_if.cons i, rv_if.prod o);                  // ✔
module bad_g (input logic clk, input logic rst, input logic en, rv_if.cons i, rv_if.prod o);  // ✘ level pin
```

- Cases: G-PORT-01 (reject, rule).
- Caught by: checker (synthesizable SV).

## G.3 The process

### G.3.1 Exactly one `always_ff`

The design text has exactly one process, `always_ff @(posedge clk)`. No `always`, `always_comb`, `always_latch`,
`initial`, `final`, or second `always_ff`, and no module or interface instances.

```systemverilog
always_ff @(posedge clk) ...                                     // ✔ one
always_ff @(posedge clk) ... ; always_ff @(posedge clk) ...      // ✘ two
```

- Cases: G-BASE-01, G-BASE-03 (accept); G-PROC-01, G-PROC-02 (reject, rule).
- Caught by: checker.

### G.3.2 Reset shape

The process body is one of:
- `if (rst) <reset> else begin <action list> end`, where `<reset>` is non-blocking writes of reset values to
  state; or
- an action list with no reset branch, where every guard starts with `!rst &&`.

```systemverilog
always_ff @(posedge clk)
    if (!rst && i.has && o.room) begin : mv o.load(i.item); i.pop(); end    // ✔ no reset branch
```

- Cases: G-BASE-01 (reset branch), G-BASE-02 (no reset branch) (accept).
- Caught by: checker.

### G.3.3 `rst` is read only in the reset shape

`rst` may be read only as the reset test of G.3.2 or as the leading `!rst` of a guard. It must not be read in an
action body, a `wire`, or a subroutine.

```systemverilog
if (i.has) begin : mv  n <= rst ? '0 : n + 1;  i.pop(); end    // ✘
```

- Cases: G-PROC-08 (reject, rule).
- Caught by: checker.

## G.4 State and combinational logic

### G.4.1 State

The state of a G-form module is its module-level variables written by the `always_ff`, plus the channel buffers
it uses. State may have any type of S.4, including unpacked arrays (memories).

- Cases: G-TYPE-02 (accept), G-TYPE-01, G-TYPE-03.
- Caught by: –.

### G.4.2 State gets its value from reset only

State must not have a declaration initializer, and the module must not have `initial` blocks. Before the first
reset, state is undefined.

Why: synthesis accepts an initializer as an FPGA power-up value, which an ASIC flow and fw-hdl lowering do not
keep, so the design would mean different things on different targets.

```systemverilog
logic [3:0] n;            // ✔ set in the reset branch
logic [3:0] n = 4'd0;     // ✘ power-up value
initial n = 4'd0;         // ✘
```

- Cases: G-PROC-03 (reject, rule).
- Caught by: checker.

### G.4.3 Combinational logic

Combinational logic is written as continuous `assign`s to whole variables, `wire`s with an initializer
(`wire [7:0] y = expr;`), and function calls (S.7.1). No `always_comb`, `always_latch` or `always @*`. Each
continuously assigned variable has exactly one `assign`, of the whole variable.

```systemverilog
wire [7:0] nxt = cnt + 8'd1;                      // ✔
always_comb nxt = cnt + 8'd1;                     // ✘
```

- Cases: G-PROC-02 (reject, rule).
- Caught by: checker.

## G.5 Actions

### G.5.1 Every statement in the action list is a named guarded action

Each statement directly in the action list (the `else` branch of G.3.2, or the whole body without a reset branch)
must be `if (<guard>) begin : <label> ... end`, with a label and without an `else`. Labels are unique in the
module. An always-true action is `if (1'b1) begin : <label> ... end`.

```systemverilog
if (i.has && o.room) begin : mv o.load(i.item); i.pop(); end          // ✔
if (i.has && o.room) begin o.load(i.item); i.pop(); end                // ✘ no label
if (i.has) begin : a ... end else begin : b ... end                    // ✘ else at action-list level
n <= n + 1;                                                            // ✘ bare statement
if (1'b1) begin : tick n <= n + 1; end                                 // ✔
```

- Cases: G-BASE-01 (accept); G-PROC-04 (no label), G-PROC-05 (else), G-PROC-07 (bare statement) (reject, rule).
- Caught by: checker.

### G.5.2 All enabled actions fire in the same cycle

In each cycle, every action whose guard is true fires. All reads in guards and bodies, including `room`, `has`
and `item`, see the state before the clock edge; all writes take effect after it.

- Cases: G-BASE-03 (accept; several actions and an always-true action in one cycle).
- Caught by: – (semantics; lowering must preserve it).

### G.5.3 State is written with `<=`

Inside actions (and tasks they call, S.7.2), state is written only with non-blocking assignment. Variables declared
inside an action body may use `=`.

```systemverilog
if (i.has) begin : mv logic [7:0] t; t = i.item + 1; n <= t; i.pop(); end   // ✔
if (i.has) begin : mv n = i.item; i.pop(); end                               // ✘
```

- Cases: G-PROC-06 (reject, rule).
- Caught by: checker (lint may warn about mixing, but it accepts it).

### G.5.4 Two writes in one cycle: the later one in the text wins

When two actions that fire in the same cycle write one variable, the write later in the text wins (ordinary
non-blocking semantics). This is allowed. A design that relies on it should say so in a comment; otherwise make
the guards exclusive.

- Cases: G-BASE-03 (accept).
- Caught by: – (semantics).

## G.6 Channel obligations

### G.6.1 `load` needs `room`

An action that calls `o.load(...)` must have `o.room` in its guard (as a conjunct, or covering every path that
loads).

```systemverilog
if (i.has && o.room) begin : mv o.load(i.item); i.pop(); end    // ✔
if (i.has)           begin : mv o.load(i.item); i.pop(); end    // ✘
```

- Cases: G-OBL-01 (reject, tool).
- Caught by: tool: `rv_if`'s `assert (room)` in `load` fails in BMC.

### G.6.2 `item` and `pop` need `has`

An action that reads `i.item` or calls `i.pop()` must have `i.has` in its guard. A conditional use is written into
the guard by hand, e.g. `(!need_in || i.has)`.

- Cases: G-OBL-02 (reject, tool).
- Caught by: tool: `rv_if`'s `assert (has)` in `pop` fails in BMC; a read of `item` without `has` shows under
  `RV_IF_POISON`.

### G.6.3 At most one `load` and one `pop` per channel per cycle

No two actions that can fire in the same cycle may both `load` one channel, or both `pop` one channel; nor may one
action do either twice. Make the guards mutually exclusive.

```systemverilog
if (a.has && o.room)            begin : fa o.load(a.item); a.pop(); end
if (b.has && o.room && !a.has)  begin : fb o.load(b.item); b.pop(); end     // ✔ exclusive
if (b.has && o.room)            begin : fb o.load(b.item); b.pop(); end     // ✘ both can fire
```

- Cases: G-OBL-03 (reject, rule).
- Caught by: checker (static guard exclusivity, or a per-cycle call counter in `rv_if` under `FORMAL`). Today one
  item is silently lost.

### G.6.4 One module per channel side

Each side of a channel is used by exactly one module: one producer and one consumer per `rv_if` (N.2).

- Cases: G-OBL-04 (reject, tool).
- Caught by: tool: synthesis reports multiple drivers of the channel's buffer state.

## G.7 Statements in action bodies

### G.7.1 Conditionals

Inside an action body: nested `if`/`else`, `case`, `casez`, `casex` with `unique`/`priority` qualifiers, on any S.5
expression including enums.

- Cases: G-STMT-01, G-TYPE-01 (accept).
- Caught by: –.

### G.7.2 Loops and locals

`for` loops with a constant trip count, `break` and `continue`, `repeat (<constant>)`, and block-local variables.
`while`, `do`/`while`, `forever` and loops whose trip count is not an elaboration constant are not allowed.

```systemverilog
for (int k = 0; k < N; k++) begin if (hit[k]) begin sel = k; break; end end   // ✔
while (x != 0) x = x >> 1;                                                     // ✘
```

- Cases: G-STMT-02 (accept). No case tests a rejected loop (untested).
- Caught by: tool for unbounded loops (slang's unroll limit, as P-SYN-01 shows); checker otherwise.

## G.8 Several channels of one kind

### G.8.1 Lanes

A module with N inputs (or outputs) of one kind may have N separate channel ports and use them with constant
indexes (by generate or written out).

- Cases: G-PORT-06 (accept).

### G.8.2 Interface-array ports with constant indexes

A port may be an array of channel modports (`rv_if.cons in [N]`). It must be selected only with elaboration
constants (IEEE 1800-2023 23.6): literals, parameters and genvars. A procedural `for` loop variable is not a
constant, even when the loop has constant bounds.

```systemverilog
if (in[0].has && o.room) begin : f0 ... end                              // ✔
for (int k = 0; k < N; k++) if (in[k].has) ...                          // ✘ non-constant select
```

- Cases: G-PORT-02 (accept), G-PORT-03 (reject, tool).
- Caught by: tool: elaboration reports a non-constant interface-array index.

### G.8.3 Variable-index channel selection uses `rv_vec_if`

To choose a channel by a variable index, use an `rv_vec_if` consumer port (CH.7): `in.has[j]`, `in.item[j]`,
`in.pop(j)`.

- Cases: G-PORT-04 (accept).

### G.8.4 No virtual interfaces

Virtual interfaces (including an array of them aliasing an interface-array port) are not allowed in G-form. They
are legal SV and simulate, but do not synthesize; they are a P-form candidate only.

- Cases: G-PORT-05 (reject, tool).
- Caught by: tool (synthesis).

## G.9 Subroutines

A G-form module may call functions (S.7.1) and tasks without timing control (S.7.2). A task called from an action
is part of that action: its writes follow G.5.3 and its channel calls count for G.6.

- Cases: G-SUB-01, G-SUB-02 (accept; they cite S.7.1 and S.7.2).

## G.10 Synthesizable as written

The G-form design text, with the reference `rv_if`, must pass elaboration, lint and synthesis with an ordinary SV
toolchain, without fw-hdl lowering. A construct that needs lowering to synthesize is P-form.

- Cases: every G-form `accept` case (synth check); P-SYN-01 shows the boundary.
- Caught by: tool.

## G.11 Verification in G-form

User assertions about a G-form module go in verification text (S.1.2): a separate clocked block under
`` `ifdef FORMAL `` (or a bound checker), which may read state and channel signals (`has`, `room`, `item`,
`valid`, `ready`) and must not write them. They are not actions and are exempt from G.3.1 and G.5.

```systemverilog
`ifdef FORMAL
    always_ff @(posedge clk) if (!rst) a_n_range: assert (n <= 4'd9);   // ✔
`endif
```

- Cases: G-VER-01 (accept; the assertion is proven by BMC).
- Caught by: checker (writes from verification text).

## Rules without a dedicated case

G.4.1 has only accept cases; G.7.2's rejected loops, G.9 and G.10 are tested through other cases as listed. Every
G.* rule has at least one case.
