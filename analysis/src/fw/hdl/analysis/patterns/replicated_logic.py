"""`replicated_logic` (plan section 5, M3): copies of one module that make up most of a parent.

Structural test, per parent instance P and module M: >= `MIN_COPIES` children of P are
instances of M with a non-zero size, and together they are >= `MIN_FRACTION` of P's size
(P and everything below it). Size is

- area: the synthesized area of the subtree (`area`, instance path -> um^2, e.g. from
  `area_by_path` on a yosys `stat` report), when given; copies with zero area (a disabled
  channel that synthesis removed) are not counted;
- otherwise a model estimate: register bits on live write paths (paths not folded to
  constant false) plus bits written by comb blocks, of the subtree. Copies disabled by a
  parameter are not seen as smaller unless the folding catches them.

Not checked (guess): generate loops (the model does not record which instances come from a
generate array; they show up as sibling copies, which this test sees).

Params: `module`, `count`, `fraction`, `measure` (area | bits), `size` (of one copy, max).
Confidence 0.5 with the bits measure, 0.6 with area, +0.1 if `fraction` >= 0.75.
"""
from __future__ import annotations

from . import Match
from .glue import _bits
from .mmio_regfile import _fold
from .valid_pipeline import reg_widths

NAME = "replicated_logic"
MIN_COPIES = 2
MIN_FRACTION = 0.5


def area_by_path(design, report) -> dict[str, float]:
    """Instance path -> rolled-up area from an `AreaReport` (paths relative to the top)."""
    out = {}
    for path in design.instances:
        rel = path.partition(".")[2]
        out[path] = report.rollup(rel)
    return out


def _bit_sizes(design) -> dict[str, int]:
    widths = reg_widths(design)
    own: dict[str, int] = {}
    for path in design.instances:
        bs = design.blocks_of(path)
        exprs = {b.writes[0].signal: b.expr for b in bs
                 if b.kind == "comb" and b.expr is not None and len(b.writes) == 1}
        n = 0
        for b in bs:
            if b.kind != "seq":
                n += _bits(b)
                continue
            for r in b.reg_writes:
                g = b.guards.get(r, [])
                if not g or any(not any(_fold(c, exprs, set()) is False for c in conj)
                                for conj in g):
                    n += widths.get(f"{path}.{r}", 1)
        own[path] = n
    memo: dict[str, int] = {}

    def total(p: str) -> int:
        if p not in memo:
            memo[p] = own[p] + sum(total(c) for c in design.instances[p].children)
        return memo[p]

    return {p: total(p) for p in design.instances}


def match(design, area: dict[str, float] | None = None) -> list[Match]:
    size = area if area is not None else _bit_sizes(design)
    measure = "area" if area is not None else "bits"
    out: list[Match] = []
    for parent, inst in design.instances.items():
        whole = size.get(parent, 0)
        if not whole:
            continue
        groups: dict[str, list[str]] = {}
        for c in inst.children:
            ci = design.instances[c]
            if not ci.black_box and size.get(c, 0) > 0:
                groups.setdefault(ci.module, []).append(c)
        for module, copies in groups.items():
            if len(copies) < MIN_COPIES:
                continue
            frac = sum(size[c] for c in copies) / whole
            if frac < MIN_FRACTION:
                continue
            conf = (0.6 if area is not None else 0.5) + (0.1 if frac >= 0.75 else 0.0)
            out.append(Match(
                pattern=NAME, instances=copies,
                params={"module": module, "count": len(copies), "fraction": round(frac, 3),
                        "measure": measure, "size": max(size[c] for c in copies)},
                confidence=round(conf, 2),
                evidence=[{"kind": "structural" if area is None else "report",
                           "ref": f"{len(copies)} x {module} = {frac:.0%} of {parent} "
                                  f"({measure})"}]))
    return out
