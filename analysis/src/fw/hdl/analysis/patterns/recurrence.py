"""`recurrence`: a register in its own combinational fan-in (plan section 5, M3).

Matches when the feedback loop passes through >= 2 comb blocks (`MIN_DEPTH`) or through an
arithmetic op wider than `MIN_OP_WIDTH` bits (accumulators, wide counters, CRC/XOR feedback
through several blocks). A plain 8-bit counter in one block is not a match. Params: `width`
(register bits), `depth` (comb blocks on the longest loop path), `op_width`, `ops`.
The loop must enter through the data the register is assigned (`Block.reg_data_reads`), not
only through the conditions that enable the write: a status flag set and cleared under
conditions that read it is not a match.
"""
from __future__ import annotations

import sys

from ..model.cones import _graph
from . import Match, name_hint

NAME = "recurrence"
MIN_DEPTH = 2
MIN_OP_WIDTH = 8
_HINTS = ("cnt", "count", "acc", "sum", "crc", "ptr", "adr", "addr")


def _width(blocks, reg_rel: str) -> int | None:
    lo = hi = None
    for b in blocks:
        for a in b.writes:
            if a.signal == reg_rel and a.lo is not None and a.hi is not None:
                lo = a.lo if lo is None else min(lo, a.lo)
                hi = a.hi if hi is None else max(hi, a.hi)
    return None if lo is None else hi - lo + 1


def match(design) -> list[Match]:
    drivers, storage = _graph(design)
    seq_of: dict[str, list] = {}       # register id -> [(instance path, seq Block)]
    comb_of: dict[str, list] = {}      # comb-driven node -> [(instance path, Block)]
    for path, inst in design.instances.items():
        if inst.black_box:
            continue
        for b in design.blocks_of(path):
            if b.kind == "seq":
                for r in b.reg_writes:
                    seq_of.setdefault(f"{path}.{r}", []).append((path, b))
            else:
                for a in b.writes:
                    comb_of.setdefault(f"{path}.{a.signal}", []).append((path, b))

    leaves_memo: dict[str, frozenset] = {}

    def leaves_of(n: str, active: set) -> frozenset:
        if n in leaves_memo:
            return leaves_memo[n]
        if n in storage or n not in drivers:
            return frozenset([n])
        if n in active:
            return frozenset()
        active.add(n)
        acc: set[str] = set()
        for srcs, _w in drivers[n]:
            for s in srcs:
                acc |= leaves_of(s, active)
        active.discard(n)
        leaves_memo[n] = frozenset(acc)
        return leaves_memo[n]

    out: list[Match] = []
    old = sys.getrecursionlimit()
    sys.setrecursionlimit(max(old, 20000))
    try:
        for rid, cone in design.cones.items():
            if rid not in cone.leaves or rid not in seq_of:
                continue
            depth_memo: dict[str, int | None] = {}

            def ld(n: str, active: set) -> int | None:
                """Longest comb-block path from `rid` to `n` (None: not on the loop)."""
                if n == rid:
                    return 0
                if n in depth_memo:
                    return depth_memo[n]
                if n in storage or n not in drivers or n in active \
                        or rid not in leaves_of(n, set()):
                    return None
                active.add(n)
                best = None
                for srcs, w in drivers[n]:
                    for s in srcs:
                        d = ld(s, active)
                        if d is not None and (best is None or d + w > best):
                            best = d + w
                active.discard(n)
                depth_memo[n] = best
                return best

            depth = None
            seq_blocks = seq_of[rid]
            for path, b in seq_blocks:
                resets = {r.signal for r in b.resets}
                rel = rid[len(path) + 1:]
                # the loop must reach the value written, not only its enables: a flag set and
                # cleared under conditions that read it is not a recurrence
                srcs = b.reg_data_reads[rel] if rel in b.reg_data_reads \
                    else [a.signal for a in b.reads]
                for sig in srcs:
                    if sig in resets:
                        continue
                    d = ld(f"{path}.{sig}", set())
                    if d is not None and (depth is None or d > depth):
                        depth = d
            if depth is None:
                continue
            loop = {n for n, d in depth_memo.items() if d is not None} | {rid}
            ops: list[dict] = []
            op_blocks: set[str] = set()
            for path, b in seq_blocks:
                for o in b.arith:
                    if any(f"{path}.{s}" in loop for s in o["reads"]):
                        ops.append(o)
                        op_blocks.add(b.id)
            for n in loop - {rid}:
                for path, b in comb_of.get(n, []):
                    for o in b.arith:
                        if any(f"{path}.{s}" in loop for s in o["reads"]):
                            ops.append(o)
                            op_blocks.add(b.id)
            op_width = max((o["width"] for o in ops), default=0)
            if depth < MIN_DEPTH and op_width <= MIN_OP_WIDTH:
                continue
            path = seq_blocks[0][0]
            reg_rel = rid[len(path) + 1:]
            width = _width([b for _p, b in seq_blocks], reg_rel)
            conf = 0.6 + (0.2 if op_width > MIN_OP_WIDTH else 0.0) \
                + (0.1 if name_hint(rid, _HINTS) else 0.0)
            blocks = sorted({b.id for _p, b in seq_blocks} | op_blocks)
            ev = [{"kind": "structural",
                   "ref": f"{rid} is in its own fan-in through {depth} comb block(s)"}]
            if ops:
                ev.append({"kind": "structural",
                           "ref": f"arithmetic on the loop: "
                                  f"{sorted({(o['op'], o['width']) for o in ops})}"})
            for _p, b in seq_blocks:
                if b.src is not None:
                    ev.append({"kind": "structural", "ref": f"{b.src.file}:{b.src.line}"})
            out.append(Match(
                pattern=NAME, instances=[path], blocks=blocks, signals=[rid],
                params={"width": width, "depth": depth, "op_width": op_width,
                        "ops": sorted({o["op"] for o in ops})},
                confidence=round(min(conf, 0.95), 2), evidence=ev))
    finally:
        sys.setrecursionlimit(old)
    return out
