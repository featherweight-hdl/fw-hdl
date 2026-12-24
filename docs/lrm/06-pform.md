# 6. P-form (P.*)

A P-form module states the order of a module's channel operations as one sequential program with blocking
`get`/`put`. It is simulation-legal SV; fw-hdl lowering makes it synthesizable. Use it for long, data-dependent
sequences where throughput is not critical. P-form is opt-in; G-form is the default.

## P.1 P-form needs lowering

A P-form module is legal SV that simulates, but is not synthesizable as written: its `get`/`put` are timing controls
inside a process. A synthesizable design reaches RTL from it only through fw-hdl lowering. A module that is
synthesizable as written should be G-form.

- Cases: P-SYN-01 (reject, tool: synthesis fails with a timing-control error, or on slang's loop unroll limit).
- Caught by: tool.

## P.2 One sequential process

The design text has exactly one `always begin ... end` with no sensitivity list. Its body behaves as an implicit
`forever`. No `always_ff`, `always_comb`, `initial` or instances.

```systemverilog
(* fw_form = "p" *)
module sum_p (input logic clk, input logic rst, rv_if.cons i, rv_if.prod o);   // ✔
    always begin
        logic [7:0] x, acc;
        acc = '0;
        do begin i.get(x); acc = acc + x; end while (x != 0);
        o.put(acc);
    end
endmodule
```

- Cases: P-SYN-01 (the module under test). Rejected shapes untested.
- Caught by: checker.

## P.3 Ports and state

Ports follow G.2.1. Module-level variables may exist and are written only by the process. No module-level
`assign` or `wire`.

- Cases: none (untested). Caught by: checker.

## P.4 Waiting happens only in `get` and `put`

The process contains no `@`, `#`, `wait`, `fork` or `disable`. All waiting is inside `get`/`put` (CH.6).

- Cases: none (untested). Caught by: checker.

## P.5 Every loop that iterates over cycles waits

Every path round a `while`, `do`/`while` or `forever` loop contains a `get` or `put`. A loop that completes in one
cycle is a `for` loop with a constant trip count.

```systemverilog
while (n != 0) begin o.put(v); n = n - 1; end           // ✔
while (n != 0) n = n - 1;                               // ✘ no wait on the path
```

- Cases: none (untested). Caught by: checker (simulation hangs).

## P.6 `get` and `put` are statements

`get` and `put` appear only as statement calls, never in an expression or loop condition.

- Cases: none (untested). Caught by: tool (they are tasks; SV rejects a task in an expression).

## P.7 Functions

P-form may call functions (S.7.1) in the LRM.

- **Tool status (fw-hdl-fe-sv).** Lowering rejects every function call today (`the call 'f()' is not lowered to
  RTL`); write the datapath inline until fixed.

## P.8 Reset

Reset restarts the process at the top of its loop. A reset in the middle of a sequence is not modelled.

- Cases: none (untested). Caught by: none.

## P.9 Meaning

The process is sequential: concurrency comes from separate modules, never from inside one. Its meaning is the order
and content of the items on each channel. Lowering must preserve that order; it may change cycle counts.

- Cases: none (untested; checked per design by comparing item streams).

## P.10 The P API is not compiled for synthesis

`rv_if` compiles `put`/`get` only when `SYNTHESIS` is not defined, so synthesis of a P-form module fails at the
`get`/`put` call. With `FW_RV_IF_P_API` defined, the API is compiled and synthesis fails on its timing control
instead. Either way a P-form module cannot reach a netlist without lowering.

- Cases: P-SYN-01 (reject, tool).
- Caught by: tool.

## Proposed conveniences (not normative)

Further simulation constructs P-form could accept (hierarchical references lowered to ports, debug layers, a
register-model handle, collect-anywhere items, small sugar, limited width unification) are proposals in
[`docs/design/pform-conveniences.md`](../design/pform-conveniences.md). A construct is admitted only if its lowering
is deterministic and local, the lowered G-form behaves cycle-for-cycle like the P-form simulation, and the output
stays readable. None is part of this LRM yet.
