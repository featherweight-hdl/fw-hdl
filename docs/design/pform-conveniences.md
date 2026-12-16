# P-form conveniences: simulation constructs worth carrying into P-form

Status: proposal, 2026-12-16. Related: [gpform-frontend-scoping.md](gpform-frontend-scoping.md),
[estimation-and-refinement.md](estimation-and-refinement.md).

## 1. Premise and admission rule

P-form is simulation-legal SystemVerilog. It lowers to synthesizable G-form by a trivial, deterministic
transformation. It is optional and exists for convenience and productivity. This note asks which other
"simulation" constructs P-form should accept to make designs easier to capture.

A construct is admitted only if all of these hold:

1. **Its lowering is deterministic and needs no search.** It is local, or at most one global pass over the
   hierarchy. Anything that needs a choice (encodings, memory organisation, register placement, folding) belongs
   to the explorer, not to lowering.
2. **G-form behaves cycle-for-cycle like the P-form simulation.** Checking P-form simulation against G-form must be
   a structural or equivalence-checking question, not new verification work.
3. **Lowered output is readable and stable.** Adding a convenience late should change the generated RTL in small,
   predictable ways (named bundles, not anonymous wires).
4. **It is implemented as a Zuspec IR pass where possible** (per AGENTS.md: prefer manipulations on Zuspec IR), so
   any front end can use it.

## 2. Candidates

### 2.1 Hierarchical references, lowered to ports

Read a signal anywhere in the hierarchy. Lowering adds ports along the path through the lowest common ancestor
and connects them.

Prior art:
- SpinalHDL `pull()` / `doPull`: builds a path through the hierarchy to read a distant signal, intended "for
  debugging or temporary patches".
- Chisel `BoringUtils.bore` / `tapAndRead`: adds probe ports when the source is in a child module.

