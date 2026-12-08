"""`mmio_regfile`: a poor-fit region classifier (plan section 5, M3).

Structural test, per instance: an address input port `A` (>= 2 bits, never read one bit at
a time) and a data input port
`D` (>= 8 bits) such that registers of the instance are loaded from `D` in a seq block whose
live branch conditions (paths not folded to constant false, e.g. under a disabled
`CH_EN`) trace, through the instance's own comb logic (stopping at its input
ports, registers and child instances), back to `A`. The instance is a register file if it has
>= `MIN_REGS` such registers, or >= 1 and an address read mux: a block branching on the whole of `A` (<= `MAX_ADDR` bits,
e.g. `case (adr)`) that reads >= `MIN_READ` other signals into an output
of >= 8 bits.

A kit payload pin of a spec bus (AXI4, AXI4-Lite, AXI4-Stream) is an address only if it is
the channel's `addr` field: registers loaded under a decode of a response, id or last field
(`save_axi_rdata_reg` under `m_axi_rresp`) are a datapath, not a register file (plan K6 item 3).
Generic valid/ready payloads carry no field names and stay candidates.

Params: `address`, `data` (port ids), `registers` (decoded register ids), `count`,
`read_mux` (block ids). Confidence 0.6, +0.2 with a read mux, +0.1 if `count` >= 8.
"""
from __future__ import annotations

from ..model.cones import _graph
from . import Match

NAME = "mmio_regfile"
MIN_REGS = 4
MIN_READ = 4
MIN_ADDR = 2
MAX_ADDR = 16
MIN_DATA = 8


def _local_leaves(path: str, inst, drivers, storage):
    """Return leaves_of(signal) -> local leaf ids: inputs of `path`, registers, foreign nodes."""
    pre = path + "."
    inputs = {pre + p.name for p in inst.ports if p.dir in ("in", "inout")}
    child_pre = tuple(c + "." for c in inst.children)
    memo: dict[str, frozenset] = {}

    def leaves(n: str, active: set) -> frozenset:
        if n in memo:
            return memo[n]
        if (n in inputs or n in storage or n not in drivers or not n.startswith(pre)
                or n.startswith(child_pre)):
            return frozenset([n])
        if n in active:
            return frozenset()
        active.add(n)
        acc: set[str] = set()
        for srcs, _w in drivers[n]:
            for s in srcs:
                acc |= leaves(s, active)
        active.discard(n)
        memo[n] = frozenset(acc)
        return memo[n]

    return lambda n: leaves(n, set())


def _signals(t, acc: set) -> None:
    if isinstance(t, str):
        acc.add(t)
    elif isinstance(t, list):
        for x in t[1:]:
            _signals(x, acc)


def _has_none(t) -> bool:
    return t is None or (isinstance(t, list) and any(_has_none(x) for x in t))


def _fold(t, exprs: dict, active: set):
    """Constant value of a guard tree (True/False), resolving local 1-bit assigns; else None."""
    if isinstance(t, bool) or t is None:
        return t
    if isinstance(t, str):
        if t not in exprs or t in active:
            return None
        active.add(t)
        v = _fold(exprs[t], exprs, active)
        active.discard(t)
        return v
    vals = [_fold(x, exprs, active) for x in t[1:]]
    if t[0] == "not":
        return None if vals[0] is None else not vals[0]
    if t[0] == "and":
        return False if False in vals else (True if all(v is True for v in vals) else None)
    return True if True in vals else (False if all(v is False for v in vals) else None)


def _not_addr_pins(ports) -> set[str]:
    """Spec-bus kit payload pins at `ports` whose field is not `addr` (plan K6 item 3)."""
    from ..kits import match_kits

    out: set[str] = set()
    for c, _kit, info in match_kits(ports):
        if "bus" in info:
            out |= {p for p in c.payload if p[len(c.prefix):] != "addr"}
    return out


def _width(accs) -> int:
    best = 0
    for a in accs:
        if a.lo is not None and a.hi is not None:
            best = max(best, a.hi - a.lo + 1)
    return best


