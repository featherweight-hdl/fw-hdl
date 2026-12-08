"""`wide_mux`: a >= 4-input, >= 16-bit mux steered by a register (plan section 5, M3).

Structural test: a block (comb, latch or seq) that writes a signal of >= `MIN_WIDTH` bits,
reads >= `MIN_INPUTS` distinct data signals of >= `MIN_WIDTH` bits each outside its branch
conditions, and branches (case selector / if / ?:) on a select whose comb fan-in, through
the hierarchy and latches, reaches a register (a grant or state register, not a bare port). Blocks of
one instance with the same select are folded into one match.

Params: `inputs` (max data inputs of one block), `width` (sum of output widths), `outputs`,
`select` (signal ids), `select_registers` (registers the select comes from), `from_arbiter`.
Confidence 0.6, +0.2 if a select register is an `arbiter` grant, +0.1 name hint.
"""
from __future__ import annotations

import sys

from ..model.cones import _graph
from . import Match, arbiter, name_hint

NAME = "wide_mux"
MIN_INPUTS = 4
MIN_WIDTH = 16
_HINTS = ("sel", "gnt", "grant", "state", "ch")


def _span(accs) -> int:
    best = 0
    for a in accs:
        if a.lo is not None and a.hi is not None:
            best = max(best, a.hi - a.lo + 1)
    return best


def match(design) -> list[Match]:
    drivers, storage = _graph(design)
    # read through latches (wb_dma_ch_sel's case muxes are latches): latch -> its reads
    latch_src: dict[str, list[str]] = {}
    for path, inst in design.instances.items():
        if inst.black_box:
            continue
        for b in design.blocks_of(path):
            if b.kind == "latch":
                for w in b.latch_writes:
                    latch_src.setdefault(f"{path}.{w}", []).extend(
                        f"{path}.{a.signal}" for a in b.reads)
    memo: dict[str, frozenset] = {}

    def leaves_of(n: str, active: set) -> frozenset:
        if n in memo:
            return memo[n]
        if n in active:
            return frozenset()
        if n in latch_src:
            edges = [(latch_src[n], 0)]
        elif n in storage or n not in drivers:
            return frozenset([n])
        else:
            edges = drivers[n]
        active.add(n)
        acc: set[str] = set()
        for srcs, _w in edges:
            for s in srcs:
                acc |= leaves_of(s, active)
        active.discard(n)
        memo[n] = frozenset(acc)
        return memo[n]

    grants = {s for m in arbiter.match(design) for s in m.signals}
    groups: dict[tuple, dict] = {}
    old = sys.getrecursionlimit()
    sys.setrecursionlimit(max(old, 20000))
    try:
        for path, inst in design.instances.items():
            if inst.black_box:
                continue
            for b in design.blocks_of(path):
                if not b.cond_reads:
                    continue
                resets = {r.signal for r in b.resets}
                sel = sorted(s for s in b.cond_reads if s not in resets)
                by_sig: dict[str, list] = {}
                for a in b.reads:
                    if a.signal not in b.cond_reads:
                        by_sig.setdefault(a.signal, []).append(a)
                data = sorted(s for s, accs in by_sig.items() if _span(accs) >= MIN_WIDTH)
                if len(data) < MIN_INPUTS:
                    continue
                outs: dict[str, list] = {}
                for a in b.writes:
                    outs.setdefault(a.signal, []).append(a)
                outs = {s: _span(a) for s, a in outs.items() if _span(a) >= MIN_WIDTH}
                if not outs:
                    continue
                regs = set()
                for s in sel:
                    regs |= {x for x in leaves_of(f"{path}.{s}", set()) if x in storage}
                if not regs:
                    continue
                g = groups.setdefault((path, tuple(sel)), {
                    "path": path, "sel": sel, "regs": set(), "outs": {}, "inputs": 0,
                    "blocks": [], "src": b.src})
                g["regs"] |= regs
                g["outs"].update(outs)
                g["inputs"] = max(g["inputs"], len(data))
                g["blocks"].append(b.id)
    finally:
        sys.setrecursionlimit(old)

    out: list[Match] = []
    for g in groups.values():
        path = g["path"]
        from_arb = sorted(g["regs"] & grants)
        sel_ids = [f"{path}.{s}" for s in g["sel"]]
        conf = 0.6 + (0.2 if from_arb else 0.0) \
            + (0.1 if any(name_hint(s, _HINTS) for s in sel_ids) else 0.0)
        ev = [{"kind": "structural",
               "ref": f"{len(g['outs'])} output(s), up to {g['inputs']} inputs of >= "
                      f"{MIN_WIDTH} bits, selected by {', '.join(g['sel'])}"}]
        if from_arb:
            ev.append({"kind": "structural", "ref": f"select comes from arbiter grant(s) "
                                                    f"{', '.join(from_arb[:4])}"})
        if g["src"] is not None:
            ev.append({"kind": "structural", "ref": f"{g['src'].file}:{g['src'].line}"})
        out.append(Match(
            pattern=NAME, instances=[path], blocks=sorted(g["blocks"]),
            signals=[f"{path}.{s}" for s in sorted(g["outs"])],
            params={"inputs": g["inputs"], "width": sum(g["outs"].values()),
                    "outputs": sorted(g["outs"]), "select": sel_ids,
                    "select_registers": sorted(g["regs"]), "from_arbiter": bool(from_arb)},
            confidence=round(min(conf, 0.95), 2), evidence=ev))
    return out