Lowering is needed for portability, not optional. Vivado synthesizes hierarchical names (resolved after
elaboration, so they don't show in the elaborated view). Open flows such as Yosys do not.

Rules:
- **Read-only by default.** A hierarchical write creates a second driver. Writes are allowed only at a declared
  `drive`/`force` point.
- **Uniquify modules.** If only some instances of a module are probed, that module is split into variants. This
  is the main real cost.
- **Sealed boundaries.** Hardened blocks and third-party IP get no new ports. A reference across a sealed boundary
  is either rejected or routed through one declared debug bundle per boundary.
- **Deterministic port naming.** One `dbg_`-style bundle per module, so late debug additions show up as small,
  readable diffs.

### 2.2 Debug and verification layers

Assertions, `$display`, covers, scoreboards and probes go inside a layer block. G-form either removes the block or
emits it under `ifdef`/`bind`. A layer can be marked "synthesize for emulation", which keeps its ports.

Prior art: Chisel layers (a Verification layer with Assert/Assume/Cover sublayers; layers can be enabled after
compilation, per the FIRRTL ABI). Chisel probes expose internals "without adding ports to the final hardware".

Together with 2.1, this is what makes late-added debug cheap.

### 2.3 The register model as a typed handle

Any module takes a modport view of the register model and reads `regs.ctrl.enable` directly. Lowering turns each
field actually used into a port, using the same machinery as 2.1.

Prior art: PeakRDL-regblock exposes its whole interface as two structs, `hwif_in` / `hwif_out`, with fields such as
`hwif_out.my_reg[0].my_field.value` and `.next` / `.we`. It recommends naming fields rather than relying on field
order.

Rules:
- **One hardware writer per field**, checked when lowering.
- **Explicit hooks for side effects** (read-to-clear, write pulse, `swmod`): `regs.status.done.set()` rather than
  assigning to the field.

### 2.4 Collect-anywhere items

Declare a perf counter, sticky error flag or trace point deep in the hierarchy. Lowering routes it upward (2.1)
and gives it a register-map entry (2.3).

This is probably the biggest productivity win for late-stage debug and bring-up. It is also hard to do by hand in
plain SV, which helps answer the question of why use P-form at all.

### 2.5 Smaller deterministic sugar

- **Declaration initialisers** (`logic [3:0] cnt = 0;`) become the clock domain's reset value.
- **Unconnected-input defaults:** an unconnected input takes a declared default (like Chisel's `DontCare`, but
  explicit).
- **Bounded queues** (`[$:N]`, constant N) become a FIFO primitive. These are deterministic only when the capacity
  is written down; implementation choices still belong to the explorer.
- **Constant-bound loops, automatic functions and `$clog2`** already lower cleanly.

### 2.6 Width unification (limited)

An address or data width set once and propagated along bindings by simple unification.

Rocket Chip's Diplomacy goes much further: it agrees parameters across the interconnect graph before generating
hardware. Full negotiation like that is out of scope.

### 2.7 Excluded

- Diplomacy-style parameter negotiation.
- Unbounded dynamic types (unbounded queues, associative arrays, classes beyond what fw-hdl already supports).
- Hierarchical writes outside declared drive points.
- Any construct whose lowering needs scheduling or a micro-architecture choice.

## 3. Problems to settle first

1. **Code that simulates but doesn't lower.** Engineers will write SV that simulates fine but can't be lowered. The
   lowerer then effectively defines P-form. A P-form checker must give clear errors and run in the same flow as
   simulation. Otherwise P-form becomes "whatever happened to work."
2. **Probes versus the explorer.** If the explorer retimes or folds a pipeline, a probed signal's cycle meaning
   changes. The options:
   - (a) probes pin the signal as an observation point and constrain retiming;
   - (b) probes are labelled with the stage they observe and follow it through retiming;
   - (c) probes may move and the debug view records where they went.

   Default to (b) and allow (a) per probe. This ties P-form conveniences directly to the exploration work
   ([estimation-and-refinement.md](estimation-and-refinement.md)).
3. **Interface stability.** Routing ports through the hierarchy changes module signatures. That breaks separate
   compilation, existing testbenches and IP-XACT views. Mitigations: deterministic, named debug bundles, and
   sealed boundaries (2.1).
4. **Modports in the output.** Tool support for SV interfaces varies. Yosys docs have swung between "partial" and
   "full" support, and modport expressions and modports inside generate blocks are poorly supported. G-form emits
   flat ports or packed structs, not interfaces, even if P-form uses interfaces heavily.
5. **Equivalence.** Every candidate here only adds or flattens structure. Keep it that way, and reject any proposed
   convenience that needs real scheduling to lower.

## 4. Suggested order

1. Read-only hierarchical references with port routing (2.1), plus debug/verification layers (2.2), as one Zuspec
   IR pass.
2. The register-model handle (2.3), on top of that pass.
3. Collect-anywhere counters and trace points (2.4).
4. Initialisers, input defaults and bounded queues (2.5).
5. Width unification (2.6), later.

## 5. Open questions to check before committing

- How Chisel/CIRCT lowers probes and `tapAndRead` (FIRRTL ABI spec), and whether its port naming and uniquification
  rules fit this note.
- What Vivado and Design Compiler do with upward versus downward hierarchical references (relevant to an optional
  pass-through mode).
- How the register handle relates to the existing fw-hdl register/memory map support and
  [hw-sw-interface.md](hw-sw-interface.md).

## Sources

- SpinalHDL: [Components and hierarchy (`pull()`)](https://spinalhdl.github.io/SpinalDoc-RTD/master/SpinalHDL/Structuring/components_hierarchy.html),
  [`Data.doPull` API](https://www.javadoc.io/static/com.github.spinalhdl/spinalhdl-core_2.12/1.3.3/spinal/core/Data$.html)
- Chisel: [BoringUtils API](https://www.chisel-lang.org/api/latest/chisel3/util/experimental/BoringUtils$.html),
  [Probes](https://chisel-lang.org/docs/explanations/probes), [Layers](https://chisel-lang.org/docs/explanations/layers),
  [CIRCT FIRRTL rationale](https://circt.llvm.org/docs/Dialects/FIRRTL/RationaleFIRRTL)
- [Vivado UG901, Verilog constructs](https://docs.amd.com/r/en-US/ug901-vivado-synthesis/Verilog-Constructs)
- PeakRDL-regblock: [Hardware interface](https://peakrdl-regblock.readthedocs.io/en/latest/hwif.html),
  [FAQ](https://peakrdl-regblock.readthedocs.io/en/stable/faq.html)
- [sv2v](https://www.github.com/zachjs/sv2v);
  [Yosys docs commit on SV interfaces](https://git.libre-chip.org/mirrors/yosys/commit/24b69cabaa836c92e7f0d4c2d5eb6b53cf1f11ac?files=docs);
  [Accellera, "Interfaces Future"](https://www.accellera.org/images/eda/sv-bc/att-10226/Interfaces_Future.pdf)
- [Chipyard TileLink and Diplomacy reference](https://chipyard.readthedocs.io/en/latest/TileLink-Diplomacy-Reference/);
  Cook, Terpstra, Lee, [Diplomatic Design Patterns (CARRV 2017)](https://carrv.github.io/2017/papers/cook-diplomacy-carrv2017.pdf)
