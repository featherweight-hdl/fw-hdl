# Sync→function crossing: monitors without calling functions from sync code

Plan step 10 of `protocol-docs-rewrite.md` (§2a). Draft, 2026-11-28.

## User benefit

A monitor's pin logic lowers to RTL as it stands. Scoreboards, coverage and
checkers subscribe to the monitor as plain functions, and they work the same
whether the monitor runs in rt-sv or as lowered RTL behind a bridge. The
user writes one function per thing they want to see. They never write a
mailbox, a `run()` loop or a depth, and they can't lose a beat because a
consumer fell behind.

## §0 Status

- 2026-11-28: draft. Owner: monitors almost always talk to functions, not
  tasks. A crossing is still wanted, because sync code shouldn't call user
  functions either. Open questions in §6 await the owner.
- 2026-11-28: owner accepted every §6 recommendation: name
  `fw_sync_notify`/`fw_notify_if`; one `give` per crossing per edge
  (`FW-E-NOTIFY-MULTI`); creation order across crossings; monitor hooks
  dropped, subscribers only; notify phase before release. §7 step 1 next.
- 2026-11-28 (uncommitted): §7 step 1 done (binding `fw_sync_notify.svh`,
  `fw_notify_if.svh`; processes.md "Notify crossings" N1-N8 and lowering;
  `FW-E-NOTIFY-MULTI`; scenarios `notify_ok`, `notify_side_bad`,
  `notify_multi_bad`, `notify_signal_bad`; docs api/processes.rst,
  protocols.rst, std.rst, skill). Step 2 done (rt-sv `__fw_rt_xn_t`,
  delivery in the release; 4/4 notify scenarios pass; a late-delivery
  mutant fails `notify_ok`). Step 4 partly done: IR `SyncXingDir.NOTIFY`,
  zuspec-synth lowering (valid/data, no ready) and side checks, zuspec-fe-sv
  ProcMapper, fe-sv create/subscribe and `test_notify_ports`/`_lint`;
  fe-sv conformance: `notify_multi_bad`, `notify_signal_bad` PENDING (no
  static N8 / subscriber check yet). zuspec-be-sv shell and bridge refuse a
  notify crossing (step 5). Step 3 done: `fw_rv_monitor` gives to
  `pre_x`/`post_x`, hooks dropped, `add_listener` subscribes
  `fw_rv_mon_fwd` adapters (also when called before the monitor's
  `build()`, as GenKit's `<p>_monitor` does, so generated monitors need no
  change); rt-sv `rv_b2b`, `pin_bridge_rv` and fe-sv `rv_mon_mixed` use a
  listener. Tests: rt-sv 27 passed; fe-sv 486 passed, 9 skipped (2 new
  PENDING); zuspec-fe-sv 172; zuspec-be-sv 265 passed; zuspec-ir-core 263;
  zuspec-synth 1347 passed (same failures as before); wb_xtor 11; Sphinx 0
  warnings.
- 2026-11-28 (uncommitted): step 4 done. Static N8: zuspec-synth
  `check_sync_xing` reports two `give` statements on one notify crossing
  in one statement sequence of a step block (gives on separate branches,
  under expression conditions or in called functions are left to run
  time). Static N4: fe-sv records `subscribe`/`unsubscribe` at
  elaboration (`FeRt.subs`) and `domains.notify_signal` scans each
  subscriber's `notify` (ProcMapper's `_Scan`), follows the paths it names
  through the subscriber's field values, and reports `FW-E-TASK-SIGNAL` on
  the signal's component (as rt-sv). It follows calls within the
  subscriber's class only, so a signal touched in what `notify` calls on
  another object (a listener behind `fw_rv_mon_fwd`) is left to run time.
  fe-sv conformance: no notify scenario is PENDING now.
- 2026-11-28 (uncommitted): step 5 done (§8). std `fw_sync_notify_ep`;
  zuspec-be-sv shell (`<n>_next`), fw-hdl and plain bridges
  (`<n>_subscribe`/`<n>_unsubscribe`, delivery forked by `run()`), cocotb
  bridge (both wait modes). Tests: fe-sv `test_notify_mixed` (lowered owner
  + `fw_sync_notify_ep` = class model, edge for edge),
  `test_notify_xtor_plain_sim`, `_fw_sim`, `_cocotb[event|edge]` (each
  item checked against the edge it arrives at); be-sv unit `test_notify*`.
  Suites (final): fe-sv 495 passed, 7 skipped; rt-sv 27 passed;
  zuspec-be-sv 270 passed, 4 skipped; wb_xtor 11 passed; Sphinx clean;
  zuspec-synth 1347 passed (same failures as before).
- 2026-11-28: **superseded in direction by `posted-api.md`** (owner):
  subscribers become comb evaluation over posted method ports, with
  generated latches and a library of comb→task crossings. What of steps
  1-5 is kept or reworked is in posted-api.md §7. Work continues there.
