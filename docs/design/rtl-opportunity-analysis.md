# RTL opportunity analysis: finding where the fw-hdl style pays

Status: design, 2026-12-07. Proposed as a separate packet that uses this one (wb_dma) as its
first test case. IP-independent. Companion to `intent-capture.md` and
`certified-lowering.md` (both in `/packets/featherweight-ip/fw-wb-dma-s5/docs/design-style/`), which cover what fw-hdl source states and how
lowering preserves it. This note covers the other direction: reading a team's existing RTL and
synthesis reports to find where the latency-insensitive "procs connected by channels" style would
help, and feeding confirmed facts back into the migration.

This document is written so that an agent starting from zero can pick it up. Section 9 lists the
interfaces that must be agreed with the lowering work before the two efforts split.

## 1. Context: the adoption model this serves

The first deployment of fw-hdl is incremental. A team keeps its design, build scripts, DV
environment and flow. They re-author one module hierarchy or two in fw-hdl, where closing timing
or hitting a PPA point is hard. Everything else passes through as-is.

Mechanics of that model, which this tool must fit:

- **Modules stay modules.** A re-authored fw-hdl module keeps the original module name and port
  list. Nothing above it in the hierarchy changes.
- **Annotation on the module.** A SystemVerilog attribute on the module declaration (not a
  comment pragma) marks it. Fields: source reference (fw-hdl path plus symbol), shape selection by
  name (values live in the shape table, never in SV), contract reference, role, optional region
  tag. Roles: `reference` (hand RTL awaiting replacement; it is the equivalence reference),
  `lowered` (generated; regenerated, never edited), `candidate` (designer wants this looked at;
  the analysis tool's entry point).
- **Lowered files carry provenance.** Header with source hash, shape name, tool version, so stale
  output is detectable and unchanged modules are skipped.
- **Output is a new filelist plus re-authored files.** Pure substitution: the annotated module's
  path is replaced by the generated file; every other entry is byte-identical with order, include
  dirs and defines preserved. One output directory per shape, so a PPA sweep is several filelists
  pointing at sibling directories.
- **Boundary assertions ride along** under an `ifdef` or in a bind file appended to the sim
  filelist only. Synthesis never sees them.
- **Port check first.** Before generating, confirm the annotated module's ports match the fw-hdl
  source.

The deliverable to a team is therefore "a tool that takes a filelist and gives back a filelist".
The analysis tool described here adds report entries and candidate annotations to that same
output. It must not change the filelist contract.

## 2. What the tool is, in one paragraph

A deterministic analysis that reads SystemVerilog RTL and the design's own synthesis and
simulation artifacts, matches structural patterns on an elaborated design model, attributes
synthesis hot spots to those structures, ranks a short list of migration opportunities, labels
every candidate latency-insensitive boundary with its evidence level, and emits a machine-readable
report plus a human report. It never guesses silently. An agent skill layer on top interprets the
report, interviews the designer about boundaries, records confirmations as contract facts and
assertions, scaffolds fw-hdl skeletons, and drives the equivalence loop.

The hard line between the two layers is the design's credibility guarantee: the tool produces
evidence, the agent asks and acts.

## 3. Front end: slang

slang is the front end, because the tool must eventually understand full SystemVerilog and Yosys
is deficient there. Use pyslang from Python.

What slang gives: a fully elaborated AST with resolved parameters, types, hierarchy and
connectivity. What it does not give: a netlist. The pattern library needs a layer between the
two, called the **design model** here:

- Per module instance: ports with direction and width, parameters, clock and reset identification.
- Per always block: which signals it registers (register inference), which it drives
  combinationally, and the read set of each.
- Combinational cones at signal granularity (not bit granularity, initially) with depth
  estimates.
- Handshake dependency edges: for each valid/ready-shaped pair, whether ready depends
  combinationally on valid (and vice versa) and whether data is held under ready low.
- Memories and register arrays: write ports, read ports, which always blocks and which modules
  touch them.
- Black boxes: opaque cells with port directions, plus any timing the vendor supplies (liberty or
  report). Encrypted IP is treated exactly like a chip pin boundary: the limit of knowledge.

Building this model from the slang AST is the first milestone and the largest piece of front-end
work. Keep it small by matching at always-block and port level first; bit-level cones come later.

**Decision: the design model is not Zuspec IR.** It must represent things fw-hdl does not express
(arbitrary always blocks, black boxes, latency-sensitive pin protocols), and forcing it into
Zuspec IR early would distort the IR. Strong-form lifting into Zuspec IR is a later translator from
the design model. Per the architecture rule, nothing here emits XLS IR or DSLX.

## 4. Structural pattern library

Matched on the design model, not on names. Names are a secondary hint for ranking only.

Positive patterns (where the style pays):

| Pattern | What it is | Why it matters |
|---|---|---|
| Decoupling structures | FIFOs, skid buffers, valid-only pipelines, credit counters, handshake registers | Channel candidates; show where latency tolerance already exists |
| Recurrences | Accumulators, CRC and GF feedback, counters feeding wide compares, state updated through deep logic from its own previous value | Fmax limiters pipelining cannot fix; restructuring knobs pay |
| Replicated logic | Same cone instantiated N times, unrolled loops | Lane and II candidates |
| Shared state | Memories or arrays written from more than one always block or module | Needs a single owning proc; where banking and port-count knobs live |
| Arbitration and muxing | Round robin, priority, wide muxes fed by handshakes | Proc with a shape choice between serialization and lanes |
| Width conversion and realignment | Barrel shifters, byte-enable logic, pack and unpack | Width folding candidates |
| Cross-boundary waste | Back-to-back registers either side of a hierarchy boundary, two handshake stages where one would do, FIFO feeding FIFO | The category designers overlook most; each side was written looking at one module |

Negative patterns (where the boundary must not move):

| Pattern | What it is |
|---|---|
| Fixed-delay chains | Register chains with no valid; consumer samples N cycles after request |
| Cycle-counted protocols | Counters gating consumers; cycle-exact pin interfaces |
| Multi-writer state | Shared state with no single owner and no handshake |

Negative findings are as valuable as positive ones: they become latency-sensitivity markers the
tool remembers and the migration respects.

Poor-fit regions to classify and set aside: MMIO register blocks, small glue, cycle-exact pin
interfaces, large shared mutable state without an owner.

## 5. Latency-insensitive boundary labels

Every candidate boundary carries exactly one label. The tool never promotes a label on its own.

| Label | Evidence |
|---|---|
| `proven` | Formal check, or an fw-hdl module already on one side with a declared contract |
| `observed` | Traces show producer holding valid and data under ready low, and consumer tolerating gaps, over enough cycles to matter |
| `handshake-shaped` | valid/ready wiring is structurally right; nothing else known |
| `unknown` | Everything else, including any boundary crossing a black box |

Promotion happens only through the confirmation skill (section 7). A designer's yes becomes an
assertion in emitted output and a fact in the contract. A no becomes a negative marker.

## 6. Coupling with synthesis and simulation reports

Report data is the **primary ranking signal**, not an overlay. Structural analysis says where the
design could change; reports say where it needs to. The intersection is the finding, and it is
the filter against false positives: a textbook recurrence with plenty of slack is not an
opportunity.

What to extract, normalized to one **path record** and one **hierarchy record** so everything
downstream is tool-agnostic:

- Timing paths: startpoint, endpoint, slack, logic depth, cell list. The worst hundred are enough.
  Map each path to the hierarchy and to the matched structure it passes through.
- Area by hierarchy, split into logic, flops, memory.
- Power by hierarchy when available, especially switching power on wide buses that never idle.
- Fanout and congestion from place and route, since a path failing on wire wants a floorplan or
  replication knob, not pipelining.
- Provenance: corner, library, constraints, tool version.

Parsers, in order: Yosys and OpenSTA (the open flow used in this packet), then DC, Genus and
Vivado as teams need them.

Simulation traces (optional): activity, stall frequency, FIFO occupancy, idle cycles. These feed
the `observed` label and the buffering findings.

Findings the coupling produces that neither side can alone:

- Recurrence on a critical path: the big win; name the restructuring options directly.
- Critical path crossing a `handshake-shaped` boundary: a stage at a channel is the cheapest fix,
  and the interview earns the right to add it.
- Critical path through glue (arbiter, width converter): the glue is the problem; a shaped proc
  replaces it.
- Slack histogram per candidate: one bad path wants a targeted fix; everything tight wants lower
  II or lanes. This decides which knob to open first.
- Area in buffering: FIFO depth that never fills in traces, in a module that dominates area.
- Wasted margin: large positive slack in a deeply pipelined block means over-pipelining. Designers
  rarely remove stages; this is a real blind spot.

Caution: reports describe the circuit the synthesis tool built, not the one the designer wrote.
Retiming, register duplication and constant propagation move things across matched structures.
Keep path-to-structure attribution tolerant, and record every path that could not be attributed.
Unattributed hot paths are themselves a finding worth showing.

Ranking: fit (section 4 criteria) times payoff (report-derived) times evidence quality (section 5
label, report provenance). Emit a short list. Ten justified findings beat a hundred.

## 7. Agent skills

Skills consume the machine-readable report. They ask; the tool never does.

| Skill | Does |
|---|---|
| `survey` | Run the tool, summarize top findings against fit criteria, point at the report evidence |
| `confirm` | Boundary interview, one boundary at a time: here is what I see, here is why I think it is tolerant, do you confirm. Writes the answer to the contract and emits the assertion |
| `scaffold` | Emit an fw-hdl skeleton: procs at decoupling points, channels at FIFOs, existing logic wrapped in the bodies. The replaced module becomes the equivalence reference. Adds the `candidate` or `reference` annotation |
| `migrate` | Fill in bodies, run the reference-equivalence loop, land the first shape |
| `sweep` | Populate the shape table and compare PPA points using the normalized report records |

Pattern learning (team idioms for house-style emission, recurring block structures) is collected
by running `survey` across designs. It is a later consumer of the corpus, not a first milestone.

## 8. Relationship to the lowering work

The two efforts run in parallel. They share interfaces, not code.

- Opposite directions: lowering goes fw-hdl Python, Zuspec IR, RTL. Analysis goes RTL, design
  model, report.
- Different inputs: lowering needs fw-hdl source and the shape table. Analysis needs the team's
  SystemVerilog, filelist and reports. Both read the wb_dma reference RTL; neither writes it.
- Different dependencies: analysis brings pyslang and report parsers. Lowering needs neither.

## 9. Interfaces to pin before splitting

These four must be agreed and written down (small schemas, in this repo) before the analysis
packet starts.

1. **Module annotation.** Attribute name, fields (source ref, shape name, contract ref, role,
   region), role values. Analysis emits `candidate`; lowering reads `reference` and `lowered`.
2. **Contract format.** Analysis writes confirmed boundary facts and negative markers. Lowering
   turns facts into assertions.
3. **Filelist rewrite.** One tool owns substitution. Analysis adds report-only entries, lowering
   adds replacement entries. The contract (pure substitution, byte-identical pass-through, one
   directory per shape) does not change.
4. **Report record schema.** Normalized path and hierarchy records. Analysis is the first consumer;
   the shape-table PPA columns in this packet should use the same records so sky130 and a team's
   DC results compare directly.

## 10. Acceptance test: wb_dma in this packet

The analysis packet reads the wb_dma reference RTL (`tests/ref/`), the sky130 reports produced by
this packet's PPA flow, and the reference bench traces. It passes when:

- It ranks the held crossing and the blocks already migrated to fw-hdl near the top.
- It classifies the MMIO register block as poor fit.
- Every boundary it labels `observed` or `handshake-shaped` is one the fw-hdl design treated as a
  channel, and every negative marker is one the design kept cycle-exact.
- Hand RTL decisions (stage count, FIFO depth, arbitration) appear as shape-table priors that
  agree with the values the fw-hdl design settled on.
- Anything it ranks that was not expected is triaged as either a false positive (fix the pattern)
  or an overlooked opportunity (record it). Both outcomes are useful.

Then run it on a block nobody here wrote. Team idioms hide false positives in a design you know.

## 11. Milestones

1. Design model from pyslang: hierarchy, ports, register inference, always-block read/write sets,
   handshake edges, memories, black boxes. Unit tests on small SV fixtures.
2. Report parsers for Yosys and OpenSTA into the normalized records. Attribution of paths to
   hierarchy and to always blocks.
3. Pattern library, always-block and port level. Positive and negative patterns from section 4.
4. Ranking and the two report outputs (machine-readable, human).
5. `survey` and `confirm` skills; contract and annotation writing per section 9.
6. Acceptance test on wb_dma (section 10).
7. `scaffold` skill. Strong-form lifting and pattern learning are out of scope for the first
   packet.

## 12. Open questions

- Attribute name and namespace for the module annotation; whether a side file is also allowed
  for teams whose lint forbids unknown attributes.
- How much of the `observed` label can be earned from existing DV traces versus requiring an
  instrumented run.
- Where the contract lives: next to the fw-hdl source, next to the SV module, or both with a
  consistency check.
- Bit-level cone analysis: needed for recurrence depth estimates, or does always-block level plus
  report timing suffice.
