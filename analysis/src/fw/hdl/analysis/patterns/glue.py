"""`glue`: a poor-fit region classifier (plan section 5, M3).

Structural test, per instance subtree: no state (no seq or latch block, no memory, no black
box anywhere below) and fewer than `MAX_BITS` bits written by its comb blocks in total (a
stand-in for "< N cells" until area reports are attributed per instance). Only the topmost
glue instance of a glue subtree is reported; sibling instances of one module are folded.

Params: `module`, `bits` (max written bits of one instance), `count`. Confidence 0.7.
"""
from __future__ import annotations

from . import Match

NAME = "glue"
MAX_BITS = 64


def _bits(b) -> int:
    n = 0
    for a in b.writes:
        n += (a.hi - a.lo + 1) if a.lo is not None and a.hi is not None else 1
    return n


def match(design) -> list[Match]:
    memo: dict[str, int | None] = {}     # path -> written bits, None if not glue

    def glue_bits(path: str):
        if path in memo:
            return memo[path]
        inst = design.instances[path]
        res = None
        if not inst.black_box:
            bs = design.blocks_of(path)
            if not any(b.kind != "comb" or b.mem_access for b in bs):
                res = sum(_bits(b) for b in bs)
                for c in inst.children:
                    cb = glue_bits(c)
                    if cb is None:
                        res = None
                        break
                    res += cb
                if res is not None and res >= MAX_BITS:
                    res = None
        memo[path] = res
        return res

    parent_of = {c: p for p, i in design.instances.items() for c in i.children}
    groups: dict[tuple, list[str]] = {}
    for path, inst in design.instances.items():
        if glue_bits(path) is None or (path in parent_of and
                                       glue_bits(parent_of[path]) is not None):
            continue
        if path not in parent_of:
            continue                      # a whole design without state is not a region
        groups.setdefault((parent_of[path], inst.module), []).append(path)
    out: list[Match] = []
    for (_parent, module), paths in groups.items():
        out.append(Match(
            pattern=NAME, instances=paths,
            params={"module": module, "bits": max(memo[p] for p in paths),
                    "count": len(paths)},
            confidence=0.7,
            evidence=[{"kind": "structural",
                       "ref": f"{module}: no state, < {MAX_BITS} written bits"}]))
    return out
