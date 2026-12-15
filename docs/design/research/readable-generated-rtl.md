# Readable generated RTL: what other tools do

Research note, 2026-12-14. Question: lowered RTL tends to be hard to read
(invented and numbered names, flattened structure). What do other
generators do about it, and what methodology does that suggest for fw-hdl's
lowering?

Sections 1–3 report what the sources say. Section 4 is my synthesis into a
candidate methodology; it is a proposal, not something a source states.
Confidence notes are in section 5.

## 1. The main finding

The tools whose output people call readable do not get there with a
clever naming pass at the end. They get there with three decisions made
earlier:

1. **Names are data carried through the IR, with a provenance rule for
   every construct the compiler invents.** No name is created at emit time
   from a counter unless every better source has failed.
2. **The compiler is restrained.** It preserves source structure
   (hierarchy, processes, control flow) and leaves optimization to the
   downstream synthesis tool, or offers a separate build mode for that.
3. **What cannot be made readable is made traceable.** Source locations,
   a machine-readable name map and a stable naming contract cover the
   remainder.

The tools that skip the first two (classic HLS, Spade by its own
statement) end up investing in the third instead: debuggers and
symbol tables that map generated RTL back to source.

## 2. Evidence by tool

### Intel Compiler for SystemC (ICSC, formerly SVC)

The closest analogue to fw-hdl: it lowers cycle-accurate class-based
source, including multi-state clocked threads, to SystemVerilog, and
advertises readability as a headline feature.

- Output "looks like SystemC source": variables keep the same names
  "everywhere it is possible", and the "general structure of
  process/always block control flow is preserved".
- It does minimal optimization (constant propagation, dead code
  elimination) and says the optimizations it does use are "intended to
  generate better looking code". The rest is left to logic synthesis.
- One source process becomes one `always_comb` (a method) or one
  `always_comb` + `always_ff` pair (a clocked thread), tagged with a
  `// file:line:col` comment.
- A thread with several `wait()` calls becomes a `case` on one generated
  `PROC_STATE` variable; the state count equals the `wait()` count.
- Use/def analysis splits thread variables into locals (always assigned
  before use, so they stay block-local variables) and registers (value
  survives a clock cycle). Only the second group becomes state.
- Stated payoff: DRC and CDC findings and violated timing paths in the
  generated Verilog map straight back to source, and ECO fixes "have
  little impact on generated Verilog".

### CIRCT / firtool

The most explicit written policy on the subject.

- Goal: output "as readable and polished as possible", and "lint clean
  by definition". Options exist only to make output "more
  conservative/verbose/boring"; the default is "modern and clean".
- **Names have classes.** A name the user wrote is a contract: named
  wires and nodes must appear as wires. A name starting with `_` is a
  disposable temporary and "may be discarded". Symbols mark what must
  survive untouched.
- **Temporary names have a priority order**: an explicit `sv.namehint`
  on the operation, then a rule that derives the name from the operand
  (a bit extract of `x` becomes `_x_7to0`), then `_T_n` as a last
  resort. Passes copy the hint to replacement operations when they
  rewrite.
- **Inline by default, spill deliberately.** Expressions are inlined
  into their use; a wire is created only for a reason (a hinted term
  over a size limit, a mux nest, a combinational cycle). A cleanup pass
  sinks expressions into the block that uses them and prints `a - 1`
  rather than `a + 255`.
- **Build modes** resolve the conflict between readability and
  optimization: debug keeps every non-underscore name, release may
  delete anything. They rejected a single always-preserve build as too
  slow.
- Old Chisel/SFC counter names (`_T_12`, `_GEN_12`) are dropped and
  renumbered at export, and the docs say such names are "not guaranteed"
  stable. This is the admitted weak spot.
- Mandatory renames became API: the docs note that the old compiler's
  flattening names (`myreg_a`, `myreg_b`) "have become part of the
  documented API". Once people script against generated names, the
  scheme is frozen.
- Every statement can carry a `// file:line:col` comment.

