# 2. RTL (R.*)

RTL is the pin- and cycle-level description: the target of fw-hdl lowering, and the level of hand-written
neighbours (pin wrappers, existing IP, clock and reset adapters).

## R.1 An RTL module

An RTL module is any module whose design text is synthesizable SV within the common rules (01-common). It may
have pin ports of any direction, any number of `always_ff`, `always_comb` and `always_latch` processes, continuous
assignments, instances and generate constructs. None of the G-form process rules (G.3–G.7) apply.

- Cases: N-RTL-01 (`rtl_skid`: pins, `assign`s and an `always_ff` with an `else if` chain).
- Caught by: tool.

## R.2 Joining RTL to G-form and P-form modules

An RTL module exchanges items with a G-form or P-form module only through an `rv_if` whose side towards the RTL
module is pins (`PUT_TASK(0)` when the RTL module produces, `GET_TASK(0)` when it consumes, CH.8). The RTL module
drives and reads that side's `valid`, `ready` and `data` and must keep the channel protocol (CH.2–CH.4). It must
not call the G API or P API, and must not reach into another module's state.

```systemverilog
rv_if #(.T(logic [7:0]), .PUT_TASK(0)) m (clk, rst);              // ✔ RTL produces on pins
rtl_skid r (.clk, .rst, .iv(i_valid), .ir(i_ready), .id(i_data),
            .ov(m.valid), .orr(m.ready), .od(m.data));
pass_g   u (.clk, .rst, .i(m), .o(o));

rv_if #(.T(logic [7:0])) m2 (clk, rst);                            // ✘ both sides are buffers, but
assign m2.valid = rtl_v;                                           //   RTL drives the producer side
```

- Cases: N-RTL-01 (accept).
- Caught by: tool for the rejected example (two drivers of `valid`, as in G-OBL-04); checker for an RTL side that
  breaks the protocol on a pin side (the channel only asserts the hold rule on module-driven sides).

## R.3 Clock and reset at the boundary

An RTL module joined to G/P modules uses the shared `clk` and `rst` (S.2) on the channel side it shares. Other
clock domains and reset styles are allowed inside RTL and must be crossed or adapted there.

- Cases: none (untested).
- Caught by: none.
