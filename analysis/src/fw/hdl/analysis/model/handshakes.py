"""Valid/ready handshake candidates (plan section 5 M1 "Handshake").

Per instance, a pair of 1-bit ports in opposite directions (v, r) is a candidate when
- a wider data port runs in v's direction, and
- some register in the instance is updated only when v & r: under v=0 no assigning path
  can be active, and under r=0 no assigning path can be active.
Paths are evaluated with 3-valued logic on the if-conditions of `Block.hold_guards`
(composed through a `x_next` comb block); 1-bit comb wires are expanded through their
assigns and comb always blocks (`Design.wire_exprs`). Resets are held inactive. `side` is
`consumer` (v in, r out) or `producer` (v out, r in).

Flags (None = not decidable from this side):
- ready_depends_on_valid_comb (consumer): r is reached from v through comb logic here;
- valid_depends_on_ready_comb (producer): v is reached from r through comb logic here;
- data_held_under_stall (producer): every register feeding v or the data ports keeps its
  value when v=1 and r=0.
Names are a ranking hint only (`name_hint`).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .cones import _graph

_HINT = re.compile(r"(valid|vld|req|stb|strobe|ready|rdy|ack|gnt|grant|go)", re.I)


@dataclass
class Handshake:
    instance: str
    side: str                        # producer | consumer
    valid: str                       # port names
    ready: str
    data: list[str] = field(default_factory=list)
    # consumer: registers updated only on v & r; producer: feeding registers held on stall
    enabled_regs: list[str] = field(default_factory=list)
    ready_depends_on_valid_comb: bool | None = None
    valid_depends_on_ready_comb: bool | None = None
    data_held_under_stall: bool | None = None
    name_hint: bool = False


def _eval(t, env: dict, wires: dict, depth: int = 0):
    if t is None:
        return None
    if isinstance(t, bool):
        return t
    if isinstance(t, str):
        if t in env:
            return env[t]
        if t in wires and depth < 6:
            return _eval(wires[t], env, wires, depth + 1)
        return None
    op = t[0]
    if op == "not":
        v = _eval(t[1], env, wires, depth)
        return None if v is None else not v
    vals = [_eval(x, env, wires, depth) for x in t[1:]]
    if op == "and":
        return False if False in vals else (True if all(v is True for v in vals) else None)
    return True if True in vals else (False if all(v is False for v in vals) else None)


def _may_assign(paths: list, env: dict, wires: dict) -> bool:
    """True unless every assigning path has a condition that is false under env."""
    return any(all(_eval(c, env, wires) is not False for c in p) for p in paths)


def _local_reaches(drivers, storage, src: str, dst: str, prefix: str) -> bool:
    """dst is driven combinationally from src, staying inside `prefix`."""
    seen, todo = set(), [dst]
    while todo:
        n = todo.pop()
        if n in seen:
            continue
        seen.add(n)
        if n != dst and n == src:
            return True
        if n in storage and n != dst:
            continue
        for srcs, _w in drivers.get(n, []):
            for s in srcs:
                if s == src:
                    return True
                if s.startswith(prefix) and s not in storage:
                    todo.append(s)
    return False


def _local_regs(drivers, storage, node: str, prefix: str) -> set[str]:
    """Registers inside `prefix` feeding `node` through comb logic (node itself if a reg)."""
    out, seen, todo = set(), set(), [node]
    while todo:
        n = todo.pop()
        if n in seen:
            continue
        seen.add(n)
        if n in storage:
            out.add(n)
            continue
        for srcs, _w in drivers.get(n, []):
            todo.extend(s for s in srcs if s.startswith(prefix))
    return out


def find_handshakes(design) -> list[Handshake]:
    drivers, storage = _graph(design)
    out: list[Handshake] = []
    for path, inst in design.instances.items():
        if inst.black_box:
            continue
        blocks = design.blocks_of(path)
        wires = design.wire_exprs(path)
        inactive = {}
        regs = {}                    # register -> (paths, block)
        for b in blocks:
            if b.kind != "seq":
                continue
            for r in b.resets:
                inactive[r.signal] = r.active == "low"
            for sig, paths in b.hold_guards().items():
                regs.setdefault(sig, []).extend(paths)
        if not regs:
            continue
        p1 = [p for p in inst.ports if p.width == 1 and p.dir in ("in", "out")]
        prefix = path + "."
        for v in p1:
            data = [p.name for p in inst.ports if p.dir == v.dir and p.width > 1]
            if not data:
                continue
            for r in p1:
                if r.dir == v.dir or r.name in inactive:
                    continue
                if v.name in inactive:
                    continue
                vn, rn = prefix + v.name, prefix + r.name
                hint = bool(_HINT.search(v.name) and _HINT.search(r.name))
                if v.dir == "in":        # consumer: some register moves only on v & r
                    en = sorted(s for s, paths in regs.items()
                                if not _may_assign(paths, {**inactive, v.name: False}, wires)
                                and not _may_assign(paths, {**inactive, r.name: False}, wires)
                                and _may_assign(paths, {**inactive, v.name: True,
                                                        r.name: True}, wires))
                    if not en:
                        continue
                    h = Handshake(path, "consumer", v.name, r.name, data, en, name_hint=hint)
                    h.ready_depends_on_valid_comb = _local_reaches(drivers, storage, vn, rn,
                                                                   prefix)
                else:                    # producer: registers feeding v/data, held on stall
                    feed = set()
                    for n in [v.name] + data:
                        feed |= {f[len(prefix):] for f in
                                 _local_regs(drivers, storage, prefix + n, prefix)}
                    stall = {**inactive, v.name: True, r.name: False}
                    if isinstance(wires.get(v.name), str):    # assign v = v_reg
                        stall[wires[v.name]] = True
                    fire = {**stall, r.name: True}
                    held = {f for f in feed
                            if not _may_assign(regs.get(f, [[]]), stall, wires)
                            and _may_assign(regs.get(f, [[]]), fire, wires)}
                    vregs = {f[len(prefix):] for f in _local_regs(drivers, storage, vn, prefix)}
                    if not held or not (held & vregs):    # valid itself must wait for r
                        continue
                    h = Handshake(path, "producer", v.name, r.name, data, sorted(held),
                                  name_hint=hint)
                    h.valid_depends_on_ready_comb = _local_reaches(drivers, storage, rn, vn,
                                                                   prefix)
                    h.data_held_under_stall = held == feed
                out.append(h)
    # A consumer pair (v, r) also looks like a producer pair (r, v); keep the consumer.
    cons = {(h.instance, h.valid, h.ready) for h in out if h.side == "consumer"}
    return [h for h in out
            if h.side == "consumer" or (h.instance, h.ready, h.valid) not in cons]