### Chisel

- A compiler plugin captures the left-hand-side name of every
  declaration, because the earlier reflection approach "had unreliable
  behavior".
- **Prefix scopes**: anything created while computing `val x = ...` is
  named under `x_`. Prefixes nest (`add_foo_sum`), so helper-function
  internals are named after the caller's variable, not after the helper.
- Unnamed intermediates in loops, functions and `when` conditions are
  what produce `_T` names. The documented fix is an explicit prefix per
  iteration or clause (`loop_3_`, `clause_1_`).
- For stability across edits: "we recommend wrapping all additional
  logic in a prefix scope" so that added logic does not renumber
  existing names.
- Module names: derive from parameters (`Queue4_UInt8`), not from a
  dedup counter. They warn against `_N` suffixes in such names because
  that is the same syntax the tool uses for duplicates.

### SpinalHDL

- Names and component hierarchy from the source are preserved.
- `Area` gives a named scope inside a module without creating a module:
  `logicA_toggle`.
- **An unnamed signal is named after what it drives**: `_zz_<sink>`.
  The same rule covers expressions the backend splits.
- Conditions are named from their source location:
  `when_<File>_l<line>`.
- Names have strengths (a weak proposal loses to a stronger one).

### Bluespec

- Every generated signal has a role prefix on a user name:
  `CAN_FIRE_<rule>`, `WILL_FIRE_<rule>`, `EN_<method>`, `RDY_<method>`,
  `<method>_<arg>`. The vocabulary is small and fixed, so it can be
  learned once.
- Flags keep things the optimizer would remove (`-keep-fires`,
  `-keep-inlined-boundaries`); the schedule goes to a side report.

### Spade

A deliberate counter-example. Its docs state "the goal of the Verilog
generator is not to generate readable Verilog". Instead it guarantees "a
clear two-way mapping" between source and output names: `x`, then
`x_n1`, `x_n2` in lexical order for shadowed names, and `x_s2` for the
copy of `x` in pipeline stage 2. The suffix encodes a fact (stage
number), which is the acceptable kind of number.

### XLS, Yosys, HDL Coder, HLS tools

- XLS: `--max_inline_depth` and `--separate_lines` control expression
  nesting; source annotation as comment or attribute; a Verilog-to-IR
  line map; a schedule file; and "residual data" fed from the previous
  run "to minimize the differences between generated Verilog from
  different invocations".
- Yosys: `autoname` gives private `$`-names a public name derived from
  what they connect to; `rename -src` derives names from the source
  location attribute.
- HDL Coder: per-line traceability report and comment tags linking HDL
  to model blocks; user descriptions flow into comments.
- Classic HLS: the research literature is about recovering the
  correspondence after the fact (source-level debuggers for
  LegUp/HLS output; hgdb, a symbol table for generator frameworks;
  HGLDD and Tywaves for Chisel). One observation worth keeping:
  registers survive downstream synthesis with their names far more
  often than combinational logic does.

### Software compilers

- TypeScript design goals: "Emit clean, idiomatic, recognizable
  JavaScript code", and as a non-goal, "Aggressively optimize". They
  also list "introduce behaviour that is likely to surprise users" as a
  non-goal.
- LLVM discards value names in release builds for memory, and people
  routinely re-enable them because `%2` instead of `%result.ptr` makes
  IR unusable for reading and breaks tests.
- General generator practice: output must be deterministic (sorted
  iteration, no timestamps, no ambient state), so that a diff shows
  only real changes.

## 3. Recurring techniques

