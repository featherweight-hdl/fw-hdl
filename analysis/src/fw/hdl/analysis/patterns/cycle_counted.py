"""`cycle_counted`: a negative marker (plan section 5, M3 "Negative").

Structural test (pin form), on the top instance's ports, clocks and resets excluded:

- A port *attaches* to the first non-top instance whose blocks read it (input) or write it
  (output), following port connections and the top's own comb assigns (wiring).
- A req/ack pair is an output `O` and an input `I` attached to one instance `X` where `O`
  depends on `I` through 1..`MAX_HOPS` registers (ack is a registered function of req).
- The port group of `X` is every top port attached to `X`; its pairs are kept only between
  its narrowest ports (strobes). A group whose ports are all that narrow is a sideband handshake: `cycle_counted`. A group that also
  carries wider ports (data, address) is a bus: `pin_interface` (see `pin_interface.py`).

Not checked yet (guess): "no ready-like back-pressure"; the counter-gating-a-consumer form.

Params: `instance` (X), `ports` (`.<top port>`), `pairs` ([ack, req]). Confidence 0.6.
"""
from __future__ import annotations

from ..model.cones import _graph
from . import Match

NAME = "cycle_counted"
MAX_HOPS = 3


def top_pin_groups(design) -> list[dict]:
    """Top-level req/ack port groups: {instance, ports, pairs, wide}."""
    if not design.top:
        return []
    top = design.top[0]
    tinst = design.instances[top]
    drivers, storage = _graph(design)
    fanout: dict[str, list[tuple[str, int]]] = {}
    for n, edges in drivers.items():
        for srcs, w in edges:
            for s in srcs:
                fanout.setdefault(s, []).append((n, w))
    reads: dict[str, set] = {}       # instance path -> local signals its blocks read
    writes: dict[str, set] = {}
    nxt: dict[str, set] = {}         # register node -> nodes its seq block reads
    clk_rst: set[str] = set()
    for path in design.instances:
        for b in design.blocks_of(path):
            reads.setdefault(path, set()).update(a.signal for a in b.reads)
            writes.setdefault(path, set()).update(a.signal for a in b.writes)
            if b.clock:
                clk_rst.add(f"{path}.{b.clock}")
            clk_rst.update(f"{path}.{r.signal}" for r in b.resets)
            if b.kind == "seq":
                srcs = {f"{path}.{a.signal}" for a in b.reads}
                for r in b.reg_writes:
                    nxt.setdefault(f"{path}.{r}", set()).update(srcs)
    widths = {p.name: p.width for p in tinst.ports}

    def walk(start: str, step) -> tuple[set, bool]:
        """Nodes reached through wiring from `start`, and whether a clock/reset was hit."""
        seen, todo = {start}, [start]
        while todo:
            n = todo.pop()
            for m in step(n):
                if m not in seen:
                    seen.add(m)
                    todo.append(m)
        return seen, bool(seen & clk_rst)

    def attach(node: str, d: str) -> set:
        # wiring: port connections, and comb assigns of the top itself
        if d == "in":
            nodes, cr = walk(node, lambda n: [m for m, w in fanout.get(n, [])
                                              if w == 0 or m.rpartition(".")[0] == top])
            if cr:
                return set()
            table = reads
        else:
            nodes, _ = walk(node, lambda n: [s for srcs, w in drivers.get(n, [])
                                             if w == 0 or n.rpartition(".")[0] == top
                                             for s in srcs])
            table = writes
        out = set()
        for n in nodes:
            inst, _, sig = n.rpartition(".")
            if inst != top and inst in design.instances and sig in table.get(inst, ()):
                out.add(inst)
        return out

    def comb_leaves(n: str, memo: dict, active: set) -> frozenset:
        if n in memo:
            return memo[n]
        if n in storage or n not in drivers:
            return frozenset([n])
        if n in active:
            return frozenset()
        active.add(n)
        acc: set[str] = set()
        for srcs, _w in drivers[n]:
            for s in srcs:
                acc |= comb_leaves(s, memo, active)
        active.discard(n)
        memo[n] = frozenset(acc)
        return memo[n]

    memo: dict = {}

    def reg_inputs(o: str) -> set:
        """Top inputs reached backward from `o` through 1..MAX_HOPS registers."""
        found: set[str] = set()
        frontier = {x for x in comb_leaves(o, memo, set()) if x in storage}
        seen = set(frontier)
        for _hop in range(MAX_HOPS):
            nxt_frontier: set[str] = set()
            for r in frontier:
                for s in nxt.get(r, ()):
                    for x in comb_leaves(s, memo, set()):
                        if x in storage:
                            if x not in seen:
                                seen.add(x)
                                nxt_frontier.add(x)
                        elif x.rpartition(".")[0] == top:
                            found.add(x.rpartition(".")[2])
            frontier = nxt_frontier
        return found

    att: dict[str, set] = {}
    for p in tinst.ports:
        if p.dir in ("in", "out"):
            att[p.name] = attach(f"{top}.{p.name}", p.dir)
    dirs = {p.name: p.dir for p in tinst.ports}
    groups: dict[str, dict] = {}
    for o, xs in att.items():
        if dirs[o] != "out" or not xs:
            continue
        for i in reg_inputs(f"{top}.{o}"):
            if dirs.get(i) != "in" or i == o:
                continue
            for x in xs & att.get(i, set()):
                g = groups.setdefault(x, {"instance": x, "pairs": set()})
                g["pairs"].add((o, i))
    out = []
    for x, g in sorted(groups.items()):
        ports = sorted(p for p, xs in att.items() if x in xs)
        pw = min(widths[p] for p in ports)       # req/ack: the narrowest ports (strobes)
        pairs = sorted(pr for pr in g["pairs"] if widths[pr[0]] == widths[pr[1]] == pw)
        if pairs:
            out.append({"instance": x, "ports": ports, "pairs": pairs,
                        "wide": any(widths[p] > pw for p in ports)})
    return out


def to_match(name: str, g: dict, conf: float) -> Match:
    return Match(
        pattern=name, instances=[g["instance"]],
        signals=sorted(f".{p}" for p in g["ports"]),
        params={"instance": g["instance"], "ports": [f".{p}" for p in g["ports"]],
                "pairs": [list(p) for p in g["pairs"]]},
        confidence=conf,
        evidence=[{"kind": "structural",
                   "ref": "top-level ack registered from req: "
                          + ", ".join(f"{a}<-{r}" for a, r in g["pairs"][:4])}])


def match(design) -> list[Match]:
    return [to_match(NAME, g, 0.6) for g in top_pin_groups(design) if not g["wide"]]
