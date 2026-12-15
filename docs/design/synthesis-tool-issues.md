# Yosys / ABC / ORFS: issues seen, and what to do about them

Status: catalog as of 2026-12-15 (phases 0, 1, 1b and the 2.0 gate of the
implementation-option exploration). Each entry cites where it was found.

## Summary

We have hit eight distinct problems. Grouped by **where the fault sits**:

| Where | Count | Can we fix it without C++? |
|---|---|---|
| ORFS flow scripts (configuration around yosys/ABC) | 3 | yes: script and config changes |
| A yosys pass doing something we don't want | 2 | partly; one needs a pass change |
| ABC's own behaviour (mapping noise, retiming) | 2 | no; we can only measure it and design around it |
| Not yet explained | 5 | unknown |

Most of what has hurt so far is **the flow around the tools**, not the
tools. Writing yosys plug-ins would fix one or two items. It would not fix
the expensive ones. See "Should we write yosys plug-ins?" at the end.

## The catalog

### A. Flow-script problems (ORFS around yosys/ABC)

**A1. The clock period never reached ABC.** *Fixed, rerun in progress.*
`abc -script abc_speed.script -D <P>`: yosys substitutes `{D}` only in its
built-in scripts. The ORFS script had no `{D}`, so `&nf`, `upsize` and
`dnsize` ran with no delay target. Every run was sized for best delay.
Upstream ORFS has the same bug.
Impact: the phase-1b finding "area is period-free" was partly this artifact.
Absolute areas were off by 0.3-7 %, and the offset differed between configs.
Source: `explore/results/phase2.md` §2.0. Fix: liborfs `gpform-explore`
(uncommitted). **This should go upstream to ORFS.**

**A2. `extract_fa` erases hand-written adder architecture.**
At 16 bits, ripple, Sklansky and Brent-Kung RTL give byte-identical netlists
(16 `fa_1` cells). ORFS runs a generic ABC pass that re-derives the sum
function. `extract_fa` (enabled whenever `ADDER_MAP_FILE` is set) then finds
a full-adder chain and maps it to the library FA cell. The architecture
option does not exist under this flow. 32/64 bit escape this, for reasons
not yet checked.
Source: `explore/results/phase1.md` (addN oddities, step 22).
Lever: unset `ADDER_MAP_FILE`, or keep a hierarchy boundary around
generated arithmetic.

**A3. F2 area offset on pass-through designs.** axireg's wire-only config
reports ~1400 um2 at F2 and 0 at F3 on sky130. The guess is port-to-port
buffers that yosys/ORFS insert and floorplanning removes. It does not change
rankings, but absolute F2 area on I/O-heavy blocks is wrong by ~3x.
Source: `explore/results/phase1.md` (axireg). Unchecked.

### B. Yosys pass behaviour

**B1. Full-adder pin assignment follows signal names.** When `extract_fa`
maps a carry chain, it chooses which net goes to `CIN` and which to `A`
by signal order, and signal order follows the names. Renaming signals alone
moved the F2 min period of a 32-bit ripple adder by **18 %** (380 vs
453 ps/stage x 31 stages). The effect is a few discrete levels, in both
PDKs, and carries through to F3 (rho 0.93), so placement repair does not
undo it.
Source: `explore/results/phase0.md` §0.6a/§0.6c1.
This is the clearest case of **a pass making a timing decision with no
timing information**. No script knob controls it.

**B2. Yosys/ABC restructure operators, so per-operator models don't
transfer.** gcd's `sub16` becomes a select, and the CRC XOR network is
rebuilt. An isolated-operator delay table can't see either. Neither of our
delay models gets closer than ~30 % on absolute period.
Source: `explore/results/phase0.md` §0.7.
This is mostly correct optimisation, not a bug. It limits how far we can
trust analytic estimates over measured ones.

### C. ABC's inherent behaviour

**C1. Mapping noise as large as a design option.** Near-identical netlists
move the whole-design period by ~0.5-1 ns (fw-verilog-axi, axi_dma). Noise
bands measured in phase 0 are up to ~17 % on carry-chain designs and ~7 %
period / 10 % area on gcd (asap7). The literature agrees: a 1 ps constraint
change caused 16.4 % area variation (Jeong & Kahng), and ABC script order
gave 40 % delay / 90 % area spread on AES (FlowTune).
Source: `exploration.md` §"Problem"; `explore/results/phase0.md` §0.6.
Consequence: one run cannot rank two options. We need k >= 3-5 replicates,
and a noise band per design.

