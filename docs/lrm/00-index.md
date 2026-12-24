# fw-hdl abstraction levels: language reference

This reference defines the SystemVerilog subsets that fw-hdl reads at each abstraction level, and what each level
means. It is normative for the G-form conformance suite in
[`conformance/gform`](../../conformance/gform/README.md), whose cases cite the rule IDs defined here.

## The levels

| Level | What a module states | Synthesizable as written? | Chapter |
|---|---|---|---|
| **RTL** | pins and cycles: any synthesizable SV | yes | [02-rtl](02-rtl.md) |
| **G-form** | *what* happens each cycle: one `always_ff` of named guarded actions on `rv_if` channels | **yes** (the defining constraint) | [04-gform](04-gform.md) |
| **P-form** | *in what order*: one sequential `always` process with blocking `get`/`put` | no: needs fw-hdl lowering | [06-pform](06-pform.md) |
| **C-form** | open (a higher, untimed level) | – | [07-cform](07-cform.md) |

The shared rules (source text, types, expressions, subroutines, verification text) are in
[01-common](01-common.md). The channel that joins G-form and P-form modules, `rv_if`, is in
[03-channels](03-channels.md). How modules of any level are put together into a design is in
[05-network](05-network.md).

**How the levels relate.**
- Each leaf module is written at exactly one level, and a design may mix levels: a G-form, a P-form and an RTL
  module can be neighbours (N.3). G-form and P-form versions of one module have the same ports and are drop-in
  swaps.
- G-form is a subset of synthesizable SV. An ordinary toolchain (here yosys with its slang frontend) builds it as
  written; fw-hdl lowering exists to improve it (buffering, pipelining, exploration), not to make it legal.
- P-form is legal SV that simulates, but its blocking `get`/`put` are timing controls inside a process, so only
  fw-hdl lowering makes it synthesizable (P.1). **Any construct that only lowering can make synthesizable belongs
  in P-form, not G-form.**
- RTL is the target of lowering and the level of hand-written neighbours (pin wrappers, existing IP).

## Rule IDs

| Prefix | Chapter | Scope |
|---|---|---|
| `S.` | 01-common | all levels |
| `R.` | 02-rtl | RTL modules |
| `CH.` | 03-channels | `rv_if`, `rv_vec_if` |
| `G.` | 04-gform | G-form modules |
| `N.` | 05-network | structural modules and the design top |
| `P.` | 06-pform | P-form modules |
| `C.` | 07-cform | reserved |

Each rule has an ID, normative text, an accepted and a rejected example where they make sense, the conformance
cases that test it, and how a violation is caught:

- **tool**: an ordinary SV tool rejects it (elaboration, lint, synthesis, or a BMC run of the channel's built-in
  assertions). The suite has `expect reject`, `by tool` cases for these.
- **checker**: the SV is legal and synthesizable, so only an fw-hdl checker can reject it. The suite reports
  these cases as RULE: the tools' view is shown, and the case passes once a checker exists.
- **none**: a convention, or a semantic statement that nothing checks.

"Must", "must not" and "may" are normative. Notes and "Tool status" paragraphs are informative.

## Conventions in examples

Examples assume `rv_if.sv` from `conformance/gform/lib` and the `(* fw_form = "g" *)` marker (S.1.3). `i` and `o`
are consumer and producer channel ports. `// ✔` marks accepted text and `// ✘` rejected text.

## Status

Written for yosys 0.71 (built-in slang frontend), Verilator and SBY with boolector, the tools the suite runs. Tool
gaps found while writing it are noted under the rule they affect and in the suite README, "Known tool gaps".

```{toctree}
:hidden:

01-common
02-rtl
03-channels
04-gform
05-network
06-pform
07-cform
PLAN
```
