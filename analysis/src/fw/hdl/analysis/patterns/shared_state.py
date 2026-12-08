"""`shared_state` (plan section 5, M3): state that more than one agent writes, in order.

The positive side of `multi_writer` (which flags the unordered case). Two forms:

- *guarded*: a register written from >= 2 seq blocks, or a memory written from >= 2 blocks,
  whose writing blocks' branch conditions share a signal (a select or grant orders them).
  Disjoint constant bit ranges are not shared (each block owns its bits).
- *cross_module*: a register of instance A written by one block, on two non-reset write
  paths commanded from different agents outside A. A path's agents: the leaves of its
  condition signals through comb logic (registers, top ports), each named by the instance
  it sits in, seen from A: the leaf's instance if it is A's ancestor, else the child of the
  common ancestor on the leaf's side (`u2` for a register in `u2.u0`). Only the path's
  positive terms count (`!we & dewe` is commanded by `dewe`). Leaves inside A are
  A's own state and are ignored. Two paths are commanded differently if each has an agent
  the other lacks (e.g. a bus decode and an engine's write-back strobe).

Guarded matches are grouped per instance; cross_module ones per (parent, module), sibling
copies folded (`count`). Not checked (guess): whether the cross-module
writers are mutually exclusive (a handshake or a busy flag between them).

Params: `form`; guarded: `state` (ids), `writers` (block ids); cross_module: `module`,
`count`, `state` (register names, relative to each copy), `agents` (instance paths). Confidence 0.5 guarded, 0.6 cross_module.
"""
from __future__ import annotations

from ..model.cones import _graph
from . import Match
from .held_read import _cond_signals
from .mmio_regfile import _fold
from .multi_writer import _disjoint_bits

NAME = "shared_state"


def _agent(leaf_inst: str, a: str) -> str | None:
    """The agent of a leaf in `leaf_inst` as seen from instance `a` (None if inside `a`)."""
    if leaf_inst == a or leaf_inst.startswith(a + "."):
        return None
    if a.startswith(leaf_inst + "."):
        return leaf_inst
    la, lb = a.split("."), leaf_inst.split(".")
    n = 0
    while n < min(len(la), len(lb)) and la[n] == lb[n]:
        n += 1
    return ".".join(lb[:n + 1])


def _guarded(design) -> list[Match]:
    writers: dict[str, list] = {}
    for path in design.instances:
        for b in design.blocks_of(path):
            names = set(b.reg_writes) if b.kind == "seq" else set()
            names |= {m["mem"] for m in b.mem_access if m.get("dir") == "write"}
            for n in names:
                writers.setdefault(f"{path}.{n}", []).append(b)
    groups: dict[str, list] = {}
    for state, bs in sorted(writers.items()):
        if len({b.id for b in bs}) < 2 or _disjoint_bits(state, bs):
            continue
        conds = [set(b.cond_reads) - {b.clock} - {r.signal for r in b.resets} for b in bs]
        if set.intersection(*conds):
            groups.setdefault(bs[0].instance, []).append((state, bs))
    out = []
    for inst, items in groups.items():
        out.append(Match(
            pattern=NAME, instances=[inst],
            blocks=sorted({b.id for _s, bs in items for b in bs}),
            signals=[s for s, _bs in items],
            params={"form": "guarded", "state": [s for s, _bs in items],
                    "writers": sorted({b.id for _s, bs in items for b in bs})},
            confidence=0.5,
            evidence=[{"kind": "structural",
                       "ref": f"{s} written from {len(bs)} blocks under a common guard"}
                      for s, bs in items]))
    return out


def _cross_module(design) -> list[Match]:
    drivers, storage = _graph(design)
    memo: dict[str, frozenset] = {}

    def leaves(n: str, active: set) -> frozenset:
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
                acc |= leaves(s, active)
        active.discard(n)
        memo[n] = frozenset(acc)
        return memo[n]

    per_inst: dict[str, dict] = {}
    for path, inst in design.instances.items():
        if inst.black_box:
            continue
        found: dict[str, tuple] = {}        # register id -> (agents, block id)
        bs = design.blocks_of(path)
        exprs = {b.writes[0].signal: b.expr for b in bs
                 if b.kind == "comb" and b.expr is not None and len(b.writes) == 1}
        for b in bs:
            if b.kind != "seq":
                continue
            resets = {r.signal for r in b.resets} | {b.clock}
            in_reset = [r.signal if r.active == "high" else ["not", r.signal]
                        for r in b.resets]
            for r in b.reg_writes:
                per_path = []
                for conds in b.guards.get(r, []):
                    if any(c in in_reset for c in conds) or \
                            any(_fold(c, exprs, set()) is False for c in conds):
                        continue                 # reset, or dead (a disabled channel)
                    sigs: set[str] = set()
                    for c in conds:          # a negated term is priority, not a command
                        if not (isinstance(c, list) and c[0] == "not"):
                            _cond_signals(c, sigs)
                    ag = set()
                    for s in sigs - resets:
                        for lf in leaves(f"{path}.{s}", set()):
                            x = _agent(lf.rpartition(".")[0], path)
                            if x is not None:
                                ag.add(x)
                    per_path.append(ag)
                if any(p - q and q - p for i, p in enumerate(per_path)
                       for q in per_path[i + 1:]):
                    found[f"{path}.{r}"] = (set().union(*per_path), b.id)
        if found:
            per_inst[path] = found
    # sibling instances of one module (channels) are folded into one match
    parent_of = {c: p for p, i in design.instances.items() for c in i.children}
    groups: dict[tuple, list[str]] = {}
    for path in per_inst:
        groups.setdefault((parent_of.get(path), design.instances[path].module), []).append(path)
    out = []
    for (_parent, module), paths in groups.items():
        found = {k: v for p in paths for k, v in per_inst[p].items()}
        agents = sorted(set().union(*(a for a, _b in found.values())))
        rel = sorted({r[len(p) + 1:] for p in paths for r in per_inst[p]})
        out.append(Match(
            pattern=NAME, instances=paths, blocks=sorted({b for _a, b in found.values()}),
            signals=sorted(found),
            params={"form": "cross_module", "module": module, "count": len(paths),
                    "state": rel, "agents": agents},
            confidence=0.6,
            evidence=[{"kind": "structural",
                       "ref": f"{module}: {len(rel)} register(s) written on paths "
                              f"commanded by {', '.join(agents)}"}]))
    return out


def match(design) -> list[Match]:
    return _guarded(design) + _cross_module(design)
