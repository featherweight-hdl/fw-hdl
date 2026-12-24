"""Build fw-hdl-positioning.pptx, the slide form of ../positioning-whitepaper.md.

Needs python-pptx:  python make_deck.py [out.pptx]
"""
import os
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

NAVY = RGBColor(0x1F, 0x2A, 0x44)
TEAL = RGBColor(0x0F, 0x7C, 0x80)
TEAL_LT = RGBColor(0xE3, 0xF2, 0xF2)
ORANGE = RGBColor(0xC8, 0x62, 0x10)
ORANGE_LT = RGBColor(0xFB, 0xEE, 0xE2)
INK = RGBColor(0x26, 0x2B, 0x33)
GREY = RGBColor(0x6B, 0x72, 0x80)
GREY_LT = RGBColor(0xF2, 0xF3, 0xF5)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

W, H = Inches(13.333), Inches(7.5)
MX = Inches(0.6)          # side margin
BODY_TOP = Inches(1.45)

prs = Presentation()
prs.slide_width, prs.slide_height = W, H
BLANK = prs.slide_layouts[6]


def _font(run, size, bold=False, color=INK, italic=False):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    run.font.name = "Calibri"


def text(slide, x, y, w, h, paras, size=18, color=INK, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, space_after=6):
    """paras: list of str or (str, dict) where dict may set size/bold/color/italic/bullet/level."""
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.03)
    for i, p in enumerate(paras):
        s, o = (p, {}) if isinstance(p, str) else p
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = o.get("align", align)
        para.space_after = Pt(o.get("space_after", space_after))
        lvl = o.get("level", 0)
        prefix = ""
        if o.get("bullet"):
            prefix = ("•  " if lvl == 0 else "–  ")
            para.level = 0
            if lvl:
                tb_indent = "      "
                prefix = tb_indent + prefix
        r = para.add_run()
        r.text = prefix + s
        _font(r, o.get("size", size if lvl == 0 else size - 2), o.get("bold", bold),
              o.get("color", color), o.get("italic", False))
    return tb


def box(slide, x, y, w, h, fill, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE):
    s = slide.shapes.add_shape(shape, x, y, w, h)
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(1.25)
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = 0.08
    s.shadow.inherit = False
    s.text_frame.text = ""
    return s


def card(slide, x, y, w, h, title, lines, fill=GREY_LT, accent=TEAL, size=15, title_size=17):
    box(slide, x, y, w, h, fill)
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y + Inches(0.15), Inches(0.08), h - Inches(0.3))
    bar.fill.solid(); bar.fill.fore_color.rgb = accent; bar.line.fill.background()
    text(slide, x + Inches(0.25), y + Inches(0.12), w - Inches(0.4), Inches(0.5),
         [(title, {"bold": True, "size": title_size, "color": accent})])
    text(slide, x + Inches(0.25), y + Inches(0.62), w - Inches(0.4), h - Inches(0.7),
         [(l, {"bullet": True}) for l in lines], size=size, space_after=4)


def new_slide(title, kicker=None, notes=None):
    s = prs.slides.add_slide(BLANK)
    band = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, W, Inches(0.12))
    band.fill.solid(); band.fill.fore_color.rgb = TEAL; band.line.fill.background()
    if kicker:
        text(s, MX, Inches(0.32), W - 2 * MX, Inches(0.35),
             [(kicker.upper(), {"size": 12, "bold": True, "color": TEAL})])
    text(s, MX, Inches(0.58), W - 2 * MX, Inches(0.8),
         [(title, {"size": 30, "bold": True, "color": NAVY})])
    n = len(prs.slides)
    text(s, W - Inches(1.4), H - Inches(0.45), Inches(0.9), Inches(0.3),
         [(str(n), {"size": 11, "color": GREY, "align": PP_ALIGN.RIGHT})])
    text(s, MX, H - Inches(0.45), Inches(6), Inches(0.3),
         [("fw-hdl  |  design intent as the anchor", {"size": 11, "color": GREY})])
    if notes:
        s.notes_slide.notes_text_frame.text = notes
    return s


def table(slide, x, y, w, rows, col_w, size=13, header_fill=NAVY, row_h=0.5, first_col_bold=True):
    nr, nc = len(rows), len(rows[0])
    shp = slide.shapes.add_table(nr, nc, x, y, w, Inches(row_h * nr))
    t = shp.table
    for j, cw in enumerate(col_w):
        t.columns[j].width = Inches(cw)
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            c = t.cell(i, j)
            c.margin_left = c.margin_right = Inches(0.08)
            c.margin_top = c.margin_bottom = Inches(0.04)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            c.fill.solid()
            c.fill.fore_color.rgb = header_fill if i == 0 else (GREY_LT if i % 2 else WHITE)
            tf = c.text_frame
            tf.word_wrap = True
            tf.text = ""
            r = tf.paragraphs[0].add_run()
            r.text = val
            if i == 0:
                _font(r, size, True, WHITE)
            else:
                _font(r, size, first_col_bold and j == 0, NAVY if (first_col_bold and j == 0) else INK)
    return t


