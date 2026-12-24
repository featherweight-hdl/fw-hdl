# 3. Channels (CH.*)

G-form and P-form modules exchange data only through channels. fw-hdl has one channel kind, the ready/valid
channel `rv_if`, and one multi-lane variant, `rv_vec_if` (CH.7). The reference implementation used by the
conformance suite is `conformance/gform/lib/rv_if.sv`. Other interface kinds named in older style notes
(`lvl_if`, `vld_if`, `rr_if`, `order_if`, `rv_fifo`) do not exist.

## CH.1 Declaration

```systemverilog
rv_if #(.T(<packed type>) [, .BUF(n)] [, .PUT_TASK(0)] [, .GET_TASK(0)]) name (clk, rst);
```

- `T`: the payload, a packed type (S.4.2). It carries no `valid`/`ready`.
- `BUF`: the depth of each side's buffer, 0 or a power of two (default 1). It affects timing only (CH.9).
- `PUT_TASK`, `GET_TASK`: 1 (default) makes that side a buffer used by a module through a modport; 0 makes it pins
  (CH.8).

Modports: `prod` (the producer: `room`, `load`, and `put` in simulation), `cons` (the consumer: `has`, `item`,
`pop`, and `get` in simulation), and `mon` (read only: `valid`, `ready`, `data`, `xfer`).

- Cases: every case.

## CH.2 Transfer

An item is transferred on a rising edge of `clk` when `valid && ready && !rst`. At most one item is transferred per
channel per cycle. Items arrive in the order they were produced; none is lost or duplicated.

- Cases: every case (BMC and lint); no dedicated case.
- Caught by: –.

## CH.3 Producer hold

Once `valid` is high it stays high, with `data` unchanged, until the transfer. The channel is irrevocable.

- `rv_if` asserts this under `FORMAL` on module-driven producer sides (`a_hold`). A pin side driven by RTL must keep
  it too (R.2), but the channel does not check it there.
- Cases: every BMC run checks `a_hold`; no case breaks it (an RTL side breaking it is untested).
- Caught by: tool (BMC) on buffer sides; checker on pin sides.

## CH.4 No combinational ready-to-valid path

On a buffer side, `valid` and `ready` are buffer state, so neither depends combinationally on the other side.
An RTL pin side may make `ready` depend on `valid` but must not make `valid` depend on `ready`.

- Cases: N-RTL-01 (the RTL side's `ready` depends on its own state and the output's `ready`, not on `valid`).
- Caught by: checker.

## CH.5 The G API

Used by G-form modules and the tasks they call (S.7.2). All calls are non-blocking and have no timing control.

| member | side | meaning |
|---|---|---|
| `room` | prod | the producer buffer can take an item this cycle |
| `load(d)` | prod | put `d` in the producer buffer; seen from the next cycle |
| `has` | cons | the consumer buffer holds an item |
| `item` | cons | the oldest item; defined only while `has` |
| `pop()` | cons | release `item`; seen from the next cycle |

- `room`, `has` and `item` read the state before the edge, like every other read in a G-form action (G.5.2).
- An item stays in the consumer buffer until `pop()`. A consumer that does not pop holds the channel.
- The obligations on callers (load needs room, item and pop need has, one load and one pop per cycle, one module per
  side) are G.6.
- Under `RV_IF_POISON`, `item` is a free value (formal) or random (simulation) while `!has`, so a read of `item`
  without `has` shows up in BMC or simulation.
- Cases: every G-form case; G-OBL-01..04 for the obligations.

## CH.6 The P API

Used by P-form modules. `get(x)` blocks while the consumer buffer is empty, then takes the item. `put(v)` blocks
while the producer buffer is full (`BUF > 0`), or until its own transfer (`BUF = 0`). Both contain timing
control, so `rv_if` compiles them only when `SYNTHESIS` is not defined (or `FW_RV_IF_P_API` is); see P.10.

- Cases: P-SYN-01.

## CH.7 Variable-index lanes: `rv_vec_if`

`rv_vec_if #(.T(t), .N(n))` is `n` consumer lanes in one interface, for a module that must choose a lane by a
variable index (an arbiter). Its consumer modport gives `has[i]`, `item[i]` and `pop(i)`, with `i` any expression.

- One module owns the consumer side of all lanes: a variable-index `pop(i)` writes the whole lane-pointer vector,
  so two modules popping different lanes would be two drivers (G.6.4).
- The producer side is pins. Each lane is tied to its producer with `assign`s, or to a plain `rv_if` whose
  consumer side is pins.
- Each lane has `BUF = 1`.

```systemverilog
module arbv_g #(int N = 3) (input logic clk, input logic rst, rv_vec_if.cons in, rv_if.prod o);  // ✔
  ... if (!done && in.has[j]) begin o.load(in.item[j]); in.pop(j); ... end
```

- Cases: G-PORT-04 (accept).
- Caught by: tool for a second module on the consumer side (multiple drivers).

## CH.8 Pin sides

A side with `PUT_TASK(0)` or `GET_TASK(0)` has no buffer: its `valid`/`data` (producer) or `ready` (consumer) are
driven from outside the channel, by `assign`s to the top's pins or by an RTL module (R.2). The other side keeps
its buffer and API.

- Cases: every case (the harness ties channels to `conf_top` pins), N-RTL-01.

## CH.9 Buffering is not meaning

`BUF` (and any buffering lowering adds) changes when items move, never which items move or in what order. A
correct G-form or P-form design gives the same item stream on every channel for any `BUF >= 1`. fw-hdl lowering
ignores `BUF` and takes buffering from its own options.

- Cases: none (untested).
- Caught by: none.
