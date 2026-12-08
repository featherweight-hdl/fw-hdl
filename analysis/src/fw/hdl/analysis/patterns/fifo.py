"""`fifo`: a memory with its own write and read pointers (plan section 5, M3).

Structural test, per memory (`model.memories.find_memories`) and each instance using it:
- a write port's address and a read port's address reach (through local comb logic) a
  pointer register each, `wptr` != `rptr`;
- a pointer register is one whose seq block adds to it (`+` in `Block.arith` reading it);
- the two are updated under different guards (their own enables);
- some block of the instance reads both pointers (the full/empty compare), directly or
  through local comb logic.

Not checked yet (guess): register-array FIFOs built from separate registers and a mux,
and FIFOs that keep a count register instead of comparing pointers.

Params: `memory`, `depth`, `width`, `wptr`, `rptr`. Confidence 0.7, 0.8 with fifo/ptr names.
"""
from __future__ import annotations

from ..model.cones import _graph
from ..model.memories import find_memories
from . import Match, name_hint
from .handshake_register import local_view

NAME = "fifo"


def _pointers(design, path: str) -> dict[str, list]:
    """Self-incremented registers of `path` -> their guard paths."""
    out: dict[str, list] = {}
    for b in design.blocks_of(path):
        if b.kind != "seq":
            continue
        for o in b.arith:
            if o["op"] != "+":
                continue
            for r in b.reg_writes:
                if r in o["reads"]:
                    out.setdefault(f"{path}.{r}", []).extend(b.guards.get(r, []))
    return out


def match(design) -> list[Match]:
    drivers, storage = _graph(design)
    out = []
    for mem in find_memories(design).values():
        if not (mem.write_ports and mem.read_ports):
            continue
        for path in mem.instances or [mem.instance]:
            ptrs = _pointers(design, path)
            if len(ptrs) < 2:
                continue
            _regs, local, _nxt = local_view(design, drivers, storage, path)

            def reach(port) -> set:
                acc: set = set()
                for a in port.addr:
                    n = f"{path}.{a}"
                    acc |= {n} if n in storage else set(local(n))
                return acc & set(ptrs)

            ws = set().union(*(reach(p) for p in mem.write_ports))
            rs = set().union(*(reach(p) for p in mem.read_ports))
            pair = None
            for w in sorted(ws):
                for r in sorted(rs - {w}):
                    if ptrs[w] == ptrs[r]:
                        continue                 # one enable moves both: not a FIFO
                    for b in design.blocks_of(path):
                        rd: set = set()
                        for a in b.reads:
                            n = f"{path}.{a.signal}"
                            rd |= {n} if n in storage else set(local(n))
                        if w in rd and r in rd:
                            pair = (w, r, b.id)
                            break
                    if pair:
                        break
                if pair:
                    break
            if not pair:
                continue
            w, r, cmp_blk = pair
            hint = name_hint(mem.id, ("fifo", "buf", "queue")) or name_hint(w, ("ptr", "wp"))
            out.append(Match(
                pattern=NAME, instances=[path], blocks=[cmp_blk],
                signals=[f"{path}.{mem.name}", w, r],
                params={"memory": f"{path}.{mem.name}", "depth": mem.depth, "width": mem.width,
                        "wptr": w, "rptr": r},
                confidence=0.8 if hint else 0.7,
                evidence=[{"kind": "structural",
                           "ref": f"{mem.name}[{mem.depth}] written at {w.rpartition('.')[2]}, "
                                  f"read at {r.rpartition('.')[2]}, both compared in {cmp_blk}"}]))
    return out