def arrow(slide, x1, y1, x2, y2, color=GREY):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, x1, y1, x2, y2)
    c.line.color.rgb = color
    c.line.width = Pt(2)
    ln = c.line._get_or_add_ln()
    from pptx.oxml.ns import qn
    tail = ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"})
    ln.append(tail)
    return c


# 1 -------------------------------------------------------------------------------------------
s = prs.slides.add_slide(BLANK)
bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, W, H)
bg.fill.solid(); bg.fill.fore_color.rgb = NAVY; bg.line.fill.background()
acc = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, MX, Inches(2.35), Inches(1.2), Inches(0.08))
acc.fill.solid(); acc.fill.fore_color.rgb = TEAL; acc.line.fill.background()
text(s, MX, Inches(2.6), Inches(11.5), Inches(1.2),
     [("Design intent as the anchor", {"size": 48, "bold": True, "color": WHITE})])
text(s, MX, Inches(3.65), Inches(11.5), Inches(1.0),
     [("fw-hdl in the age of LLM-written RTL", {"size": 26, "color": RGBColor(0xC9, 0xE6, 0xE6)})])
text(s, MX, Inches(5.9), Inches(11.5), Inches(0.5),
     [("Positioning  |  December 2026", {"size": 16, "color": RGBColor(0xA8, 0xB0, 0xC0)})])
s.notes_slide.notes_text_frame.text = (
    "Companion to docs/design/positioning-whitepaper.md. The argument: authoring is no longer the bottleneck; "
    "trust, models and micro-architecture iteration are. A logical design kept as the source addresses all three.")

# 2 -------------------------------------------------------------------------------------------
s = new_slide("The bottleneck has moved", "Why now",
              "Cadence ChipStack RTL Generation Agent (Sep 2026), Synopsys AgentEngineer (Mar 2026), Siemens Questa "
              "One RTL Code Agent. Our own HDL traction survey: 35-80% fewer lines did not move teams when "
              "verification got no easier.")
card(s, MX, BODY_TOP + Inches(0.2), Inches(5.8), Inches(4.6), "Earlier bets: authoring",
     ["Bluespec, Chisel, SpinalHDL, Amaranth, HLS",
      "Premise: writing RTL is the bottleneck",
      "Pitch: fewer lines, more reuse, generators",
      "Result: 35–80% fewer lines did not move teams when verification got no easier"],
     fill=GREY_LT, accent=GREY)
card(s, W - MX - Inches(5.8), BODY_TOP + Inches(0.2), Inches(5.8), Inches(4.6), "2026: authoring is cheap",
     ["Cadence, Synopsys and Siemens all ship spec-to-RTL agents",
      "Benchmarks now ask whether agents improve PPA without breaking function",
      "Writing less code is no longer a pitch",
      "What is scarce now: trust, models, and fast micro-architecture iteration"],
     fill=TEAL_LT, accent=TEAL)
arrow(s, MX + Inches(5.95), BODY_TOP + Inches(2.5), W - MX - Inches(5.95), BODY_TOP + Inches(2.5), TEAL)

# 3 -------------------------------------------------------------------------------------------
s = new_slide("Everything around the RTL is still slow", "The pain",
              "Wilson Research Group 2024: 14% first-silicon success. Synopsys: 'quadrillions of cycles'; Siemens "
              "sells cloud emulation capacity. C-to-RTL rarely converges against micro-architectural RTL "
              "(SemiEngineering). Cadence claims 20-40% of implementation problems are fixable at RTL. "
              "Faster RTL generation makes every one of these worse.")