- Left (before the redirection): GenKit `<p>_monitor` and `fw_rv_monitor` through the xtor shell
  (a monitor's notify crossings now emit; its `add_listener` is class
  code the bridge doesn't have, §8); §8's open points for the owner.

## §1 Why

Today `fw_rv_monitor::step()` (std `fw_rv_xtor.svh`) calls its `pre`/`post`
hooks and every attached `fw_rv_mon_listener` straight from the step block.
That is user code running as sync code:

- **It doesn't lower.** A step block is RTL; a listener is a scoreboard. The
  lowerer either has to drop the calls, which is a silent hole, or refuse the
  monitor.
- **It breaks the edge model.** A listener that writes a field, or calls
  `try_put` on a `fw_to_sync`, does it in the middle of the step phase. Whether
  another step block sees the change depends on block order (X4/X5 exist to
  rule that out).
- **It has no bridge story.** When the monitor core is RTL, someone has to sample
  its output and call the listeners. Today nothing defines that.

`fw_from_sync` (sync→task) is the wrong shape for this. It has one consumer,
a bounded depth and backpressure, and a monitor can't apply backpressure.
With function consumers that problem goes away: functions take no time, so
every item can be delivered at the edge that gave it. Nothing is buffered
across edges, so there is no depth and nothing overflows.

## §2 The construct

| | Sync side (the owner's `step`) | Function side |
|---|---|---|
| `fw_sync_notify #(T)` | `give(t)` (`step` only; always succeeds) | `subscribe(s)`, `unsubscribe(s)`; `s.notify(t)` is called |

```systemverilog
interface class fw_notify_if #(type T = bit);
    pure virtual function void notify(input T t);
endclass

class fw_sync_notify #(type T = bit) extends fw_object;
    extern static function this_t create(string name, fw_object parent);
    extern function void give(input T t);                 // step() only
    extern function void subscribe(fw_notify_if #(T) s);
    extern function void unsubscribe(fw_notify_if #(T) s);
endclass
```

Like the task-sync crossings, it is created in `build()` and belongs to its
owner, whose clock and reset domains it shares.

## §3 Rules (for `processes.md`, a section after "Task-sync crossings")

- **N1 Sides.** Only the owner's `step` blocks call `give`. Anywhere else,
  including in `comb`, it is `FW-E-XING-SIDE` / `FW-E-XING-COMB` (the same
  codes as X1/X2). Any code that isn't sync code may call `subscribe` and
  `unsubscribe`.
- **N2 Delivery at the edge.** Items given at edge *k* are delivered at edge
  *k*, in a **notify phase**. That phase comes after *k*'s update and settle,
  and before *k*'s release, when the task code waiting on *k* resumes. Each
  item goes to every subscriber.
- **N3 Order.** Items are delivered in crossing order, then give order within
  a crossing, then subscription order. Crossing order is the order the
  crossings were created in elaboration. Two crossings in one component
  therefore deliver in the order `build()` created them.
- **N4 Subscribers are non-sync code.** `notify` is a function, so it can't
  block. It may write component fields and call the process side of a
  task-sync crossing (`try_put`, `try_get`); X3 applies to those calls. It may
  not touch signals (`FW-E-TASK-SIGNAL`, as for task code). It sees the state
  after edge *k*.
- **N5 No buffering.** Nothing is kept past the notify phase. With no
  subscribers, an item is dropped, and that is not an error.
- **N6 Reset.** An item given at an edge where the owner's reset is asserted
  is dropped (as in X8).
- **N7 Subscription changes.** A `subscribe` or `unsubscribe` made inside a
  `notify` takes effect from the next item.
- **N8 One give per edge.** A second `give` on one crossing at one edge is
  `FW-E-NOTIFY-MULTI`, on the crossing; the item is dropped. Static where
  provable, at run time otherwise.

## §4 Lowering and bridges

- **Lowered owner.** Each `fw_sync_notify` becomes an output stream with no
  ready: `out x_valid`, `out T x_data`, for one cycle per `give` (N8). The function
  side is never lowered.
- **Bridge.** When the owner is RTL (a `fw_pin_bridge` bench, or the
  fw-hdl, plain-SV or cocotb flavours of the xtor shell), the bridge samples
  `x_valid`/`x_data` at the edge and runs the notify phase itself. In plain
  SV this is a function call. In cocotb it calls a Python callback. This is
  the "consumers only get API refs" contract of the transactor bridge.
- **Static checks.** zuspec-synth `check_task_signal` treats each subscriber
  `notify` as non-sync code. The fe-sv IR gets a crossing kind next to
  `fw_to_sync`/`fw_from_sync` (`PortCall`/`ApiImpl` in zuspec-ir-core).

## §5 What changes in std

- `fw_rv_monitor` gets two crossings, `pre_x` and `post_x`, created in that
  order. `step()` only calls `give` on them.
- The `pre`/`post` hooks go; a user subscribes instead.
- `add_listener(l)` subscribes two small adapters that forward to
  `l.put_pre` and `l.put_post`. The kit-generated `_listener` /
  `_listener_fanout` classes subscribe the same way, so the fan-out moves
  into the crossing.
- The `<p>_monitor` classes that GenKit generates follow the same pattern
  (one pair of crossings per channel).
- A task-level consumer, the rare case, subscribes a function that calls
  `try_put` on a mailbox it owns. That is ordinary non-sync code, and needs
  no new construct.

## §6 Decisions (owner, 2026-11-28)

1. **Name:** `fw_sync_notify #(T)`, subscribers implement `fw_notify_if #(T)`.
2. **One `give` per crossing per edge** (N8), in rt-sv as well as lowered,
   so the two agree. A per-crossing `max_per_edge` that widens the port can
   come later if a user needs it.
3. **Order across crossings:** creation order (N3), each crossing typed by
   its API call.
4. **Monitor hooks dropped:** subscribers are the only way to observe.
5. **Notify phase before release** (N2): task code woken at *k* sees what
   subscribers did.

## §7 Steps

1. Spec: binding `fw_sync_notify.svh` and `fw_notify_if.svh`, rules
   N1–N7 in `processes.md`, diagnostics. Conformance scenarios
   `notify_ok` (same-edge delivery, fan-out, order, field writes visible to
   task code at *k*), `notify_side_bad`, `notify_comb_bad`, `notify_reset`,
   and `notify_signal_bad` (a subscriber reads a signal).
2. rt-sv: the crossing, and the notify phase in `fw_rt_kern` between settle
   and release.
3. std: rework `fw_rv_monitor` and `fw_rv_mon_listener` (§5); `proto_xtor`
   and rt-sv `pin_bridge_rv.sv` still pass.
4. fe-sv / zuspec: IR crossing kind, `check_task_signal` coverage of `notify`,
   and lowering to `x_valid`/`x_data`.
5. GenKit `<p>_monitor` and the xtor-shell bridges (plain SV, cocotb).
6. Docs: `protocols.rst` monitor section, `std.rst`, and the skill.

## §8 Step 5: lowered owners (2026-11-28)

The function side is never lowered (§4). Three places run it for an owner
that is RTL:

- **Mixed simulation (fw-hdl-rt-sv):** std `fw_sync_notify_ep #(T)`, the
  outside of the crossing, as `fw_from_sync_ep` is for a `fw_from_sync`.
  Inputs `valid` and `data` (from the owner's `<x>_valid`/`<x>_data`), its
  own `fw_sync_notify #(T) x`, and a `step` that gives `data` at each edge
  where `valid` is 1. Subscribers call `ep.subscribe(s)` (or
  `ep.x.subscribe(s)`). Delivery is the kernel's, so N2-N7 hold unchanged.
- **Xtor shell, SV bridges:** the interface gets `<n>_next(output T item)`,
  which returns the item of the next edge that has one. The bridge holds
  the subscribers and has `<n>_subscribe(s)` / `<n>_unsubscribe(s)`;
  `run()` forks one delivery loop per crossing
  (`vif.<n>_next(item)`, then `notify` on a copy of the list). In the
  fw-hdl flavour a subscriber is `fw_notify_if #(T)`, with `T` spelled as
  the class model's item (`bit [7:0]`, not the port's `logic [7:0]`), so
  a subscriber written for the class transactor fits. The plain flavour
  has no fw-hdl, so it generates an interface class `<bridge>_<n>_sub`
  (its own `.svh`, included ahead of the bridge).
- **cocotb bridge:** `<n>_subscribe(fn)` / `<n>_unsubscribe(fn)` with a
  Python callable; `fn(item)` is called after the edge. Delivery starts
  when the bridge is built (as the `fw_from_sync` receiver does), so it
  needs no `run()`.

Delivery in the bridges runs on a thread woken by the edge, not in the
kernel's release, so N2's "before task code resumes" is not ordered
against other threads woken by the same edge; each item still arrives at
its edge, before the core's registers change.

Open points for the owner:

1. **Bridge API naming.** Against the class transactor a consumer writes
   `x.seen.subscribe(s)`; against a bridge, `b.seen_subscribe(s)`
   (matching the interface's `<n>_put`/`<n>_get` naming). A member object
   (`b.seen.subscribe(s)`) would make consumer code identical, at the cost
   of a small std helper class per flavour.
2. **Monitors through the shell.** `fw_rv_monitor`'s `add_listener` is
   class code, not IR; a generated bridge for a monitor offers only the
   per-crossing `pre_x_subscribe`/`post_x_subscribe`. Either GenKit
   generates a listener adapter for bridges, or listeners subscribe per
   crossing.
