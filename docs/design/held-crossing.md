# Held crossings: values stable for an operation window

Status: decided, being implemented (wb_dma batch 4, item S2b). Construct gap: construct-gaps.md,
"Shared state read by reference with a hold obligation".

## Problem

Task code (`run()`) may only touch other components' state through task-sync
crossings and API calls (`FW-E-TASK-SIGNAL`). A crossing passes values *by copy*:
`starts.get(s)` lowers to a queue register plus the local `s`. When the value is
a block of configuration that software set up before starting the operation, the
copy is pure overhead. In wb_dma the channel settings (171 bits) exist three
times in the engine: 345 of its 809 flops. The reference RTL reads the channel
registers live, relying on an unwritten rule: software does not rewrite a
channel's settings while that channel is busy.

## The idea

Make that rule a stated contract, on the crossing, instead of breaking the
task-code rule. The crossing still marks where the operation starts, so
`run()` stays task code that talks only through crossings; what changes is
that the value is *held* by the producer rather than copied by the consumer.

```systemverilog
fw_from_sync_held #(eng_start_t) starts;
...
starts.get(s);      // window opens: s is a view of the producer's value
...                 // run() reads s.adr0, s.am0 ... (lowered: wires to regs_c)
starts.done();      // window closes (implicit at the next get() if omitted)
```

- **Window**: from the `get()` that returns the value to the matching
  `done()` (or the next `get()`).
- **Producer obligation**: the expression the producer `put()`s must not
  change while the window is open. For a register-backed value this is a
  hardware/software contract: software must not write those fields while the
  channel is busy.
- **Consumer rule**: `s` is read-only in `run()` (a write to it is an error,
  `FW-E-HELD-WRITE`); a field that run() must update (wb_dma's `ptr`
  write-back) is copied explicitly into a local, so only the fields that
  really change cost flops.

## Lowering

- No queue register and no local copy: `s.f` lowers to the producer's source
  signal (for wb_dma: the `regs_c` channel fields muxed by the started channel
  number, which is itself registered at the start).
- The crossing keeps its valid/ready handshake (start) and gains a `busy`
  (window-open) signal that the producer side can see.

## Checking the contract

Three levels, all generated from the one declaration:

1. **Simulation**: an assertion on the producer side, `busy |-> $stable(src)`,
   names the field that changed. Bench tests that write a busy channel's
   settings fail loudly instead of behaving unpredictably.
2. **Static (lowering)**: when the put expression is a register whose writers
   are all known (a CSR block), the lowering reports any write path not
   gated by `busy`, as a warning, or an error when the register map says
   the field is software-writable without a guard (below).
3. **Hardware/software interface**: the register map gets a field attribute
   `stable_while(<busy>)`. The generated driver/RAL checks it (precondition on
   the write op; hw-sw-interface.md op contracts, C1), and the generated
   documentation states it. Optional `enforce`: the hardware ignores writes
   while busy (a write-enable gate, a few cells), for designs that must be
   robust to misbehaving software.

The default for wb_dma is contract-only (assertion + register-map attribute),
matching the reference: it does not block writes to a busy channel.

## Why on the crossing, not as a relaxed `FW-E-TASK-SIGNAL`

Allowing `run()` to read any `fw_input` "held stable while busy" needs the
lowering to infer which window the stability covers and who promises it. The
crossing already names both ends and the start event; adding the end of the
window and the hold flag is a small, local extension, and the default (copy)
stays the safe choice when nobody can promise stability.

## Decided

Owner answers, 2026-12-07 (wb_dma batch 4, S2b.1):

- Name: a separate class `fw_from_sync_held #(T)`, not a `HOLD` parameter on `fw_from_sync`.
- Window end: explicit `starts.release()`; the next `get()` closes an open window as a fallback.
- `fw_to_sync` (consumer promises to read in time): later, not in this item.
- wb_dma: contract only (`busy |-> $stable` assertion in simulation, `stable_while(busy)` note on the register fields); hardware does not block writes to a busy channel.
- Method name (S2b.3, 2026-12-07): `release` is a SystemVerilog keyword (`force`/`release`), so the window-closing method is `done()`; the sync side reads the window as `busy()`.
