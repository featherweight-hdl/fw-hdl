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

Folding (plan K6 item 1): memories of one instance that share `wptr` and `rptr` are one FIFO
of several fields. They give one match when each memory's data meet one kit channel's payload
at the instance's ports: read data reach an output payload pin directly or through one register,
or an input payload pin is written into the memory directly or through one register
(`axi_dma_rd`'s output FIFO: 6 memories, one AXI-Stream beat). The folded match keeps the first
memory as `memory` and adds `memories`, `fields`, `kit`, the summed `width`. Others stay alone.
"""
from __future__ import annotations

from ..model.cones import _graph
from ..model.memories import find_memories
from . import Match, name_hint
from .handshake_register import _kit_channels, _short, local_view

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


def _feeds(nxt, local, path: str, mem: str, pin: str, out: bool) -> bool:
    """Memory `mem` reaches output `pin` (or input `pin` reaches `mem`), at most one register
    between."""
    p = f"{path}.{pin}"
    if out:
        return any(x == mem or mem in nxt.get(x, ()) for x in local(p))
    return p in nxt.get(mem, ()) or any(p in nxt.get(r, ()) for r in nxt.get(mem, ()))


def _fold_kit(design, path: str, nxt, local, mems: list) -> str | None:
    """Label of the kit channel all of `mems` (memory nodes) meet, or None; a channel the
    FIFO drives wins over one that feeds it."""
    ins = {p.name for p in design.instances[path].ports if p.dir == "in"}
    chans = [(not (payload & ins), lbl, payload)
             for lbl, payload in _kit_channels(design, path).values()]
    for out, lbl, payload in sorted(chans, key=lambda c: not c[0]):
        if all(any(_feeds(nxt, local, path, m, pin, out) for pin in payload) for m in mems):
            return lbl
    return None


def match(design) -> list[Match]:
    drivers, storage = _graph(design)
    views: dict[str, tuple] = {}
    found = []                                   # (path, mem, w, r, cmp_blk)
    for mem in find_memories(design).values():
        if not (mem.write_ports and mem.read_ports):
            continue
        for path in mem.instances or [mem.instance]:
            ptrs = _pointers(design, path)
            if len(ptrs) < 2:
                continue
            if path not in views:
                views[path] = local_view(design, drivers, storage, path)
            _regs, local, _nxt = views[path]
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
            found.append((path, mem, *pair))

    groups: dict[tuple, list] = {}
    for f in found:
        groups.setdefault(f[:1] + f[2:4], []).append(f)
    out = []
    for key, grp in groups.items():
        path = key[0]
        kit = None
        if len(grp) > 1:
            _regs, local, nxt = views[path]
            kit = _fold_kit(design, path, nxt, local, [f"{path}.{f[1].name}" for f in grp])
        for sub in ([grp] if kit else [[f] for f in grp]):
            out.append(_match(sub, kit))
    return out


def _match(grp: list, kit: str | None) -> Match:
    path, mem, w, r, cmp_blk = grp[0]
    names = [f[1].name for f in grp]
    hint = any(name_hint(f[1].id, ("fifo", "buf", "queue")) for f in grp) \
        or name_hint(w, ("ptr", "wp"))
    params = {"memory": f"{path}.{mem.name}", "depth": mem.depth, "width": mem.width,
              "wptr": w, "rptr": r}
    if kit:
        params |= {"width": sum(f[1].width for f in grp), "fields": len(grp),
                   "memories": [f"{path}.{n}" for n in names], "kit": kit}
    mems = ", ".join(f"{n}[{f[1].depth}]" for n, f in zip(names, grp))
    return Match(
        pattern=NAME, instances=[path], blocks=[cmp_blk],
        signals=[*(f"{path}.{n}" for n in names), w, r],
        params=params,
        confidence=0.8 if hint else 0.7,
        evidence=[{"kind": "structural",
                   "ref": f"{mems} written at {_short(w)}, "
                          f"read at {_short(r)}, both compared in {cmp_blk}"}])
