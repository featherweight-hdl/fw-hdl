"""`cross_boundary_waste` (plan section 5, M3): stages that only move data across a boundary.

Structural test. A *wire hop* is a port connection, or a comb block with one write that
reads one signal and has no arithmetic or reshape (a plain `assign`; an inversion also
passes, as in `fixed_delay`). `wire_src(n)` follows wire hops back from `n` to the first
node that is not driven by one. Three forms:

- *copy*: a register `R` of instance B whose next state reads exactly one signal besides
  clock and resets (`Block.reg_reads`; a plain copy, no enable), read whole (no bit
  select: the read range covers the port width, or the highest bit the instance touches) and not by an arithmetic op of the block, and that signal's wire
  source is a register `Q` of another instance A, reached through >= 1 port. Grouped per
  (A, B).
- *stage_stage*: two `handshake_register.stages` (skid buffers included) in different
  instances, where the second's `v_in` and `d_in` wire-trace to the first's `v_out` and
  `d_out` ports (or their registers).
- *fifo_fifo*: two `fifo` instances, where an input port of the second wire-traces into
  the first (its data or status ports).

Not checked (guess): a compare or reduction of the whole signal (`r <= (d == 0)`) passes as
a copy (the model keeps no per-register right-hand side); whether anything else reads the copied register's source (a tap
makes the copy a fan-out stage, not waste); enabled copies; chains through more than two
stages or FIFOs (each adjacent pair is its own match).

Params: `form`; copy: `pairs` ([Q, R] ids), `hops` (max wire hops); stage_stage:
`stages` (instance paths, upstream first), `width`; fifo_fifo: `fifos` (instance paths,
upstream first), `ports` (the second's input ports fed by the first).
Confidence 0.5 copy, 0.6 stage_stage and fifo_fifo.
"""
from __future__ import annotations

from ..model.cones import _graph
from . import Match, fifo
from .handshake_register import stages

NAME = "cross_boundary_waste"


def _wires(design) -> dict[str, tuple[str, bool]]:
    """node -> (its single wire source, True if the hop is a port connection)."""
    drivers, _storage = _graph(design)
    out: dict[str, tuple[str, bool]] = {}
    for n, ds in drivers.items():
        if len(ds) == 1 and ds[0][1] == 0 and len(ds[0][0]) == 1:
            out[n] = (ds[0][0][0], True)
    for path, inst in design.instances.items():
        if inst.black_box:
            continue
        for b in design.blocks_of(path):
            if b.kind != "comb" or len(b.writes) != 1 or b.arith or b.reshape:
                continue
            rd = {a.signal for a in b.reads}
            n = f"{path}.{b.writes[0].signal}"
            if len(rd) == 1 and not isinstance(b.expr, list) and len(drivers.get(n, [])) == 1:
                out[n] = (f"{path}.{rd.pop()}", False)
    return out


def wire_src(wires, n: str) -> tuple[str, int]:
    """(source node, number of port hops) following wire hops back from `n`."""
    seen, ports = {n}, 0
    while n in wires:
        n, is_port = wires[n]
        ports += is_port
        if n in seen:
            break
        seen.add(n)
    return n, ports


def _inst(n: str) -> str:
    return n.rpartition(".")[0]


def _width(design, path: str, sig: str) -> int:
    """Bits of `sig`: its port width, else the highest bit any block of `path` touches."""
    for p in design.instances[path].ports:
        if p.name == sig:
            return p.width
    return 1 + max((a.hi for b in design.blocks_of(path) for a in b.reads + b.writes
                    if a.signal == sig and a.hi is not None), default=0)


def _copies(design, wires) -> list[Match]:
    _drivers, storage = _graph(design)
    groups: dict[tuple, list] = {}
    for path, inst in design.instances.items():
        if inst.black_box:
            continue
        for b in design.blocks_of(path):
            if b.kind != "seq":
                continue
            cr = {b.clock} | {r.signal for r in b.resets}
            for r in b.reg_writes:
                own = b.reg_reads.get(r)
                srcs = {x for x in (own if own is not None else [a.signal for a in b.reads])
                        if x not in cr}
                if len(srcs) != 1:
                    continue
                [x] = srcs
                w = _width(design, path, x)
                if any(a.signal == x and a.lo is not None and (a.lo, a.hi) != (0, w - 1)
                       for a in b.reads) or any(x in o["reads"] for o in b.arith):
                    continue                 # a slice or arithmetic on it: logic
                q, ports = wire_src(wires, f"{path}.{x}")
                if q in storage and ports >= 1 and _inst(q) != path:
                    groups.setdefault((_inst(q), path), []).append((q, f"{path}.{r}", ports))
    out = []
    for (a, bi), items in sorted(groups.items()):
        out.append(Match(
            pattern=NAME, instances=[a, bi], signals=sorted({x for q, r, _p in items for x in (q, r)}),
            params={"form": "copy", "pairs": [[q, r] for q, r, _p in items],
                    "hops": max(p for _q, _r, p in items)},
            confidence=0.5,
            evidence=[{"kind": "structural",
                       "ref": f"{r} <= {q} through {p} port(s), no logic"} for q, r, p in items]))
    return out


def _stage_pairs(design, wires) -> list[Match]:
    sts = stages(design)
    out = []
    for s1 in sts:
        up = {s1.v_out, s1.vreg}, {s1.d_out, s1.dreg}
        for s2 in sts:
            if s2.path == s1.path:
                continue
            v, _pv = wire_src(wires, s2.v_in)
            d, _pd = wire_src(wires, s2.d_in)
            if v in up[0] and d in up[1]:
                out.append(Match(
                    pattern=NAME, instances=[s1.path, s2.path], signals=[s1.d_out, s2.d_in],
                    params={"form": "stage_stage", "stages": [s1.path, s2.path],
                            "width": min(s1.width, s2.width)},
                    confidence=0.6,
                    evidence=[{"kind": "structural",
                               "ref": f"handshake stage {s1.path} feeds stage {s2.path} "
                                      f"directly"}]))
    return out


def _fifo_pairs(design, wires) -> list[Match]:
    fs = sorted({m.instances[0] for m in fifo.match(design)})
    out = []
    for f2 in fs:
        ins = [p.name for p in design.instances[f2].ports if p.dir == "in"]
        for f1 in fs:
            if f1 == f2:
                continue
            fed = [p for p in ins if _inst(wire_src(wires, f"{f2}.{p}")[0]) == f1]
            if fed:
                out.append(Match(
                    pattern=NAME, instances=[f1, f2],
                    signals=[f"{f2}.{p}" for p in fed],
                    params={"form": "fifo_fifo", "fifos": [f1, f2], "ports": fed},
                    confidence=0.6,
                    evidence=[{"kind": "structural",
                               "ref": f"FIFO {f1} feeds FIFO {f2} ({', '.join(fed)}) "
                                      f"directly"}]))
    return out


def match(design) -> list[Match]:
    wires = _wires(design)
    return _copies(design, wires) + _stage_pairs(design, wires) + _fifo_pairs(design, wires)
