# 5. Networks and tops (N.*)

A design is a tree of modules. Its leaves are G-form, P-form or RTL modules; its inner nodes are structural
modules that only instantiate and connect.

## N.1 A structural module

A structural module contains only: channel instances (`rv_if`, `rv_vec_if`, and arrays of them), module instances,
continuous `assign`s that tie a pin-side channel signal (CH.8) to a port or to an RTL instance's port,
`localparam`s and `parameter`s, and generate constructs (N.4). It has no processes and no state of its own.

- Cases: every case's `conf_top`; N-GEN-01, N-HIER-01.
- Caught by: checker.

## N.2 One producer and one consumer per channel

Each channel instance has exactly one producer and one consumer: one module (or pin tie) on the `prod` side and one
on the `cons` side. To send one item to two consumers, write a G-form fork module that loads two outputs.

```systemverilog
rv_if #(.T(t)) c (clk, rst);
src_g a (.clk, .rst, .o(c));  dst_g b (.clk, .rst, .i(c));      // ✔
src_g a2 (.clk, .rst, .o(c));                                   // ✘ second producer
```

- Cases: G-OBL-04 (reject, tool).
- Caught by: tool for two producers (multiple drivers in synthesis). Two consumers of one `rv_if`: also multiple
  drivers (`ready`, read pointer) when both are G-form; a checker is needed when a consumer is a `mon` tap or pins.

## N.3 Mixed levels

G-form, P-form and RTL leaves may be connected in one design. G-form and P-form leaves connect by any `rv_if`;
an RTL leaf connects through a pin side (R.2).

- Cases: N-RTL-01 (accept).

## N.4 Generate constructs

Structural modules may use `generate` `for`, `if` and `case`, with genvars and parameters, to build regular
structure.

```systemverilog
rv_if #(.T(t)) c [N+1] (clk, rst);
for (genvar k = 0; k < N; k++) begin : st
    stage_g u (.clk, .rst, .i(c[k]), .o(c[k+1]));            // ✔
end
```

- Cases: N-GEN-01 (accept).

## N.5 Channel instance arrays

Channel instances may be declared as arrays (one or more unpacked dimensions) and connected element by element
with constant indexes, or whole to an interface-array port (G.8.2).

- Cases: N-GEN-01 (accept).
- Caught by: tool for non-constant indexes (as G-PORT-03).

## N.6 Per-instance parameters

Instances of one module may have different parameter values. Each instance means its own specialization.

- Cases: N-PARAM-01 (accept).
- **Tool status (fw-hdl-fe-sv).** The fe-sv emitter today keys module bodies by name, so every instance gets the
  first instance's parameters, without an error. Until fixed, use one parameterization per module per top, or give
  each variant its own module name.

## N.7 Hierarchy

Structural modules may instantiate structural modules to any depth.

- Cases: N-HIER-01 (accept; three levels).
- **Tool status (fw-hdl-fe-sv).** The fe-sv top emitter today accepts only two levels (a top of leaves and slot
  channels). Flatten until fixed.

## N.8 One clock domain

All G-form and P-form leaves in a design share `clk` and `rst` (S.2). Clock-domain crossings are RTL leaves.

- Cases: none (untested).
- Caught by: checker.
