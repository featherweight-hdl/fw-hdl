# verilog-axi: what the analysis sees, and the case for protocol kits

Exploration run of `fw-hdl-analyze survey` on Alex Forencich's
[verilog-axi](https://github.com/alexforencich/verilog-axi) (commit `516bd5d`, 2025-02-27).
Nothing was tuned, so this is a third untuned design after wb_dma and wb_conmax
([second-design.md](second-design.md)). The first pass made no tool changes. The second pass
(same day) fixed the crash and the coding-style blind spots; see
[Fixes made](#fixes-made-second-pass). What is left is under follow-ups. Further analysis and
the protocol kits move to a fw-verilog-axi packet ([Handoff](#handoff-to-fw-verilog-axi)).

## What ran

- Structural survey (no reports) on 11 tops, default parameters: `axi_dma`, `axi_cdma`,
  `axi_crossbar`, `axi_interconnect`, `axi_adapter`, `axi_fifo`, `axi_register`,
  `axil_reg_if`, `axi_ram`, `axi_vfifo_raw`, `axil_cdc`. After the fixes, 15 tops (adding
  `axil_register`, `axi_dp_ram`, `axil_crossbar`, `axil_interconnect`).
- Full survey (STA, register map, area) on `axi_dma`. Reports come from the wb_dma recipe:
  flat sky130hd tt, `abc -D 10000`, OpenSTA at 10 ns, no buffering or resizing. The script is
  in [`analysis/flows/verilog_axi/ref_reports.sh`](../../analysis/flows/verilog_axi/ref_reports.sh).
- yosys-slang will not elaborate `axi_crossbar` or `axi_adapter`, because of initial-block
  parameter checks and an NBA in design initialization. Only `axi_dma` has reports.

```sh
git clone https://github.com/alexforencich/verilog-axi; R=verilog-axi/rtl
fw-hdl-analyze survey $R/*.v --top axi_dma -I $R -o out/axi_dma
AXI_RTL=$R analysis/flows/verilog_axi/ref_reports.sh axi_dma rep/axi_dma
fw-hdl-analyze survey $R/*.v --top axi_dma -I $R --sta-report rep/axi_dma/ref_sta.txt \
    --regs rep/axi_dma/ref_regs.txt --area-report rep/axi_dma/ref_area.txt -o out/axi_dma_sta
```

## Results

First pass, before the fixes:

| Top | Matches | Boundaries | What stands out |
|---|---|---|---|
| `axi_dma` | 103 (82 recurrence, 9 fifo, 7 wide_mux) | 4 | recurrences dominate the ranking; the FIFO is split per field |
| `axi_cdma` | 59 (51 recurrence) | 0 | one flat module, so no boundaries at all |
| `axi_register` | 2 (both `pin_interface` poor fit) | 4 | **0 skid buffers found in a module made of skid buffers** |
| `axi_fifo` | 10 (8 recurrence) | 4 | the FIFO itself is not matched |
| `axi_adapter` | 2 (`pin_interface`) | 4 | width converter, nothing matched |
| `axil_cdc` | 6 (4 `fixed_delay` negatives) | 4 | the CDC handshake is ruled *out* |
| `axi_crossbar`, `axi_interconnect` | crash | - | `blocks.py:548`: `SubroutineSymbol` has no `procedureKind` |

After the fixes (handshake stages counted per data port, so one AW slice is 9 matches):

| Top | Matches | `handshake_register` | `skid_buffer` | Note |
|---|---|---|---|---|
| `axi_register` | 30 | 20 (AW, B, AR) | 5 (W, R) | all 5 channels; defaults: W, R skid, others simple |
| `axil_register` | 16 | 9 (all 5 channels) | 0 | all simple (half-rate) buffers |
| `axi_crossbar` | 442 | 80 | 20 | a slice on every port's channel, pairings checked |
| `axil_crossbar` | 312 | 20 | 16 | as above |
| `axi_interconnect` | 36 | 0 | 0 | surveys (crashed before) |
| `axi_dp_ram` | 79 | 0 | 0 | 20 false skid matches seen mid-fix, now gone (fix 6) |
| `axi_dma` | 104 | 0 | 0 | unchanged: its handshakes sit in FSMs, not slices |

Pairings were checked by hand: every stage is `s_*valid -> m_*valid` (or `m_* -> s_*` for B
and R) with that channel's own ready. With every `*_REG_TYPE` = 0 (bypass) nothing matches;
with every type set to 2, every channel is a `skid_buffer`.

`axi_dma` with timing reports:

- WNS −37.6 ns at 10 ns (min period 47.6 ns), 166.7k um², 4329 flops.
- All of the worst path groups start at a **FIFO read pointer**:
  - `axi_dma_wr.status_fifo_rd_ptr_reg[0]`: fanout 457, then a NOR2 with fanout 319;
  - `axi_dma_wr.out_fifo_rd_ptr_reg[0]`: fanout 349;
  - `axi_dma_rd.out_fifo_rd_ptr_reg[0]`: fanout 301.
- The FIFO storage maps to flops, so each read is a deep mux driven straight off the
  pointer. As with wb_dma's fanout-139 path, the unbuffered flow inflates the absolute number.
  The *location* is real, though: the FIFO read port into the output registers.
- The tool's top findings miss it. They are 82 `recurrence_on_critical_path` findings that tie
  at −37.6 ns: attribution is per instance, so every recurrence in `axi_dma_wr` gets the
  instance's worst path. `status_fifo` is not matched as a FIFO, so the finding that should
  win (a FIFO read port, a channel with a choice of storage) is missing.

## What we learned

**1. Forencich's two coding idioms hid handshakes from the detectors (fixed).**
`handshake_register` and `skid_buffer` found a stage only when the hold was written in the
clocked block with the reset first. A two-module check showed it (same function in each
style):

| Style | Before | After |
|---|---|---|
| `always @(posedge clk) if (rst) v<=0; else if (s_ready) v<=s_valid;` | yes | yes |
| same, but `d` (no reset) in the same block | no | yes |
| `if (s_ready) v<=s_valid; if (rst) v<=0;` (reset last, the Forencich idiom) | no | yes |
| `v_next` in `always @*`, `v_reg <= v_next` (the `_next` idiom) | no | yes |

The whole library is written in these idioms, which is why `axi_register` came back empty.
Getting the real slices to match took more than the idioms; see the fixes below.

**2. The recurrence pattern is block-granular, so a big `always @*` floods it.** All 82
matches in `axi_dma` sit on registers whose `_next` is computed in one large FSM comb block.
The arithmetic in that block is credited to every register it writes: `tag_reg`,
`axis_id_reg` and `m_axi_awvalid_reg` all "carry `+`/`−`". About 15 are real arithmetic
recurrences: address, word and cycle counters, FIFO pointers and offsets.

**3. Boundaries only exist between instances, and bundle a whole bus.** Where boundaries exist
at all, a full AXI port is one boundary (`axi_register_wr_inst->.`, `handshake: null`) that
mixes AW, W, B and AR, R. A flat design like `axi_cdma` has none. `axi_dma` has 11
valid/ready channels on its ports, as listed in item 4, and the tool sees 4 opaque boundaries.

**4. With no protocol knowledge, AXI ports are classified as the opposite of what they are.**
`pin_interface` (poor fit, "timing an external spec fixes") fires on `m_axi_araddr` and
`m_axi_awaddr` in every AXI top. AXI fixes no timing: every channel is a valid/ready handshake
that tolerates any latency. The same gap rules out `axil_cdc` (`fixed_delay` negatives on the
CDC flag synchronizers), even though a CDC'd valid/ready channel is latency-insensitive. Also:
- `mmio_regfile` fires on `save_axi_rdata_reg` because it is loaded "under a decode of
  `m_axi_rresp`";
- the FIFO in `axi_dma_rd` comes back as six FIFOs (`out_fifo_tdata`, `_tkeep`, `_tlast`,
  ...), one per AXI-Stream field.

**5. The analysis value moves from *finding* contracts to *using* them.** In wb_dma the
payoff was discovering an unstated contract (config held while busy). verilog-axi states all
its contracts at its ports, because AXI defines them. The remaining opportunity is inside the
blocks: FIFO storage and read ports, burst and address arithmetic, the FSM comb blocks.
To get there, the tool first has to stop misreading the ports, and that is protocol knowledge.

## Fixes made (second pass)

Each fix has a fixture in `analysis/tests/fixtures/sv/two_process.sv` (model) or
`analysis/tests/fixtures/sv/patterns/buffers_twoproc.sv` (patterns). The suite is 192 pass,
1 skip, and the wb_dma acceptance ranking is unchanged.

1. **Crash.** `model/blocks.py` skips functions and tasks in the slang proc listener; they are
   read at their call sites. The crossbars and interconnects now survey.
2. **Net declaration initializers were missing from the model.** `wire w = expr;` is not
   reported by slang's analysis manager, so those wires had no driver, reads or expression.
   They are now `assign` blocks. verilog-axi uses this form for every registered ready, and
   wb_dma has five (`wb_dma_top.v:339`, `wb_dma_de.v:245-248`), so its golden block count
   moves from 2367 to 2372.
3. **Sync reset position.** A reset-named `if (rst)` is recognised as the first statement of
   the clocked block's list, with the datapath after it and not reset, or as the last
   statement with no else.
4. **Two-process (`_next`) style.**
   - `Block.next_guards`: a register's guards composed through the comb block that computes
     its `_next`, with the hold (`x_next = x_reg`) removed.
   - `Block.exprs`: 1-bit comb values evaluated in statement order (`store_*` strobes).
   - `Block.loads` plus `Design.wire_exprs`: two registers loaded every cycle from the same
     `_next` are related, e.g. `ready_reg <= !valid_next` and `valid_reg <= valid_next` give
     `ready_reg == !valid_reg`. The half-rate "simple buffer" needs this to show its hold.
5. **Stage search.**
   - Registered ready must belong to this channel.
   - A half-rate buffer's data register may load only when empty.
   - The skid register and `d_in` are chosen from per-register data reads.
   - `skid_buffer` keeps generate-scope names (`genblk2.temp_*`).
6. **Per-register reads (`own_view`, `Block.sig_reads`).** Block-level reads made every
   register of a big FSM comb block "read" every input. Once the composed guards made
   two-process FSM registers look held, the RAM interfaces produced 20 false skid buffers.
   The stage search now follows each signal's own assignments and conditions.
7. **Roles that contradict names.** A 1-bit payload register loaded on the input handshake
   (`arlock` with `arvalid` as the "ready") passes every structural check. A stage is dropped
   when a `*valid` port plays the ready or a `*ready` port the valid. The fixture
   `tp_payload_bit` reproduces the false match with this rule off.

**Scoped on purpose: composed guards are used only by the handshake detectors.** With them in
`Block.guards` for every pattern, wb_dma moved:
- `shared_state` fired on the engine FSM `u2.state`, because its transitions are "commanded"
  by `u0` and `u1`;
- `held_read` counted FSM states (`u2.state`, the `ch_arb` states) as held source registers;
- the arbiter dropped from #9 to #11, failing acceptance.

The cause is an existing inconsistency, not the composition. A one-process FSM
(`case (state) ... state <= S1`) already looks like that to `held_read` and `shared_state`,
while a two-process one (`state <= next_state`) looked written on every cycle. Whether those
patterns should exclude FSM state, or see both styles the same way, is a ranking decision
against the wb_dma ground truth. It is left as follow-up 4.

## Protocol kits

A protocol kit is a declarative description of one interface protocol. It gives the analysis
what it cannot learn structurally, and gives confirm and scaffold contracts they do not have
to ask the designer for.

**What an AXI4 / AXI4-Lite / AXI4-Stream kit contains**

1. **Recognition.** Port-name templates (`<p>_{aw,w,b,ar,r}{valid,ready,addr,len,...}`,
   `<p>_t{valid,ready,data,keep,last,...}`), the role (manager/subordinate) from port
   directions, and widths from parameters. A partial match is reported, not guessed.
2. **Channels.** Each recognized bus is split into its channels: 5 for AXI, 1 for
   AXI-Stream. Each is a valid/ready boundary with a known payload struct, even at the top of a
   flat module. A label of `latency_insensitive` comes from the spec, not from a trace or an
   interview.
3. **Facts with SVA, pre-confirmed by the spec.** Payload stable while `valid && !ready`;
   `valid` stays asserted until the handshake; `valid` does not wait for `ready`; no X on
   `valid` out of reset. These go into the contract with `by: protocol:axi4`, so `rtl-confirm`
   skips them, and the SVA can run in simulation or formal against the reference RTL.
4. **Cross-channel rules.** Relationships no structural pattern can see:
   - W may lead AW, and B follows both AW and the last W beat;
   - R follows AR, and same-ID responses keep their order;
   - read and write are independent;
   - bursts must not cross a 4 KB boundary, with INCR up to 256 beats.

   These give the scaffold its proc and channel topology (AW/W/B as three channels, not a
   bus). They also bound the legal rewrites: adding depth is fine, but reordering across IDs
   is not unless the kit says the ID width allows it.
5. **Known shapes and corrections.**
   - Protocol ports are never `pin_interface`, and a stream payload is one FIFO entry, not
     six FIFOs.
   - Recognizers for the protocol's usual internals: a burst splitter / address generator
     (the "recurrences" in `axi_dma_rd`/`_wr`) and a register slice.
6. **Typed channels for scaffold.** The channel types (`AxiAw`, `AxiW`, ..., `AxisBeat`) that
   confirmed boundaries become, with adapters to the pin-level ports for the filelist swap.

**What this would have changed here**

| Finding today | With an AXI kit |
|---|---|
| `pin_interface` poor fit on every AXI master | 5 channels per bus, labeled `latency_insensitive` by spec |
| `axi_dma`: 4 opaque boundaries | 11 typed channels on the ports, facts and SVA pre-filled |
| `axi_cdma`: 0 boundaries | its port channels, even though the module is flat |
| FIFO matched as 6 fields | 1 FIFO of an AXI-Stream beat |
| 82 recurrences tie for #1 | the burst splitter as one shape; FIFO read ports compete on timing |
| `axil_cdc` ruled out | a CDC'd AXI-Lite channel (latency-insensitive) |

**Kits as built.** The fw-verilog-axi packet built these kits: a generic valid/ready kit
(`rv`) and AXI4, AXI4-Lite and AXI4-Stream kits generated by fw-proto-axi from its annotated
cores, shipped in `analysis/src/fw/hdl/analysis/kits/`. [docs/kit-results.md](../kit-results.md)
is the table above, measured: `pin_interface` 52 → 0, `axi_dma` 4 → 15 boundaries, `axi_cdma`
0 → 7, `axi_dma` FIFOs 9 → 2, slice stages one per channel, and `axil_cdc` as 2 `cdc_channel`
matches. The 82-way recurrence tie is unchanged (follow-ups 1 and 2 below). The same page
lists what simulating and proving the kit checkers against the reference RTL found.

The kit fixes the port side. Items 1 and 2 under "What we learned" (idioms, now fixed; block-granular
recurrence) are tool fixes it does not replace.

**Where kits live.** Per AGENTS.md, a protocol is a Zuspec-level description: an interface,
channels with payload types, and constraints/assertions. It is not fw-hdl or analysis code.
The analysis tool reads the kit, through a thin loader for recognition and facts, and the
scaffold emits the kit's channel types. The same kit should serve DV (`fw-hdl-dv` checkers
and BFMs from the same rules), which is a reason to build it once in Zuspec. Wishbone is the
natural second kit, since wb_dma and wb_conmax are already in the suite:
- classic Wishbone stays `pin_interface`;
- B4 pipelined Wishbone (`stall`) is a channel;
- in wb_conmax, the kit would stop counting the 128 `cross_boundary_waste` false positives.

**A cheap first step.** A generic "valid/ready" kit with name templates only, no
cross-channel rules. It would fix the port misclassification, the bundling and the per-field
FIFOs on any ready/valid design. AXI then adds channel grouping, ordering and burst rules on
top.

## Follow-ups

Done in the second pass: the crash, and the reset-last and `_next` idioms for
`handshake_register` and `skid_buffer` (see [Fixes made](#fixes-made-second-pass)). Open, in
fw-hdl-analysis:

1. Make `recurrence` register-granular: credit an op only when it is in the register's own
   next-state cone (finding 2). `Block.sig_reads` and `own_view` are the per-signal reads to
   build on. It also catches the new 1-bit "recurrences" on `s_*ready_reg` in the slices
   (`ready_reg <- !valid_next <- ready_reg`), which the now-visible net initializers expose.
2. Attribute timing paths to the match whose signals lie on the path, not to every match in
   the instance (82-way tie in `axi_dma`).
3. Match `status_fifo` (array plus pointers in `_next` style) as `fifo`, and group parallel
   per-field arrays that share pointers into one FIFO. The same per-field split applies to
   stages: one AXI AW slice is 9 `handshake_register` matches, one per payload port.
4. Decide how `held_read` and `shared_state` treat FSM state. Today a one-process FSM looks
   held and commanded, while a two-process one looks written on every cycle. Using
   `Block.hold_guards()` there makes the two styles consistent, but it moves wb_dma (see the
   scoping note above), so it needs a decision against the ground truth. **Deferred
   (owner, 2026-12-08):** decide after analyzing more IPs; until then composed guards stay
   scoped to the handshake detectors. The evidence accumulates in the analysis dataset: the
   `composed-guards` model variant, recorded for every IP, and the "Variants against
   baseline" section of `analysis/dataset/summary.md`. So far it moves only wb_dma's top 10,
   where two tp leave (the arbiter, ch_sel's wide mux).
5. Black-box or stub yosys-slang elaboration failures (initial-block parameter checks in
   `axi_crossbar_addr`, `axi_adapter`), so the crossbars get timing reports.

Moving to fw-verilog-axi: protocol kits, and further analysis of the AXI designs.

## Handoff to fw-verilog-axi

The packet is `/packets/featherweight-ip/fw-verilog-axi`. What it starts from:

- **Source:** verilog-axi at commit `516bd5d`. Pin it in that packet's `ivpm.yaml`, as
  wb_conmax is pinned here.
- **Tool:** fw-hdl-analysis from this packet, including the fixes above. The tops that survey
  cleanly, and what each shows, are in the results tables.
- **Timing:** `analysis/flows/verilog_axi/ref_reports.sh <top> <outdir>` with
  `AXI_RTL=<verilog-axi>/rtl` (yosys + OpenSTA, sky130hd tt, unbuffered). Only `axi_dma` has
  been run: WNS −37.6 ns at 10 ns, with all worst paths starting at FIFO read pointers.
- **Kit work:** the [Protocol kits](#protocol-kits) section is the starting outline. Begin
  with a generic valid/ready kit, then AXI4/AXI4-Lite/AXI4-Stream. The slices are the best
  first check that a kit is right:
  - `axi_register` and `axil_register` now give exactly the per-channel stages a kit should
    name;
  - `axi_dma`'s 11 port channels and 4 opaque boundaries are the gap a kit should close.
- **Dataset:** verilog-axi is in fw-hdl's analysis dataset
  (`analysis/dataset/ips/verilog-axi/`: 15 tops, both variants, seed triage). Record new tops
  and verdicts there (`dataset run --src <checkout>`, `triage.yaml`), so the cross-IP
  summary stays in one place.
- **Open questions for the kit:**
  - whether payload grouping (one stage or FIFO per channel, not per field) belongs in the
    kit or in the tool's folding;
  - how a kit's spec facts are recorded in contracts (`by: protocol:axi4`).
