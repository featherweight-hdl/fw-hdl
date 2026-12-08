"""Combinational cones, flattened through the hierarchy (plan section 5 M1 "Cone").

Nodes are hierarchical signal ids `<instance path>.<signal>`. Granularity is the signal
and the block: every signal a comb block writes depends on every signal it reads.
Edges:
- comb / latch-free comb block: read -> write, weight 1 (one block = one level);
- input port: parent expression signals -> `<child>.<port>`, weight 0;
- output port: `<child>.<port>` -> parent signals on the connection's left side, weight 0.
Leaves (depth 0): registers (written in a seq block), latches, top-level ports,
black-box outputs, and anything with no driver.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Cone:
    register: str                    # hierarchical id of the register
    leaves: list[str] = field(default_factory=list)   # registers / ports / undriven
    depth: int = 0                   # longest comb chain into the D input, in blocks


def _graph(design):
    """Return (drivers, storage): node -> [(sources, weight)], set of storage nodes."""
    drivers: dict[str, list[tuple[list[str], int]]] = {}
    storage: set[str] = set()
    for path, inst in design.instances.items():
        if inst.black_box:
            continue
        for b in design.blocks_of(path):
            if b.kind == "seq":
                storage.update(f"{path}.{s}" for s in b.reg_writes)
                continue
            if b.kind == "latch":
                storage.update(f"{path}.{s}" for s in b.latch_writes)
            srcs = sorted({f"{path}.{a.signal}" for a in b.reads})
            for w in {a.signal for a in b.writes}:
                if b.kind == "latch" and w in b.latch_writes:
                    continue
                drivers.setdefault(f"{path}.{w}", []).append((srcs, 1))
    # conns are relative to the parent instance (which may sit above generate blocks).
    parent_of = {c: p for p, i in design.instances.items() for c in i.children}
    for path, inst in design.instances.items():
        anc = parent_of.get(path)
        if anc is None:
            continue
        dirs = {p.name: p.dir for p in inst.ports}
        for port, sigs in inst.conns.items():
            node = f"{path}.{port}"
            outer = [f"{anc}.{s}" for s in sigs]
            if dirs.get(port) == "out":
                for o in outer:
                    drivers.setdefault(o, []).append(([node], 0))
            elif not inst.black_box:
                drivers.setdefault(node, []).append((outer, 0))
    return drivers, storage


def build_cones(design) -> tuple[dict[str, Cone], list[str]]:
    """Per register: its comb fan-in leaves and depth. Returns (cones, diagnostics)."""
    drivers, storage = _graph(design)
    memo: dict[str, tuple[frozenset, int]] = {}
    active: set[str] = set()
    diags: list[str] = []

    def walk(n: str) -> tuple[frozenset, int]:
        if n in memo:
            return memo[n]
        if n in storage or n not in drivers:
            return frozenset([n]), 0
        if n in active:
            diags.append(f"warning: combinational loop through {n} (signal granularity)")
            return frozenset(), 0
        active.add(n)
        leaves: set[str] = set()
        depth = 0
        for srcs, w in drivers[n]:
            for s in srcs:
                lv, d = walk(s)
                leaves |= lv
                depth = max(depth, d + w)
        active.discard(n)
        memo[n] = (frozenset(leaves), depth)
        return memo[n]

    import sys
    old = sys.getrecursionlimit()
    sys.setrecursionlimit(max(old, 20000))
    try:
        cones: dict[str, Cone] = {}
        for path, inst in design.instances.items():
            if inst.black_box:
                continue
            for b in design.blocks_of(path):
                if b.kind != "seq":
                    continue
                resets = {r.signal for r in b.resets}
                leaves: set[str] = set()
                depth = 0
                for a in b.reads:
                    if a.signal in resets:
                        continue
                    lv, d = walk(f"{path}.{a.signal}")
                    leaves |= lv
                    depth = max(depth, d)
                for r in b.reg_writes:
                    rid = f"{path}.{r}"
                    c = cones.setdefault(rid, Cone(rid))
                    c.leaves = sorted(set(c.leaves) | leaves)
                    c.depth = max(c.depth, depth)
    finally:
        sys.setrecursionlimit(old)
    return dict(sorted(cones.items())), sorted(set(diags))
