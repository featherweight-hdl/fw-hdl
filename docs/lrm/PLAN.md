# fw-hdl abstraction-level LRM + G-form conformance suite: plan and status

Packet: fw-ic-chi-gpform (wpk 2858f17b). Keep this file current as each step finishes.

## Goal

An LRM-style spec of the fw-hdl abstraction levels: RTL, G-form, P-form and C-form, with C-form left open.
For each level it lists accepted and rejected constructs, with examples. A G-form conformance suite under
`packages/fw-hdl/conformance/gform` backs the G-form chapter.

Constraint: G-form source must be tool-synthesizable as written. Constructs that only lowering can handle
belong in P-form.

## Where it stands (2026-12-20)

- The suite exists: `conformance/gform/{run.py, lib/rv_if.sv, lib/fwc.svh, cases/*.sv}` (37 cases).
  - The checks are elab (yosys+slang), lint (Verilator), synth (yosys) and BMC (SBY). sv2v is informational.
  - Last run: `conformance/gform/build/results.md`: 26 PASS, 0 FAIL, 1 XFAIL (G-VER-02), 10 RULE.
  - Tools: `export PATH=$WS/packages/yosys/bin:$WS/packages/verilator/bin:$PATH`; run with `python3 run.py`
    (run.py is not executable).
- `conformance/gform/README.md` is written. The LRM is written: `docs/lrm/00-index.md` .. `07-cform.md`.
- Rule IDs the cases cite (all are defined in the LRM; cross-checked):
  CH.7, G.1, G.2.1, G.3.1–3, G.4.1–3, G.5.1–4, G.6.1–4, G.7.1–2, G.8.1–4, G.11, N.2–N.7, P.1, P.10, R.2,
  S.1.2, S.4.2–4, S.5, S.7.1–2, S.8.1–2.
  Prefixes: S = shared/common, R = RTL, G = G-form, N = network/top, P = P-form, CH = channel (rv_if).

## Steps

1. [x] **Fix the 6 FAILs.**
   - Five BMC crashes: yosys-slang crashes when a task with a *labelled* assertion is called twice in one
     process. Fixed by unlabelling the asserts in rv_if load/pop and rv_vec_if pop; repro in
     `docs/gpform/probes/yosys-slang-task-label`. G-OBL-01/02 now match `rv_if.sv:` in the BMC log.
     LRM consequence: note the gap under S.8.1 (labels on assertions inside subroutines).
   - G-VER-02: the LRM accepts concurrent SVA in verification text (S.8.2); marked `xfail bmc` as a tool gap.
   - sv2v `modport import` gap: documented in the README, check stays informational.
2. [x] **Write `conformance/gform/README.md`.**
3. [x] **Write the LRM chapters in `docs/lrm/`.** These are Markdown, numbered:
   - `00-index.md`, which gives the levels and how they relate;
   - `01-common.md` (S.*);
   - `02-rtl.md` (R.*);
   - `03-channels.md` (CH.*, rv_if);
   - `04-gform.md` (G.*);
   - `05-network.md` (N.*);
   - `06-pform.md` (P.*);
   - `07-cform.md`, a short open chapter.

   Each rule gets a numbered ID, normative text, an accepted example and a rejected example, plus the
   conformance case(s) that test it. Where it applies, say whether rejection is tool-enforced or needs an
   fw-hdl checker (the RULE cases).

   Sources:
   - `docs/design/gpform-frontend-scoping.md`, `docs/design/pform-conveniences.md`, `docs/construct-gaps.md`;
   - `/packets/featherweight-hdl/fw-hdl-gpform/skills/fw-gpform/SKILL.md`;
   - `docs/gpform/inventory.md` and `docs/gpform/probes/g-synth` in the repo root.
4. [x] **Cross-check.** Every cited ID is defined. G.9 and G.10 have no case citing them directly
   (G.9 is covered by G-SUB-01/02 via S.7, G.10 by every accept case's synth check). Untested rules are marked
   "untested" in their chapter. Suite rerun: 26 PASS, 0 FAIL, 1 XFAIL, 10 RULE.
   - Every rule ID cited by a case is defined.
   - Every G.* rule has at least one case, or is listed as untested.
   - Rerun the suite and refresh results.md.
5. [x] **Checkpoint** (/wpk-checkpoint). Do not commit or push. The user handles git.

## Running

    cd packages/fw-hdl/conformance/gform && python3 run.py -j 8 > build/run.log 2>&1; head -3 build/results.md