**C2. Retiming is erratic.** -14 % to +23 % "with no pattern" in the legacy
li-lowering results. The process-synthesis plan still relies on ABC
retiming to balance inserted stages (D0: 113 -> 47/37 levels with K = 1/2),
and that use has not been equivalence-checked.
Source: `exploration.md` problem table; `docs/design/process-synthesis.md`
D0, Q12.

### D. Not yet explained

| # | Observation | Source | Guess |
|---|---|---|---|
| D1 | ks64 is faster than ks32 on both nodes (sky130 4524 vs 5405 ps) | phase1.md addN | a different ABC mapping or buffering at 32 bit |
| D2 | Why 32/64-bit adders escape FA extraction (A2) | phase1.md | ABC doesn't collapse the wider function to a recognisable chain |
| D3 | skid32 sky130 F2 > F3; gcd asap7 F3 < F2 | phase0.md verdict | placement-time repair |
| D4 | skid32 asap7 F3 slack is not monotone in period (does not close below ~6 %) | phase0.md §0.6 | repair |
| D5 | Does our liberty setup ever hand ABC unit delays? (the Basilisk failure mode) | exploration.md refs | not checked; worth one grep of the logs |

## Pattern

Three things recur:

1. **Our structure gets erased.** We generate a specific architecture
   (prefix adder, Wallace tree, pipeline cut), and a flattening generic ABC
   pass re-derives the function and maps it its own way (A2, B2). The only
   ways to keep our structure are hierarchy and attributes. We don't use
   either systematically today.
2. **Decisions get made without timing.** A1 (no `-D`) and B1 (pin choice by
   name) are both places where the flow made a timing-relevant choice with
   no timing information. Both were found by accident.
3. **Noise.** This is inherent. We can measure it and replicate, but we
   can't remove it.

We found these by accident: A1 only showed up because a result looked too
clean. That is the bigger risk.

## Should we write yosys plug-ins?

**Short answer: only narrowly, and not first.** A plug-in (a C++ pass
loaded with `yosys -m`) fits exactly one class of problem: a pass that makes
a bad decision and has no knob for it. Of the items above, only B1 fits that
cleanly. A2 might. A1 and A3 are flow configuration. C1 and C2 are ABC
internals, where a yosys plug-in has no reach. Rewriting ABC mapping or
sizing in a plug-in would be writing our own synthesis engine under another
name.

Recommended order:

1. **Fix the flow, and test that it stays fixed.** Upstream the `{D}` fix
   (A1). Make `ADDER_MAP_FILE` / `extract_fa` a per-run option (A2). Add a
   small **flow sanity suite**, the cheapest high-value item. It would check:
   - the netlist changes when the period changes;
   - ripple and KS at 16 bit give different netlists;
   - renaming signals keeps period within the band;
   - the ABC log shows a delay target and non-unit delays (D5).

   Each check is one tiny design plus one assertion. It runs whenever
   liborfs or yosys changes version.
2. **Carry intent through attributes and hierarchy, generated from Zuspec.**
   When the generator picks an architecture, it should mark the block
   (`keep_hierarchy`, or an ABC box boundary) so the flow can't flatten it
   away. The choice belongs in Zuspec IR, and the lowering emits the
   attributes. This is engine-neutral: commercial tools honour the same
   hierarchy, and it keeps fw-hdl out of yosys-specific code.
3. **Narrow plug-ins where step 1 has no knob.** Candidates:
   - a timing-aware FA pin assignment (B1). It is small and well-scoped.
     Better still as a patch to `extract_fa` upstream than as our plug-in.
   - an introspection pass that reports the critical path in terms of our
     source structure, using `src` attributes. This doesn't improve QoR,
     but it would have explained A2, B1 and D1 in minutes instead of a step
     each. Arguably it is the most useful plug-in we could write.
4. **Not recommended:** our own mapper or sizer, or plug-ins that try to beat
   ABC at mapping. Noise (C1) would hide any gain smaller than ~5-15 %, and
   we would own a synthesis engine.

One caveat on maintenance: yosys plug-ins build against yosys's internal C++
API, which is not stable. Each one has to be rebuilt and possibly ported on
every yosys bump. That is another reason to prefer upstream patches and
attributes.

## Approach if open-flow QoR is a goal

Decided 2026-12-15: open-flow QoR is a goal in itself, not only a proxy for
commercial tools.