def match(design) -> list[Match]:
    drivers, storage = _graph(design)
    out: list[Match] = []
    for path, inst in design.instances.items():
        if inst.black_box:
            continue
        pre = path + "."
        addr_ports = {p.name for p in inst.ports if p.dir == "in" and p.width >= MIN_ADDR}
        data_ports = {p.name for p in inst.ports if p.dir == "in" and p.width >= MIN_DATA}
        # an address is compared as a value: never read one bit at a time (`ld[0]`)
        addr_ports -= {a.signal for b in design.blocks_of(path) for a in b.reads
                       if a.lo is not None and a.hi is not None and a.hi - a.lo + 1 < MIN_ADDR}
        if addr_ports:
            addr_ports -= _not_addr_pins(inst.ports)
        if not addr_ports or not data_ports:
            continue
        widths = {p.name: p.width for p in inst.ports}
        leaves = _local_leaves(path, inst, drivers, storage)

        def ports_of(sigs, allowed):
            acc: set[str] = set()
            for s in sigs:
                acc |= {x[len(pre):] for x in leaves(pre + s)}
            return acc & allowed

        exprs = {b.writes[0].signal: b.expr for b in design.blocks_of(path)
                 if b.kind == "comb" and b.expr is not None and len(b.writes) == 1}
        regs: dict[tuple, set] = {}          # (A, D) -> decoded registers
        sel_blocks: list[tuple] = []         # (block, address ports it branches on)
        for b in design.blocks_of(path):
            if not b.cond_reads:
                continue
            a_hit = ports_of(b.cond_reads, addr_ports)
            if not a_hit:
                continue
            sel_blocks.append((b, a_hit))
            if b.kind != "seq":
                continue
            data = {a.signal for a in b.reads if a.signal not in b.cond_reads}
            d_hit = ports_of(data, data_ports)
            if not d_hit:
                continue
            for r in b.reg_writes:
                r_hit: set[str] = set()
                for conj in b.guards.get(r, []):
                    if any(_fold(c, exprs, set()) is False for c in conj):
                        continue                 # dead path (e.g. a disabled channel)
                    sigs: set[str] = set()
                    for c in conj:
                        _signals(c, sigs)
                    if _has_none(conj):          # a multi-bit compare: use the block's
                        sigs |= set(b.cond_reads)  # condition reads instead
                    r_hit |= ports_of(sigs, a_hit)
                for d in d_hit:
                    for a in r_hit - {d}:
                        regs.setdefault((a, d), set()).add(r)
        if not regs:
            continue
        (a, d), rset = max(regs.items(), key=lambda kv: (len(kv[1]), kv[0]))
        mux = []
        for b, _a_hit in sel_blocks:
            if b.cond_reads.get(a) != [] or widths[a] > MAX_ADDR:
                continue
            other = {x.signal for x in b.reads if x.signal not in b.cond_reads}
            wide = {}
            for x in b.writes:
                wide.setdefault(x.signal, []).append(x)
            if len(other) >= MIN_READ and any(_width(v) >= MIN_DATA for v in wide.values()):
                mux.append(b.id)
        if len(rset) < MIN_REGS and not mux:
            continue
        conf = 0.6 + (0.2 if mux else 0.0) + (0.1 if len(rset) >= 8 else 0.0)
        ev = [{"kind": "structural",
               "ref": f"{len(rset)} register(s) loaded from {d} under a decode of {a}"}]
        if mux:
            ev.append({"kind": "structural", "ref": f"address read mux in {', '.join(mux)}"})
        out.append(Match(
            pattern=NAME, instances=[path], blocks=sorted(mux),
            signals=sorted(pre + r for r in rset),
            params={"module": inst.module, "address": pre + a, "data": pre + d,
                    "registers": sorted(pre + r for r in rset), "count": len(rset),
                    "read_mux": sorted(mux)},
            confidence=round(min(conf, 0.95), 2), evidence=ev))
    return out
