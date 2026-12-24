# 7. C-form (open)

C-form is reserved for a level above P-form: an untimed description of what a block computes and which items it
exchanges, with no clock, reset or per-channel order between unrelated channels. Its source language (SV classes,
Python via Zuspec, or PSS-like actions) is not decided.

Open questions:
- Which language C-form is written in, and whether fw-hdl reads it or only a Zuspec front end does.
- How a C-form block refines to P-form or G-form: by hand with an equivalence check on item streams, or by a
  generator.
- Whether C-form keeps the `rv_if` channel as its only communication, or adds untimed shared state.

Where C-form sits in adoption: it is the top rung of the ladder in
[source-language-and-adoption.md](../design/source-language-and-adoption.md) §5, above value classes inside P-form
and classes that build structure statically. That note sets the constraint any C-form language must meet: it
elaborates to the same static, channel-only Zuspec IR as the lower levels (§4 there), so refinement from C-form to
P-form is checked like any other change of level. The language itself is still open (§10 there).

The `C.` rule prefix is reserved. No conformance cases exist for this level.
