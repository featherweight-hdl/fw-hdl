"""`held_read`: wide config read live across a busy boundary (plan section 5, M3).

Matches a reader instance B that
  * holds state across cycles (some register of B is in its own fan-in: an FSM or busy flag),
  * reads, through combinational logic only, registers owned outside B's subtree (the
    bundle), at least `MIN_WIDTH` bits in total, and
  * the owner's writes to those registers are not gated by B: some write path (not the reset
    path) has no condition whose combinational fan-in reaches a register of B.
That is the unwritten "software won't rewrite it while the engine is busy" rule
(docs/design/held-crossing.md); a candidate for `fw_from_sync_held`.

One match per reader B. `signals` = B's input ports that read the ungated bundle;
params: `width` (bundle bits), `registers` (bundle register ids), `owners` (owner instance
paths, the child of the common ancestor that holds them), `port_width` (sum of those ports).
Limitation: B copying the bundle into its own registers at start is not recognised as safe.
"""
from __future__ import annotations

import sys

from ..model.cones import _graph
from . import Match, name_hint

NAME = "held_read"
MIN_WIDTH = 32
MIN_PORT_WIDTH = 8           # single control bits are not config
_BUSY_HINTS = ("busy", "state", "run", "active")


def _cond_signals(t, out: set) -> bool:
    """Collect signal names in a guard tree; False if any part is unknown (None)."""
    if t is None:
        return False
    if isinstance(t, bool):
        return True
    if isinstance(t, str):
        out.add(t)
        return True
    ok = True
    for x in t[1:]:
        ok = _cond_signals(x, out) and ok
    return ok


def _under(path: str, root: str) -> bool:
    return path == root or path.startswith(root + ".")


def _owner_root(owner: str, reader: str) -> str:
    """The ancestor of `owner` that is a child of the common ancestor with `reader`."""
    o, r = owner.split("."), reader.split(".")
    i = 0
    while i < min(len(o), len(r)) and o[i] == r[i]:
        i += 1
    return ".".join(o[:i + 1])


