# Questions for the reference environment

**To the agent reading this:** you are working in an environment that has
commercial EDA tools. We are in a separate environment with only open-source
tools: yosys/ABC for synthesis and OpenROAD for place and route. We want to
compare the two on a common set of small designs. Before we build the
bundle we'll send you, we need to know what your environment can do.

Background, if you want it: we will send a bundle with these contents:

- RTL for about 35 small designs (adders, multipliers, FIFOs, a small CPU or
  DMA block);
- open PDK libraries (sky130hd and asap7: liberty, LEF);
- constraints (SDC) and starting floorplans (DEF);
- a **scoring kit**: yosys, OpenSTA, OpenROAD and iverilog, plus Python
  scripts.

You would synthesize and place-and-route each design with the commercial
tools. Then the scoring kit runs on the results. Netlists and layouts stay
in your environment; only a small bundle of numbers and hashes comes back.
The full plan is in `docs/design/reference-suite.md` in the source repo, but
you don't need it to answer.

## How to answer

- Answer in the template at the end. Keep the question IDs.
- For each answer, say how you know: **checked** (you ran a command or read
  a file), **documented** (local docs or an admin note), or **unknown**.
  Unknown is a fine answer. Please don't guess. Where a person has to
  answer, say who (a role, not a name).
- Read-only checks are welcome: `--version`, `which`, reading config and
  docs, and querying the license server for counts.
- **Don't** start long tool runs. **Don't** change system configuration.
  **Don't** install anything. §I has an optional, very short timing probe:
  skip it if running a licensed tool needs approval.
- Leave out of your answers: license files and keys, license server
  hostnames and ports, usernames, internal hostnames, and verbatim vendor
  scripts or docs. Summarise instead.
- Tool names and versions go in the separate section **T** at the end. We
  store that section apart from everything else.

## A. Compute platform

- **A1.** OS and version, CPU model, cores per machine, RAM per machine.
- **A2.** Are jobs run directly, or through a scheduler (LSF, SLURM, SGE,
  other)? What is the max job time and max memory per job?
- **A3.** How many jobs can run in parallel in practice, licenses aside?
- **A4.** How much disk is available for a working area? Is it local or
  network storage?
- **A5.** Can a regular user write and run their own scripts (bash,
  Python, Tcl)? Which Python version is there? Can `pip install --user` or a
  venv be used?

## B. Bringing software in

- **B1.** Can containers run? Which runtime: Apptainer/Singularity, Docker,
  Podman, or none? Can a user run an image they brought in, or only
  approved images?
- **B2.** If not containers: can we build from source? Which compilers and
  tools are there (gcc/g++ version, cmake, make, bison, flex, tcl-dev,
  boost, swig, zlib), at what versions?
- **B3.** Network access: can the environment reach the internet (git
  clone from GitHub, PyPI, container registries)? Only through a proxy or
  mirror? Or not at all?
- **B4.** How do files get in, and is there a size limit, a review or
  approval step, or a scan? Would a ~2-5 GB container image or source tree
  be accepted?
- **B5.** Are any of these already installed: yosys, OpenSTA, OpenROAD,
  iverilog, Verilator, sv2v? If so, which versions?

## C. Getting results out

- **C1.** What may leave the environment, and through what process? We
  intend to send back only:
  - numbers (area, timing, power, runtime);
  - cell names from the open libraries and their counts;
  - text summaries of the worst timing paths (cell names, delays);
  - SHA-256 hashes of netlists and layouts.

  Is all of that allowed?
- **C2.** Is there a size limit or a review delay on outgoing files?
- **C3.** Who approves outgoing files? (A role, not a name.)

## D. Commercial tools available

For each category, say whether a tool is available. Put the tool names
and versions in section T, keyed by the category ID here.

- **D1.** Logic synthesis (timing-driven).
- **D2.** Physical-aware synthesis, if it is a separate tool or mode.
- **D3.** Place and route (placement, CTS, routing, post-route
  optimisation).
- **D4.** Static timing analysis (signoff STA).
- **D5.** Parasitic extraction (signoff RC extraction).
- **D6.** Logical equivalence checking (RTL vs gate netlist).
- **D7.** Gate-level simulation.
- **D8.** Physical verification (DRC). Only needed if the router's own
  DRC report isn't trusted.
- **D9.** Anything for library preparation: liberty to the tool's native
  format, or LEF to a physical library.