cw, ch, gap = Inches(3.85), Inches(2.3), Inches(0.24)
items = [
    ("Verification", ["14% first-silicon success (2024), lowest in ~20 years",
                      "LLM flows: testbenches and assertions are the bottleneck"]),
    ("Simulation & emulation", ["Demand in the quadrillions of cycles",
                                "Emulator queues; cloud capacity for peaks"]),
    ("Formal", ["Effective, but does not scale to large blocks",
                "C-to-RTL rarely converges on micro-architectural RTL"]),
    ("Software", ["Models arrive late, if at all",
                  "Hand-written surrogates drift from the RTL"]),
    ("Micro-arch ↔ physical design", ["Timing, area, power: a long back-and-forth",
                                         "Vendors sell shift-left PPA estimates at RTL"]),
    ("Performance models", ["Correlated to RTL by a permanent program",
                            "Each what-if needs a new RTL revision"]),
]
for i, (t, ls) in enumerate(items):
    x = MX + (cw + gap) * (i % 3)
    y = BODY_TOP + Inches(0.15) + (ch + gap) * (i // 3)
    card(s, x, y, cw, ch, t, ls, size=14, title_size=17,
         fill=ORANGE_LT if i < 4 else GREY_LT, accent=ORANGE if i < 4 else NAVY)

# 4 -------------------------------------------------------------------------------------------
s = new_slide("The loop forming today, and its gaps", "The market",
              "Vendors converge on: LLM edits RTL, SEC (Jasper SEC, VC Formal SEQ) or simulation accepts it, PD "
              "reports back. Real progress. But each revision is checked against the previous one, SEC struggles "
              "once latency changes, performance is only measured, and downstream models do not follow.")
steps = ["LLM edits RTL", "SEC / simulation vs previous RTL", "Synthesis & PD feedback", "Next edit"]
bx_w, bx_h = Inches(2.7), Inches(1.0)
y0 = BODY_TOP + Inches(0.3)
for i, st in enumerate(steps):
    x = MX + i * (bx_w + Inches(0.45))
    b = box(s, x, y0, bx_w, bx_h, NAVY)
    text(s, x, y0, bx_w, bx_h, [(st, {"size": 16, "bold": True, "color": WHITE, "align": PP_ALIGN.CENTER})],
         anchor=MSO_ANCHOR.MIDDLE)
    if i < 3:
        arrow(s, x + bx_w + Inches(0.05), y0 + bx_h / 2, x + bx_w + Inches(0.4), y0 + bx_h / 2, NAVY)
gaps = [
    ("No anchor", "Each revision is checked against the last. The chain drifts; only DV stands in the way."),
    ("SEC weakens with latency changes", "Retiming is fine. Pipelining, buffering and throughput changes break cycle-matched checks."),
    ("No performance model", "Effects are measured on each revision, never predicted."),
    ("Downstream models stay behind", "Software surrogates, DV references and formal properties do not move with the RTL."),
]
gy = y0 + bx_h + Inches(0.45)
gw = Inches(5.9)
for i, (t, d) in enumerate(gaps):
    x = MX + (gw + Inches(0.33)) * (i % 2)
    y = gy + Inches(1.45) * (i // 2)
    box(s, x, y, gw, Inches(1.25), ORANGE_LT)
    text(s, x + Inches(0.2), y + Inches(0.1), gw - Inches(0.4), Inches(1.1),
         [(t, {"bold": True, "size": 17, "color": ORANGE}), (d, {"size": 14})], space_after=3)

# 5 -------------------------------------------------------------------------------------------
s = new_slide("One logical design, many projections", "The proposition",
              "The logical design (G-form / P-form) states what a block does as transactions on channels, without "
              "committing to cycles. Every artifact is projected from it. RTL is either lowered from it or "
              "checked against it, so nothing downstream can drift. This is the difference from ESL: those "
              "models were surrogates with no proven link to RTL.")
cx, cy = W / 2, BODY_TOP + Inches(2.75)
hub_w, hub_h = Inches(3.4), Inches(1.5)
hub = box(s, int(cx - hub_w / 2), int(cy - hub_h / 2), hub_w, hub_h, NAVY)
text(s, int(cx - hub_w / 2), int(cy - hub_h / 2), hub_w, hub_h,
     [("Logical design", {"size": 22, "bold": True, "color": WHITE, "align": PP_ALIGN.CENTER, "space_after": 2}),
      ("G-form / P-form: channels, items, guarded actions",
       {"size": 13, "color": RGBColor(0xC9, 0xE6, 0xE6), "align": PP_ALIGN.CENTER})],
     anchor=MSO_ANCHOR.MIDDLE)
ann_w = Inches(3.4)
ann = box(s, int(cx - ann_w / 2), BODY_TOP - Inches(0.05), ann_w, Inches(0.75), TEAL_LT, line=TEAL)
text(s, int(cx - ann_w / 2), BODY_TOP - Inches(0.05), ann_w, Inches(0.75),
     [("Annotations file: micro-architecture knobs", {"size": 13, "bold": True, "color": TEAL,
                                                     "align": PP_ALIGN.CENTER})], anchor=MSO_ANCHOR.MIDDLE)
arrow(s, int(cx), BODY_TOP + Inches(0.72), int(cx), int(cy - hub_h / 2) - Inches(0.03), TEAL)
spokes = [
    ("RTL", "lowered, or hand/LLM-written + refinement check", -1, -1.15),
    ("Performance model", "from knobs + lowering timing", 1, -1.15),
    ("DV reference", "scoreboard, coverage, stimulus", -1, 0.05),
    ("Formal target", "smaller state space; carried to RTL", 1, 0.05),
    ("Software model", "untimed at the first RTL drop", -1, 1.25),
    ("Register map", "headers and drivers from one source", 1, 1.25),
]
sw, sh = Inches(3.7), Inches(0.95)
for name, sub, side, dy in spokes:
    x = MX if side < 0 else W - MX - sw
    y = int(cy + Inches(dy) - sh / 2)
    box(s, x, y, sw, sh, GREY_LT, line=RGBColor(0xC8, 0xCC, 0xD4))
    text(s, x + Inches(0.15), y, sw - Inches(0.3), sh,
         [(name, {"size": 16, "bold": True, "color": NAVY, "space_after": 1}), (sub, {"size": 12, "color": GREY})],
         anchor=MSO_ANCHOR.MIDDLE)
    hx = int(cx + side * hub_w / 2)
    hy = int(cy + Inches(max(min(dy, 0.6), -0.6)) * 0.9)
    ex = x + sw + Inches(0.03) if side < 0 else x - Inches(0.03)
    arrow(s, hx, hy, ex, int(y + sh / 2), TEAL)

# 6 -------------------------------------------------------------------------------------------
s = new_slide("Micro-architecture as named lowering decisions", "How",
              "Knobs live in a file separate from the logical design, so the oracle stays clean and every "
              "micro-architecture change is an auditable diff with its own estimate, synthesis result and check. "
              "Several annotation files give several checked implementations of one function.")
card(s, MX, BODY_TOP + Inches(0.15), Inches(5.6), Inches(5.0), "Knobs (examples)",
     ["Channel depth and realization: shared 2-slot, 1-slot, direct register drive",
      "Pipeline cuts within an action",
      "Fold / unfold factor",
      "Handshake vs fixed-latency stages",
      "Precompute, counter encodings, range splits",
      "Later: ordering policy where reordering is allowed"], size=15)
x2 = MX + Inches(6.0)
w2 = W - MX - x2
for i, (t, d) in enumerate([
        ("The oracle stays clean", "The logical design carries no micro-architecture, so it is valid for every variant."),
        ("Refinement can be audited", "Each change is a diff to the annotations, with its estimate, synthesis result and check."),
        ("Variants are cheap", "One logical design, several annotation files, all checked against the same oracle.")]):
    y = BODY_TOP + Inches(0.15) + Inches(1.7) * i
    box(s, x2, y, w2, Inches(1.5), TEAL_LT)
    text(s, x2 + Inches(0.25), y + Inches(0.15), w2 - Inches(0.5), Inches(1.3),
         [(t, {"bold": True, "size": 18, "color": TEAL}), (d, {"size": 15})], space_after=4)

# 7 -------------------------------------------------------------------------------------------
s = new_slide("Better options and better estimates for LLMs", "The design team's pitch",
              "When an LLM finds an improvement the knobs can't express, it becomes a new knob or named rewrite "
              "pattern (the batch-12 source fix became the batch-13 'precompute' move). Edits outside the knob "
              "space can still pass the refinement check but lose the performance model.")
table(s, MX, BODY_TOP + Inches(0.1), W - 2 * MX, [
    ["", "LLM edits RTL", "LLM chooses knobs on a logical design"],
    ["Search space", "Unbounded; many edits break function", "Legal moves explicit; channel meaning holds by construction"],
    ["Checking", "Against the previous RTL; drift over a chain", "Every variant against the same logical design"],
    ["Estimates", "Only after synthesis", "Estimator first, then synthesis feedback mapped to named actions"],
    ["Performance model", "Lost", "Kept: comes from the same knobs"],
    ["Downstream models", "Stale", "Unaffected: projected from the logical design"],
], [2.4, 4.3, 5.4], size=15, row_h=0.62)
box(s, MX, BODY_TOP + Inches(4.15), W - 2 * MX, Inches(0.95), NAVY)
text(s, MX + Inches(0.3), BODY_TOP + Inches(4.15), W - 2 * MX - Inches(0.6), Inches(0.95),
     [("An improvement the knobs can't express becomes a new knob, so the space of checked moves grows.",
       {"size": 17, "bold": True, "color": WHITE})], anchor=MSO_ANCHOR.MIDDLE)

# 8 -------------------------------------------------------------------------------------------
s = new_slide("Evidence so far: axi_dma", "What we have",
              "From estimation-and-refinement.md section 4.2. Honest reading: the best hand design (A2gr) still "
              "dominates the automatic area/throughput front. The claim is fast, checked iteration, not beating "
              "hand design.")
table(s, MX, BODY_TOP + Inches(0.1), W - 2 * MX, [
    ["Batch", "Result"],
    ["8", "G-form and P-form axi_dma lower to RTL passing all 8 configurations; G-form matches hand cycles and area"],
    ["10", "Loop picked five lowering options itself: 6.46 ns / 36.5k µm² → 4.74 ns / 28.6k µm², same architecture"],
    ["12", "Full-rate channels as a lowering choice: cycles per item 1.68 → 1.16"],
    ["13", "Hand source fixes turned into lowering moves (precompute, counter encodings)"],
    ["14", "Least area at a throughput target: 20.1k µm², within 5% of the best hand design (A2gr)"],
], [1.3, 10.8], size=15, row_h=0.62)
box(s, MX, BODY_TOP + Inches(4.15), W - 2 * MX, Inches(0.95), ORANGE_LT)
text(s, MX + Inches(0.3), BODY_TOP + Inches(4.15), W - 2 * MX - Inches(0.6), Inches(0.95),
     [("The best hand design still dominates the automatic front. The claim is fast, checked iteration, "
       "not beating hand design.", {"size": 16, "bold": True, "color": ORANGE})], anchor=MSO_ANCHOR.MIDDLE)

# 9 -------------------------------------------------------------------------------------------
s = new_slide("Performance models from knobs", "Predict, not only measure",
              "From RTL you can measure performance but not predict it by parameter. Condition: the lowering must "
              "output timing annotations from the same code path that emits RTL. Evidence for why: axi_dma "
              "cycles per item were 1.68 vs 1.20 until full-rate channels became a move; that gap came from the "
              "lowering, not a knob, and a per-knob formula would have missed it.")
card(s, MX, BODY_TOP + Inches(0.15), Inches(5.8), Inches(2.5), "From RTL",
     ["Measure after the fact: simulation, emulation, trace models",
      "Each what-if is a new RTL revision",
      "Correlation is a permanent program"], fill=GREY_LT, accent=GREY, size=15)
card(s, W - MX - Inches(5.8), BODY_TOP + Inches(0.15), Inches(5.8), Inches(2.5), "From knobs",
     ["What-if before RTL exists",
      "One calibration per knob, not per revision",
      "Correlated by construction: same knobs as the RTL"], fill=TEAL_LT, accent=TEAL, size=15)
yb = BODY_TOP + Inches(2.9)
text(s, MX, yb, W - 2 * MX, Inches(0.4),
     [("Two levels", {"size": 18, "bold": True, "color": NAVY})])
for i, (t, d) in enumerate([
        ("Analytic", "Fixed-rate parts: throughput and latency from the channel graph and action rates"),
        ("Timed logical simulation", "Data-dependent parts (arbitration, contention, backpressure): logical design "
                                     "plus derived per-action latencies. Like approximately-timed TLM, but derived")]):
    x = MX + (Inches(5.8) + (W - 2 * MX - 2 * Inches(5.8))) * i
    box(s, x, yb + Inches(0.5), Inches(5.8), Inches(1.45), WHITE, line=RGBColor(0xC8, 0xCC, 0xD4))
    text(s, x + Inches(0.2), yb + Inches(0.6), Inches(5.4), Inches(1.3),
         [(t, {"bold": True, "size": 16, "color": TEAL}), (d, {"size": 14})], space_after=3)

# 10 ------------------------------------------------------------------------------------------
s = new_slide("DV: develop on logical, sign off on implementation", "The DV team's pitch",
              "Decoupling is not removing verification. Functional DV runs once, on the logical design. Each "
              "implementation gets an automated sign-off. Liveness can depend on buffer depth in cyclic networks "
              "such as a CHI interconnect, so deadlock checks stay per variant.")
card(s, MX, BODY_TOP + Inches(0.15), Inches(5.8), Inches(4.9), "Once, on the logical design",
     ["Functional DV from day one, before any micro-architecture exists",
      "Reference model, scoreboard and coverage projected from the channel types",
      "Formal on the smaller logical design, carried to RTL through the refinement relation"],
     fill=TEAL_LT, accent=TEAL, size=16)
card(s, W - MX - Inches(5.8), BODY_TOP + Inches(0.15), Inches(5.8), Inches(4.9), "For each variant, automated",
     ["Refinement check: implementation against logical",
      "Performance regression (equivalence ignores cycles by design)",
      "Deadlock under that variant's buffering",
      "Outside the logical model: pin wrappers, clocks, CDC, reset, power, X-propagation, DFT"],
     fill=GREY_LT, accent=NAVY, size=16)

# 11 ------------------------------------------------------------------------------------------
s = new_slide("Why it has to be the logical form", "The structural argument",
              "Lifting from RTL means recovering the transaction structure from handshakes, pipelines and stall "
              "logic: the research bet in stakeholder-assessment section 8.3. For existing IP, the half step "
              "(next slides) writes the logical model beside the RTL and checks it instead.")
for i, (t, d, f, a) in enumerate([
        ("Micro-architectural RTL", "Transaction structure has been scheduled away into handshakes, pipelines and "
                                    "stall logic. A credible software or performance model cannot be lifted from it, "
                                    "only measured.", GREY_LT, GREY),
        ("Logical design", "Transactions, concurrency and function are explicit, separate from timing. Software, DV, "
                           "formal and performance models project from it directly.", TEAL_LT, TEAL),
        ("Not ESL again", "ESL models were surrogates with no proven link to RTL. Here the link is construction "
                          "(lowering) or a check (refinement).", ORANGE_LT, ORANGE)]):
    x = MX + (Inches(3.85) + Inches(0.24)) * i
    box(s, x, BODY_TOP + Inches(0.15), Inches(3.85), Inches(4.0), f)
    text(s, x + Inches(0.25), BODY_TOP + Inches(0.35), Inches(3.35), Inches(3.7),
         [(t, {"bold": True, "size": 20, "color": a, "space_after": 10}), (d, {"size": 16})])
text(s, MX, BODY_TOP + Inches(4.45), W - 2 * MX, Inches(0.6),
     [("New designs start logical. Existing IP gets a checked logical model beside its RTL.",
       {"size": 18, "bold": True, "color": NAVY, "align": PP_ALIGN.CENTER})])

# 11a -----------------------------------------------------------------------------------------
s = new_slide("Existing RTL: the half step", "Serving non-design teams now",
              "Ampere runs daily correlation regressions (90% of tests within +/-10%), refined over four CPU "
              "generations: organizations pay to keep models in step with RTL. The half step checks function "
              "exactly and correlates only timing. It drops the automated-lifting research bet: an LLM writes "
              "the model cheaply, the check makes it trustworthy. Hand RTL is where legal reordering is most "
              "common, so the reordering-tolerant oracle matters even more here.")
flow = [("Existing RTL", "stays the implementation", GREY_LT, NAVY),
        ("Logical model", "written beside it by a person or an LLM", TEAL_LT, TEAL),
        ("Refinement check", "on DV traces; formal where it finishes", NAVY, WHITE)]
fw_, fh = Inches(3.6), Inches(1.15)
fy = BODY_TOP + Inches(0.15)
for i, (t, d, fill, fc) in enumerate(flow):
    x = MX + i * (fw_ + Inches(0.66))
    box(s, x, fy, fw_, fh, fill)
    text(s, x, fy, fw_, fh, [(t, {"size": 18, "bold": True, "color": fc if fill != GREY_LT else NAVY,
                                  "align": PP_ALIGN.CENTER, "space_after": 2}),
                             (d, {"size": 13, "color": (RGBColor(0xC9, 0xE6, 0xE6) if fill == NAVY else GREY),
                                  "align": PP_ALIGN.CENTER})], anchor=MSO_ANCHOR.MIDDLE)
    if i < 2:
        arrow(s, x + fw_ + Inches(0.08), fy + fh / 2, x + fw_ + Inches(0.58), fy + fh / 2, TEAL)
cy2 = fy + fh + Inches(0.35)
card(s, MX, cy2, Inches(3.85), Inches(3.3), "Better than Ampere",
     ["Function checked exactly; only timing within a tolerance",
      "Drift becomes a failed check with a counterexample"], fill=TEAL_LT, accent=TEAL, size=15)
card(s, MX + Inches(4.09), cy2, Inches(3.85), Inches(3.3), "Who runs it",
     ["Platform / modelling team, or DV",
      "Designers change nothing they sign off",
      "They meet fw-hdl as a checked model of their own block"], fill=GREY_LT, accent=NAVY, size=15)
card(s, MX + Inches(8.18), cy2, Inches(3.95), Inches(3.3), "Measure",
     ["Releases that pass with no model change",
      "Hours to update the model when one fails",
      "Can an LLM propose the fix from the counterexample?"], fill=ORANGE_LT, accent=ORANGE, size=15)

# 11b -----------------------------------------------------------------------------------------
s = new_slide("Fitting lowering knobs to hand RTL", "System identification",
              "Different knob settings can fit the same traces: present a fit as a model of the block's timing, "
              "not a claim about how it was built. Fits are only as good as the traces, so use DV regressions. "
              "Traces show cycles, not period or area; synthesis can be a second fitting target. A test available "
              "now: fit knobs to the axi_dma hand variants (A2gr is an LLM rewrite) and compare cycles per item.")
table(s, MX, BODY_TOP + Inches(0.1), Inches(5.9), [
    ["Knob", "Seen in traces as"],
    ["Pipeline latency", "Input item to output item"],
    ["Throughput, fold", "Cycles per item, steady state"],
    ["Channel depth", "Items in flight before backpressure"],
    ["Handshake vs fixed", "Latency varies under backpressure?"],
    ["Arbitration, stalls", "Hard; may need new knobs"],
], [2.3, 3.6], size=14, row_h=0.6)
rx = MX + Inches(6.25)
rw = W - MX - rx
for i, (t, d) in enumerate([
        ("1. A performance model that extrapolates", "Traces say what the block does; fitted knobs answer \"what if 4 deep?\""),
        ("2. A measure of knob coverage", "The residual names missing knobs: existing RTL trains the lowering"),
        ("3. A path to migration", "A cycle-exact fit lets SEC link lowered and hand RTL; the block moves when its owners choose")]):
    y = BODY_TOP + Inches(0.1) + Inches(1.38) * i
    box(s, rx, y, rw, Inches(1.22), TEAL_LT if i < 2 else NAVY)
    text(s, rx + Inches(0.22), y + Inches(0.1), rw - Inches(0.4), Inches(1.1),
         [(t, {"bold": True, "size": 17, "color": TEAL if i < 2 else WHITE}),
          (d, {"size": 14, "color": INK if i < 2 else RGBColor(0xC9, 0xE6, 0xE6)})], space_after=3)
text(s, MX, BODY_TOP + Inches(4.4), W - 2 * MX, Inches(0.6),
     [("Day-one value without new designs: models first, lowering later.",
       {"size": 17, "bold": True, "color": NAVY, "align": PP_ALIGN.CENTER})])

# 11c -----------------------------------------------------------------------------------------
s = new_slide("The source language: modules first, classes as they pay", "Why SystemVerilog modules",
              "Both modules and classes are lowered by fw-hdl, and class builds are assumed static with no "
              "aliasing, so the anchor's properties live in the elaborated IR. The choice turns on reach before "
              "lowering, LLM fluency (PyHDL-Eval: GPT-4 Turbo 72.2% Verilog vs 29.8-62.0% Python HDLs; ReChisel: "
              "69.5% Verilog vs 45.1% Chisel), and ownership. Classes start inside P-form because the LRM puts "
              "anything only lowering can synthesize in P-form. Full note: source-language-and-adoption.md.")
lw = Inches(5.5)
for i, (t, d) in enumerate([
        ("Reach before lowering", "G-form builds as written: synthesis, formal and emulation with stock "
                                  "tools. Emulators keep classes on the host."),
        ("LLM fluency", "Verilog beats Python HDLs and Chisel by 10-40 points on the same problems."),
        ("Ownership", "Designers already write modules; DV binds through ordinary interfaces (UVM, cocotb)."),
        ("Where classes pay", "Generator power (a rung), and components that move: software in simulation, "
                              "hardware on the emulator.")]):
    y = BODY_TOP + Inches(0.1) + Inches(1.2) * i
    box(s, MX, y, lw, Inches(1.12), ORANGE_LT if i == 3 else TEAL_LT)
    text(s, MX + Inches(0.2), y + Inches(0.04), lw - Inches(0.3), Inches(1.08),
         [(t, {"bold": True, "size": 16, "color": ORANGE if i == 3 else TEAL}),
          (d, {"size": 13})], space_after=2)
rungs = [("0", "RTL + logical model beside it", "Models for SW and DV"),
         ("1", "G-form", "The anchor; early emulation"),
         ("2", "P-form", "Sequencing without FSMs"),
         ("3", "Value classes inside P-form", "Data types with behaviour"),
         ("4", "Classes building structure", "Generator power"),
         ("5", "C-form", "Untimed, refine down")]
rx = MX + lw + Inches(0.45)
rw = W - MX - rx
rh = Inches(0.66)
for i, (n, t, d) in enumerate(rungs):
    y = BODY_TOP + Inches(0.1) + Inches(4.0) - i * Inches(0.78)
    x = rx + Inches(0.18) * i
    w = rw - Inches(0.18) * i
    box(s, x, y, w, rh, NAVY if i == 1 else GREY_LT)
    text(s, x + Inches(0.15), y, w - Inches(0.25), rh,
         [(f"{n}  {t}", {"bold": True, "size": 15, "color": WHITE if i == 1 else NAVY}),
          (d, {"size": 12, "color": RGBColor(0xC9, 0xE6, 0xE6) if i == 1 else GREY})],
         anchor=MSO_ANCHOR.MIDDLE, space_after=0)
text(s, MX, BODY_TOP + Inches(4.95), W - 2 * MX, Inches(0.5),
     [("Per block, when it pays. Same ports and meaning on every rung: moving up is a checked refinement.",
       {"size": 16, "bold": True, "color": NAVY, "align": PP_ALIGN.CENTER})])

# 12 ------------------------------------------------------------------------------------------
s = new_slide("What each team gets", "The collective win",
              "Software teams don't adopt tools, they ask for models. The author (design) needs a benefit of their "
              "own: the knob space and estimates for the LLM loop. The program lead buys the sum.")
table(s, MX, BODY_TOP + Inches(0.05), W - 2 * MX, [
    ["Team", "Today", "With fw-hdl"],
    ["Design", "Free-form RTL edits; PD feedback mapped back by hand", "Knobs, estimates, feedback mapped to named actions; LLM proposals checked"],
    ["DV", "Re-verifies every micro-architecture revision", "Develops on logical; signs off implementation vs logical automatically"],
    ["Formal", "Proofs on RTL with all its scheduling state", "Proofs on the smaller logical design, carried to RTL"],
    ["Software", "Hand-written surrogates, late and drifting", "Model at first RTL drop; verified RTL for emulation earlier; checked models of existing IP"],
    ["Architects", "Correlation to RTL is a permanent program", "What-if from knobs, correlated by construction"],
    ["Program lead", "Emulator queues, late software, respins", "Earlier software, fewer emulator hours, earlier DV"],
], [1.9, 4.6, 5.6], size=14, row_h=0.68)

# 13 ------------------------------------------------------------------------------------------
s = new_slide("What must be true", "Requirements and known gaps",
              "Each is a known gap or work in progress. Reordering is the most important: P.9 today requires the "
              "same order on every channel, which rules out out-of-order completion across IDs, coalescing and "
              "skipping ahead, all allowed by CHI.")
reqs = [
    ("Reordering-tolerant oracle", "State permitted reorderings (per-ID order, nondeterminism); the check accepts any permitted order"),
    ("General refinement check (C1)", "The anchor for hand edits, LLM edits and late netlist fixes; fast verdicts"),
    ("Timing from the lowering", "Emitted with the RTL; checked against RTL cycle counts in regression"),
    ("Incremental refinement & late changes", "Readable RTL with stable names; annotations in an independent file; a defined path for fixes after freeze"),
    ("Checks that scale", "Formal where it finishes; fast trace comparison where it doesn't"),
    ("Software model emitter", "The 100x-Verilator claim is a hypothesis until it exists"),
]
for i, (t, d) in enumerate(reqs):
    x = MX + (Inches(5.95) + Inches(0.23)) * (i % 2)
    y = BODY_TOP + Inches(0.1) + Inches(1.62) * (i // 2)
    box(s, x, y, Inches(5.95), Inches(1.45), ORANGE_LT if i == 0 else GREY_LT)
    text(s, x + Inches(0.2), y + Inches(0.12), Inches(5.55), Inches(1.3),
         [(f"{i + 1}. {t}", {"bold": True, "size": 17, "color": ORANGE if i == 0 else NAVY}),
          (d, {"size": 14})], space_after=3)

# 14 ------------------------------------------------------------------------------------------
s = new_slide("Proof points", "What to show, in order",
              "Demo 2 is the cheapest high-value next step: the data already exists for axi_dma. Demo 6 forces "
              "the reordering requirement on a real interconnect (the chi_ic G/P-form packet).")
table(s, MX, BODY_TOP + Inches(0.05), W - 2 * MX, [
    ["#", "Demonstration", "Shows", "Status"],
    ["1", "axi_dma refined from G-form vs hand designs over a throughput sweep", "Checked exploration", "Done"],
    ["2", "Knob sweep: predicted vs measured cycles per item", "Performance model correlated by construction", "Next"],
    ["3", "Refinement check accepts/rejects hand and LLM RTL; time to verdict", "The anchor (C1)", "Partial"],
    ["4", "LLM choosing knobs vs editing RTL, same budget", "Better options for LLMs", "Planned"],
    ["5", "Logical peripheral → RTL + Renode model booting Zephyr/Linux", "Software model that cannot lag", "Hypothesis"],
    ["6", "chi_ic with a reordering-tolerant oracle", "Requirement 1 on an interconnect", "In progress"],
    ["7", "Knob fit to axi_dma hand variants; read the residual", "Extrapolating model; knob coverage", "Next"],
    ["8", "Half step on an existing peripheral across its releases", "Models of existing IP stay in step", "Planned"],
    ["9", "axi_dma tuned per emulator (Palladium, Strato, FPGA), all checked", "Verified RTL earlier; emulation speed", "Approach defined"],
    ["10", "CHI bench views regenerated as configurations; generated harness", "Emulation setup without a fork", "Approach defined"],
], [0.5, 5.9, 3.9, 1.8], size=12, row_h=0.46)

# 15 ------------------------------------------------------------------------------------------
s = prs.slides.add_slide(BLANK)
bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, W, H)
bg.fill.solid(); bg.fill.fore_color.rgb = NAVY; bg.line.fill.background()
text(s, MX, Inches(0.7), W - 2 * MX, Inches(0.5),
     [("THE PITCH", {"size": 14, "bold": True, "color": RGBColor(0x7F, 0xC8, 0xCA)})])
text(s, Inches(1.2), Inches(1.6), W - Inches(2.4), Inches(4.5), [
    ("LLMs make RTL cheap. Everything around RTL is still slow: simulation, formal, software bring-up, "
     "and models that drift.", {"size": 26, "color": WHITE, "space_after": 18}),
    ("fw-hdl keeps one logical design as the source. Software models, DV references, formal targets and "
     "performance models are projected from it. RTL is lowered from it or checked against it.",
     {"size": 26, "color": WHITE, "space_after": 18}),
    ("Micro-architecture becomes named knobs the LLM loop explores, with estimates to guide it and a proof at "
     "each step.", {"size": 26, "bold": True, "color": RGBColor(0xC9, 0xE6, 0xE6)}),
])
text(s, MX, H - Inches(0.8), W - 2 * MX, Inches(0.4),
     [("Details and sources: docs/design/positioning-whitepaper.md",
       {"size": 13, "color": RGBColor(0xA8, 0xB0, 0xC0)})])

out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                         "fw-hdl-positioning.pptx")
prs.save(out)
print("wrote", out)