def match(design) -> list[Match]:
    drivers, storage = _graph(design)
    seq_of: dict[str, list] = {}           # register id -> [(instance path, seq Block)]
    for path, inst in design.instances.items():
        if inst.black_box:
            continue
        for b in design.blocks_of(path):
            if b.kind == "seq":
                for r in b.reg_writes:
                    seq_of.setdefault(f"{path}.{r}", []).append((path, b))
            elif b.kind == "latch":     # read through latches (often an incomplete case mux)
                srcs = sorted({f"{path}.{a.signal}" for a in b.reads})
                for w in b.latch_writes:
                    drivers.setdefault(f"{path}.{w}", []).append((srcs, 1))

    memo: dict[str, frozenset] = {}

    def leaves_of(n: str, active: set) -> frozenset:
        if n in memo:
            return memo[n]
        if n in seq_of or n not in drivers:
            return frozenset([n])
        if n in active:
            return frozenset()
        active.add(n)
        acc: set[str] = set()
        for srcs, _w in drivers[n]:
            for s in srcs:
                acc |= leaves_of(s, active)
        active.discard(n)
        memo[n] = frozenset(acc)
        return memo[n]

    def owner_inst(rid: str) -> str:
        return seq_of[rid][0][0]

    def width(rid: str) -> int:
        path = owner_inst(rid)
        rel = rid[len(path) + 1:]
        lo = hi = None
        for _p, b in seq_of[rid]:
            for a in b.writes:
                if a.signal == rel and a.lo is not None and a.hi is not None:
                    lo = a.lo if lo is None else min(lo, a.lo)
                    hi = a.hi if hi is None else max(hi, a.hi)
        return 1 if lo is None else hi - lo + 1

    def write_paths(rid: str, root: str) -> tuple[bool, bool]:
        """(ungated, written_by_b): some non-reset write path of `rid` is commanded from
        outside owner and reader and has no condition reaching a register of `root` /
        some path does reach one (the reader writes it back)."""
        rel = rid[len(owner_inst(rid)) + 1:]
        a_root = _owner_root(owner_inst(rid), root)
        ungated = by_b = False
        for path, b in seq_of[rid]:
            resets = {r.signal for r in b.resets}
            in_reset = [r.signal if r.active == "high" else ["not", r.signal]
                        for r in b.resets]
            for conds in b.guards.get(rel, [[]]):
                if any(c in in_reset for c in conds):
                    continue                    # the reset path
                sigs: set[str] = set()
                for c in conds:
                    _cond_signals(c, sigs)
                sigs -= resets
                lvs = {lf for s in sigs for lf in leaves_of(f"{path}.{s}", set())}
                hit = any(lf in seq_of and _under(owner_inst(lf), root) for lf in lvs)
                # external: the write is commanded from outside both owner and reader
                # (a bus, a top port), not by the owner's own state (a datapath register)
                ext = any(lf not in seq_of or not (_under(owner_inst(lf), root)
                                                   or _under(owner_inst(lf), a_root))
                          for lf in lvs)
                by_b |= hit
                ungated |= ext and not hit
        return ungated, by_b

    found: dict[str, Match] = {}
    old = sys.getrecursionlimit()
    sys.setrecursionlimit(max(old, 20000))
    try:
        for root, inst in design.instances.items():
            if inst.black_box or root in design.top:
                continue
            own_regs = [r for r in seq_of if _under(owner_inst(r), root)]
            state = [r for r in own_regs
                     if r in design.cones and r in design.cones[r].leaves]
            if not state:
                continue
            ports: dict[str, list[str]] = {}
            for p in inst.ports:
                if p.dir != "in" or p.width < MIN_PORT_WIDTH:
                    continue
                regs = [lf for lf in leaves_of(f"{root}.{p.name}", set())
                        if lf in seq_of and not _under(owner_inst(lf), root)]
                if regs:
                    ports[p.name] = regs
            bundle = sorted({r for rs in ports.values() for r in rs})
            paths = {r: write_paths(r, root) for r in bundle}
            ungated = [r for r in bundle if paths[r][0]]
            shared = [r for r in ungated if paths[r][1]]
            total = sum(width(r) for r in ungated)
            if total < MIN_WIDTH:
                continue
            uset = set(ungated)
            rports = sorted(p for p, rs in ports.items() if uset & set(rs))
            owners = sorted({_owner_root(owner_inst(r), root) for r in ungated})
            pw = {p.name: p.width for p in inst.ports}
            conf = 0.6 + (0.1 if any(name_hint(r, _BUSY_HINTS) for r in state) else 0.0) \
                + (0.2 if shared else 0.0)
            blocks = sorted({b.id for r in ungated for _p, b in seq_of[r]})
            ev = [{"kind": "structural",
                   "ref": f"{root} reads {total} bits of registers in {owners} "
                          f"combinationally through ports {rports}"},
                  {"kind": "structural",
                   "ref": f"{root} holds state: {sorted(state)[:4]}"},
                  {"kind": "structural",
                   "ref": f"{len(ungated)} of {len(bundle)} source registers have a write "
                          f"path not gated by any register of {root}"}]
            if shared:
                ev.append({"kind": "structural",
                           "ref": f"{root} also writes back {len(shared)} of them "
                                  f"(shared state): {shared[:4]}"})
            found[root] = (Match(
                pattern=NAME, instances=owners + [root], blocks=blocks,
                signals=[f"{root}.{p}" for p in rports],
                params={"width": total, "registers": ungated, "owners": owners,
                        "port_width": sum(pw.get(p, 0) for p in rports),
                        "shared": shared},
                confidence=round(conf, 2), evidence=ev))
    finally:
        sys.setrecursionlimit(old)
    # Keep the outermost reader: an inner reader's bundle is seen again from its ancestor.
    out = []
    for root, m in found.items():
        if any(_under(root, o) and o != root for o in found):
            continue
        out.append(m)
    return out