## E. Licenses

- **E1.** For each tool in D1-D7: how many licenses can we use at once?
  Do they queue or fail when none is free? Are there busy hours?
- **E2.** Do any features we'd need take extra license tokens? For example:
  high-effort or datapath synthesis, multi-threading, signoff extraction,
  datapath equivalence checking.
- **E3.** Is automated, scripted, unattended use of the tools allowed, for
  example by an agent running batch jobs?
- **E4.** Benchmarking and publication: is there a policy document, or a
  person, that says what may be done with comparison results? We plan to
  keep results internal and to refer to tools only by alias. If you can
  find the relevant license or policy terms, summarise them. Don't quote
  them.

## F. Libraries and PDKs

- **F1.** Can the synthesis tool (D1) read a liberty `.lib` directly, or
  does it need a compiled library? If it needs compiling, which tool does
  that, and does it need its own license?
- **F2.** Can the P&R tool (D3) read LEF (tech + cell) and liberty
  directly, or does it need a library-preparation step first? Which tool,
  and which license?
- **F3.** Is a setup for sky130 (sky130_fd_sc_hd) or ASAP7 already there?
  Any known problems using either with these tools? For example, ASAP7's
  liberty uses ps time units and its LEF is scaled.
- **F4.** For extraction (D5): can it use the open PDK's technology data
  (OpenRCX rules or ITF-like files), or does it need a tech file we'd have
  to provide or derive?

## G. Tool capabilities we rely on

Yes, no or partly for each. Add the relevant command or option *name* if
you know it.

- **G1.** Read plain Verilog-2005 RTL and SDC (including `set_driving_cell`,
  `set_load`, `set_input_delay`, `set_output_delay`, virtual clocks).
- **G2.** Turn off retiming, clock gating and scan insertion in synthesis.
- **G3.** Restrict synthesis and P&R to exclude a list of cells (dont_use).
- **G4.** Write the mapped netlist as structural Verilog that uses only
  library cells.
- **G5.** Start P&R from a provided floorplan DEF (die, rows, tracks, pin
  locations, tap cells) and keep the die size and pin locations fixed.
- **G6.** Build a power grid from a simple spec (straps on given layers and
  pitches), or read one from DEF.
- **G7.** Limit routing to a given layer range.
- **G8.** Write the routed design as DEF, write the post-route netlist as
  Verilog, and write SPEF from extraction.
- **G9.** Report area, worst setup/hold slack, TNS, power, wirelength,
  DRC count and clock skew in a form a script can parse.
- **G10.** For equivalence (D6): does it handle multipliers (16x16) and
  multiply-accumulate where the netlist's architecture differs from the
  RTL's? Is there a datapath mode?

## H. Operating model

- **H1.** Who would run the bundle: you (an agent), a person, or both? Can
  you submit batch jobs yourself?
- **H2.** Do you have access to the tools' documentation, so you can write
  or adapt run scripts? We'll send vendor-neutral templates. Is there an
  existing flow or reference scripts we should adapt to instead?
- **H3.** Can you keep the working area, with its netlists and layouts,
  for a few months? Then a follow-up question can be answered by rerunning
  a script on an existing result.
- **H4.** Anything that would block or slow this plan that we haven't
  asked about?

## I. Optional: run-time estimate

Skip this if running a licensed tool needs approval, or if no open library
is set up yet.

- **I1.** From experience, or from local logs: typical wall time to
  synthesize a small block (a few hundred to a few thousand cells) with D1
  at high effort? And the same block through D3 place, CTS and route?
  Include tool start-up and library loading.
- **I2.** If you can do it in under ~15 minutes without approval: write a
  registered 32-bit adder (`always @(posedge clk) s <= a + b;`) and a
  registered 16x16 multiplier. Synthesize each with D1 against any
  standard-cell library already set up there, at a tight and a loose clock.
  Report wall times and cell counts only.

---

## Answer template

```
# Reference environment: answers
Answered by: <agent / role>   Date: <YYYY-MM-DD>

## A
A1: <answer>  [checked|documented|unknown]
A2: ...
...

## B
B1: ...

(sections C-I the same way; skip I if not done)

## Blockers and surprises
<free text: anything that changes the plan>
```

```
# T: tool identities (kept separately)
D1: <vendor tool name> <version>
D2: ...
...
```