That changes our relationship to the flow. We stop treating it as a fixed
instrument to measure through. It becomes part of what we ship, and we own
its results. We still don't write a synthesis engine. Our advantage is that
**we know the design's intent before the RTL exists, and yosys/ABC don't**.
The approach puts effort where that advantage is largest.

### 0. Define "good" and measure the gap first

The reference suite and the results-exchange format for the commercial tool
are specified in `docs/design/reference-suite.md`.

"Better QoR" needs a reference, and we have none today. Phases 0-2 only
compare our options with each other. Before investing:

- **Reference numbers.** Use one or more of: a commercial tool on the same
  RTL (if we have access), published best-known results (EPFL combinational
  benchmarks for ABC, and ORFS's own published design metrics), and
  hand-structured versions of our blocks.
- **Split the gap by stage.** Synthesis (F2) vs placement and repair (F3/F4).
  Phase 0 shows that placement repair moves period by several percent. If
  most of the gap is post-synthesis, synthesis plug-ins are the wrong
  investment.
- **Split the synthesis gap by kind.** Some of the gap is *structure*: the
  wrong adder or multiplier architecture, no carry-save across operators,
  pipeline cuts in the wrong place. Some is *mapping*: ABC's choice of cells
  for a given structure. My expectation, to be confirmed by this
  measurement, is that structure dominates. The open flow's biggest gap to
  commercial tools is datapath synthesis. Commercial tools choose arithmetic
  architecture by timing. Yosys has `alumacc`, `maccmap` and `booth`, but no
  timing-driven architecture choice.

### 1. Flow hygiene, owned

Do everything in "Recommended order" step 1 above. On top of that, pin
yosys, ABC, OpenROAD and liborfs versions per release. Then run the sanity
suite, plus a **QoR regression set** with reference numbers, on every bump.
liborfs is already a fork. Treat it as ours, and upstream from it.

### 2. Datapath and architecture decisions in Zuspec (main investment)

This is where our position is strongest, and it is not a synthesis engine.
It is the layer above one:

- Choose the arithmetic architecture (prefix-adder family, multiplier
  encoding and tree, carry-save merging of adder chains) by the timing
  target, using the characterization from phases 1b/2. This is what
  DesignWare and DC's datapath flow do, and what yosys lacks.
- Choose pipeline cuts and retiming at the IR level (process-synthesis D0).
  ABC's retiming is erratic (C2), so balance stages ourselves where we can.
- Emit each chosen structure so the flow cannot erase it (A2): hierarchy
  boundaries or keep attributes, decided in Zuspec and emitted by lowering.

All of this is Zuspec-IR work, so it is engine-neutral. It helps commercial
flows too.

### 3. Turn noise into gain: search the flow knobs

C1 and B1 mean that one input can give results 5-18 % apart. If QoR is the
goal, that spread is free quality. Run k variants and keep the best, which
is what FlowTune does with ABC scripts. The explorer already does
replicated evaluation. Add flow knobs as search dimensions, per block:
ABC script choice, signal-order or seed perturbation, and `extract_fa` on
or off. The cost is tool time, not engineering.

### 4. Fix blind passes upstream; plug-ins only as staging

Where a pass makes a timing-relevant decision without timing information
(B1, and whatever the regression set turns up), fix the pass. Ship the
fix as a plug-in only while the upstream patch is pending, and expect to
rebuild it on every yosys bump.

One plug-in with longer-term value is the critical-path introspection pass
described above.

A later option is a yosys engine adapter that hands yosys RTLIL directly,
with explicit `$fa`/`$lcu`/`$macc` cells and attributes, instead of
Verilog. It would be one adapter among peers, like the XLS one. Consider it
only if step 2's hierarchy and attributes prove too weak to keep structure
through the flow.

### 5. Not now: our own mapper or sizer

Revisit only if step 0 shows that a large share of the gap is ABC mapping
on structures we have already got right. Even then, the first move is
contributing to ABC, not replacing it.

### First concrete steps

1. Pick the reference set and source (needs your input: is a commercial
   tool available to us for reference runs?).
2. Measure the F2 vs F3 vs reference gap on addN, mulN, crcN and one
   control-heavy block (axififo).
3. Add the sanity suite and the flow-knob dimensions to the explorer.
   These are cheap and independent of 1-2.

## Open questions

- Should the A1 fix go upstream to ORFS now, or after the phase-2 rerun
  confirms it?
- Is a commercial tool available for reference runs (step 0)?
