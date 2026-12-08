"""`multi_writer`: a negative marker (plan section 5, M3 "Negative").

Structural test: state with no single owner and no handshake guarding its writes.

- A register assigned from more than one seq block, or a memory written (`mem_access`
  dir `write`) from more than one block: no one block owns it. A register written from one
  block with an if/else priority between its writers has an owner, and is not a match.
- Blocks that write disjoint constant bit ranges of a register (`r[0] <=`, `r[1] <=`) each
  own their bits: not a match.
- *Guarded*: every writing block's branch conditions read one common signal (a select,
  grant or handshake that orders the writers), clocks and resets excluded. Not a match.

Not checked yet (guess): writers that a handshake orders across modules (state is local
to one module in Verilog, so cross-module sharing shows up as one owner with several
enables, which this pattern does not flag).

Params: `state` (register or memory id), `writers` (block ids). Confidence 0.5.
"""
from __future__ import annotations

from . import Match

NAME = "multi_writer"


def _disjoint_bits(state: str, bs) -> bool:
    rel = state.rpartition(".")[2]
    spans = []
    for b in bs:
        for a in b.writes:
            if a.signal == rel:
                if a.lo is None or a.hi is None:
                    return False
                spans.append((min(a.lo, a.hi), max(a.lo, a.hi), b.id))
    return all(x[2] == y[2] or x[1] < y[0] or y[1] < x[0]
               for i, x in enumerate(spans) for y in spans[i + 1:])


def match(design) -> list[Match]:
    writers: dict[str, list] = {}
    for path in design.instances:
        for b in design.blocks_of(path):
            names = set(b.reg_writes) if b.kind == "seq" else set()
            names |= {m["mem"] for m in b.mem_access if m.get("dir") == "write"}
            for n in names:
                writers.setdefault(f"{path}.{n}", []).append(b)
    out = []
    for state, bs in sorted(writers.items()):
        if len({b.id for b in bs}) < 2 or _disjoint_bits(state, bs):
            continue
        conds = []
        for b in bs:
            cr = {b.clock} | {r.signal for r in b.resets}
            conds.append(set(b.cond_reads) - cr)
        if set.intersection(*conds):
            continue
        out.append(Match(
            pattern=NAME, instances=sorted({b.instance for b in bs}), blocks=[b.id for b in bs],
            signals=[state], params={"state": state, "writers": [b.id for b in bs]},
            confidence=0.5,
            evidence=[{"kind": "structural",
                       "ref": f"{state} written from {len(bs)} blocks, no common guard"}]))
    return out