| Technique | Who |
|---|---|
| User names are a contract; compiler names are a separate, marked class | CIRCT, Chisel, SpinalHDL |
| Derive an invented name from what it feeds or what it is computed from | SpinalHDL `_zz_<sink>`, CIRCT `_x_7to0`, Yosys `autoname` |
| Nested prefix scopes from the source construct being lowered | Chisel, SpinalHDL `Area` |
| Small fixed vocabulary of role prefixes/suffixes | Bluespec, XLS, Spade |
| Numbers only when they encode a fact (stage, index, source line) | Spade, SpinalHDL, CIRCT bit ranges |
| One source process maps to one recognisable output block | ICSC |
| Keep locals local; only cross-cycle values become state | ICSC |
| Inline by default; spill only with a reason and a name | CIRCT, XLS |
| Do little optimization, or offer debug/release modes | ICSC, CIRCT, TypeScript |
| Source location comment on every block | CIRCT, ICSC, XLS |
| Machine-readable name/line map beside the output | Spade, XLS, hgdb, HGLDD |
| Stability under small edits is an explicit goal | Chisel, XLS, ICSC |
| Type- and parameter-derived module names, not dedup counters | Chisel |

## 4. Candidate methodology for fw-hdl lowering (my synthesis)

Stated as rules a lowering pass can be reviewed against.

**R1. Every introduced entity has a provenance rule.** Each lowering
transform that creates a signal, register, state, block or module must
state how its name is derived. The preference order:

1. the user's name, unchanged;
2. a user name plus a role from a fixed vocabulary (R3);
3. the name of the sink it drives or the source it is computed from;
4. the source location (`<method>_l<line>`);
5. a counter. Reaching this level is treated as a defect to log, not as
   a normal outcome.

This implies names and source locations are carried on Zuspec IR nodes
and copied forward by every rewrite, which fits the existing rule that
manipulation belongs in Zuspec IR. An engine that cannot carry them
(XLS output, for example) is wrapped so the boundary names still follow
the scheme.

**R2. Scope gives the prefix.** A name is built from the path of source
constructs being lowered: component, then method or process, then
labelled block. A helper's internals are named after the call site's
target, as in Chisel. Loop unrolling uses the index (`_3`), which is a
fact. Branches use a label when the source has one.

**R3. A closed role vocabulary, documented once.** For example `_q`/`_d`
or `_next` for register pairs, `_en`, `_valid`/`_ready`, `_state`, one
form for a pipeline stage, one for a crossing. A reader learns it once.
The list is part of the tool's documented output contract, since CIRCT's
experience is that users will depend on it either way.

**R4. One source construct, one output construct, in source order.**
A `step()` becomes one `always_ff`, a `comb()` one `always_comb`, a
`run()` one state register plus one next-state block, emitted in the
order the source declares them, each under a `// file:line` comment
naming its origin. Control flow inside is kept as `if`/`case`, not
flattened to mux expressions.

**R5. FSM states are named, never numbered blindly.** A lowered `run()`
gets an enum-typed state whose members are named from the wait point:
a user label if present, otherwise the awaited thing
(`S_WAIT_req_ready`), otherwise the source line (`S_L42`). A line
number is preferable to an ordinal because it can be looked up; its
cost is that it changes when lines move, which R8 has to account for.

**R6. Keep locals local.** Use the use/def split ICSC uses: a variable
assigned before every use stays a block-local variable with its own
name. Only values live across a wait become registers, named
`<process>_<var>`.

**R7. Inline by default; a temporary needs a reason and gets a
derived name.** Reasons: used more than once, expression depth over a
limit, or the user named it. Never one wire per IR node.

**R8. Stable and deterministic.** Same input gives byte-identical
output. A local edit to the source changes only the corresponding
region of the output; counters, where they exist, are scoped per
process so an edit cannot renumber the rest of the module.

**R9. Restraint, with a mode switch if needed.** The default lowering
does only the optimization that makes output cleaner (constant folding,
dead code removal) and leaves the rest to synthesis. If an engine must
restructure aggressively, that is a separate mode, and the readable
mode stays the default.

**R10. Emit a name map.** A JSON side file mapping each output name and
line to its source entity and location. It serves waveform and timing
report back-annotation and covers whatever R1–R9 could not make
obvious.

**R11. Make it testable.** Readability regresses silently otherwise.
Three cheap checks:

- golden-file tests on a few representative designs, reviewed as code;
- a lint over emitted RTL that counts names matching the fallback
  pattern (level 5 of R1) and fails above a budget, ideally zero;
- a stability test: apply a small source edit and bound the size of the
  output diff.

A useful acceptance question for a golden file is the ICSC one: could a
designer take a timing path or CDC report on this RTL and find the
source line without help?

### Open questions for us

- `_d`/`_q` versus `_next`: pick one; both are common.
- Whether line-derived names (R5 fallback, R1 level 4) are acceptable
  given they shift on unrelated edits. Requiring a label where no better
  name exists is the stricter alternative.
- How R1 applies to results coming back from a synthesis engine that
  discards names. This needs a look at what each engine adapter can
  carry.
- I have not audited the current emitter against these rules. That is
  the natural next step and would turn this note into a concrete gap
  list.

## 5. Confidence and gaps

- ICSC: taken from the DVCon Europe 2019 slides (first ten pages read).
  The full paper was not readable, so details such as the exact
  register suffix convention are not confirmed.
- Bluespec: only part of the user guide was read verbatim; the naming
  conventions listed are from a summary of the rest plus course
  material. The `$D_IN`/`$EN` instance-port convention was not
  confirmed from the guide.
- SpinalHDL: `Area` prefixes, `_zz_` and `when_<File>_l<line>` come
  from a summary of the later part of the page, not verbatim text.
- XLS: the options are from the docs; how internal pipeline registers
  are named was not found.
- Vitis HLS and Catapult: no usable documentation of internal naming
  found.
- I found no published study that measures RTL readability; every
  source here is a tool's own design rationale or documentation.

## Sources

- ICSC: <https://dvcon-proceedings.org/wp-content/uploads/SystemC-to-Verilog-Compiler-a-productivity-focused-tool-for-hardware-design-in-cycle-accurate-SystemC.pdf>, <https://github.com/intel/systemc-compiler/wiki>
- CIRCT Verilog generation: <https://circt.llvm.org/docs/VerilogGeneration/>
- CIRCT FIRRTL rationale: <https://circt.llvm.org/docs/Dialects/FIRRTL/RationaleFIRRTL/>
- CIRCT HW rationale: <https://circt.llvm.org/docs/Dialects/HW/RationaleHW/>
- Chisel naming: <https://www.chisel-lang.org/docs/explanations/naming>, <https://www.chisel-lang.org/docs/cookbooks/naming>
- SpinalHDL naming: <https://spinalhdl.github.io/SpinalDoc-RTD/dev/SpinalHDL/Structuring/naming.html>
- Spade naming: <https://docs.spade-lang.org/internal/naming.html>
- Bluespec user guide: <https://raw.githubusercontent.com/B-Lang-org/bsc/main/doc/user_guide/user_guide.tex>; course slides <https://csg.csail.mit.edu/6.884/handouts/lectures/BS-Tutorial-Scheduling-2up.pdf>
- XLS codegen options: <https://google.github.io/xls/codegen_options/>
- Yosys `rename` / `autoname`: <https://yosyshq.readthedocs.io/projects/yosys/en/0.40/cmd/rename.html>, <https://testyosys.readthedocs.io/en/devel/cmd/autoname.html>
- HDL Coder traceability: <https://www.mathworks.com/help/hdlcoder/ug/traceability-report.html>, <https://www.mathworks.com/help/hdlcoder/ug/annotating-generated-code-with-comments-and-requirements.html>
- HLS source-level debugging: <https://janders.eecg.utoronto.ca/pdfs/nazanin_fpl_2014.pdf>, <https://space.pitt.edu/sites/default/files/2024-10/fpl2014.pdf>
- hgdb: <https://arxiv.org/abs/2203.05742>; Tywaves / HGLDD: <https://arxiv.org/abs/2408.10082>
- TypeScript design goals: <https://github.com/microsoft/TypeScript/wiki/TypeScript-Design-Goals>
- LLVM value names: <https://discourse.llvm.org/t/textual-ir-value-names/50790>
