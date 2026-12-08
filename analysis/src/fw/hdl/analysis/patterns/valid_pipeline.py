"""`valid_pipeline`: data plus a 1-bit valid advancing together, no ready (plan section 5, M3).

Structural test (over comb leaves, `fixed_delay.seq_fanin`; hierarchy is crossed):
- *Valid stages* V1..VN: 1-bit registers, each a plain copy of the one before (its
  assignments read exactly one signal besides clock and resets, so no enable or stall
  holds it); V1 copies the head valid `V0`, which is not itself a valid stage.
- *Data lanes* per stage k: wider registers D, not reading themselves, whose next state
  reads a lane register of stage k-1 and no other register than those and `V(k-1)`
  (for k = 1: anything besides `V0`; kept only when stage 2 reads it). The valid may
  gate the load or not; comb logic between stages is allowed. A lane register of stage
  k is gated by `V(k-1)` or sits in the instance of `Vk`.
- N = the leading stages that have a data lane, N >= `MIN_STAGES`.
- A consumer reads the valid: VN is read by a register, comb logic or a port.

The valid's readers separate this from `fixed_delay` (which skips chains made of lane
registers found here). A count-register FIFO or a stalled pipeline fails the plain-copy
test. Branching valid chains are followed only while they have one successor.

Params: `head` (V0), `valids` (V1..VN), `lanes` (per stage, register ids), `N`, `width`
(data bits per stage, from the last stage). Confidence 0.6, 0.7 with a valid-like name.
"""
from __future__ import annotations

from ..model.cones import _graph
from . import Match, name_hint
from .fixed_delay import seq_fanin

NAME = "valid_pipeline"
MIN_STAGES = 2
_VALID = ("valid", "vld", "stb")


def reg_widths(design) -> dict[str, int]:
    """register id -> bits, from the write selects of its seq blocks (1 when unknown)."""
    lohi: dict[str, tuple] = {}
    for path in design.instances:
        for b in design.blocks_of(path):
            if b.kind != "seq":
                continue
            regs = set(b.reg_writes)
            for a in b.writes:
                if a.signal not in regs or a.lo is None or a.hi is None:
                    continue
                rid = f"{path}.{a.signal}"
                lo, hi = lohi.get(rid, (a.lo, a.hi))
                lohi[rid] = (min(lo, a.lo), max(hi, a.hi))
            for r in regs:
                lohi.setdefault(f"{path}.{r}", None)
    return {r: 1 if v is None else v[1] - v[0] + 1 for r, v in lohi.items()}


def pipelines(design) -> list[dict]:
    """Each valid pipeline: {head, valids, lanes, width}."""
    nxt, leaves, _cr = seq_fanin(design)
    _drivers, storage = _graph(design)
    width = reg_widths(design)
    lv: dict[str, frozenset] = {}
    for r, srcs in nxt.items():
        acc: set[str] = set()
        for s in srcs:
            acc |= leaves(s)
        lv[r] = frozenset(acc)
    vpred: dict[str, str] = {}
    for r, srcs in nxt.items():
        if width.get(r, 1) != 1 or len(srcs) != 1:
            continue
        x = next(iter(lv[r])) if len(lv[r]) == 1 else next(iter(srcs))
        if x != r:
            vpred[r] = x
    succ: dict[str, list] = {}
    for r, p in vpred.items():
        succ.setdefault(p, []).append(r)
    read: set[str] = {s for r in lv for s in lv[r]}
    for n, ds in _drivers.items():
        for srcs, _w in ds:
            read.update(srcs)
    wide = [r for r in sorted(lv) if width.get(r, 1) > 1 and r not in lv[r]]
    out = []
    for v1 in sorted(vpred):
        head = vpred[v1]
        if head in vpred:
            continue
        valids, lanes, prev_v, prev_l = [], [], head, None
        v = v1
        while True:
            vi = v.rpartition(".")[0]
            near = [d for d in wide if prev_v in lv[d] or d.rpartition(".")[0] == vi]
            if prev_l is None:
                lane = [d for d in near if lv[d] - {head}]
            else:
                lane = [d for d in near if lv[d] & prev_l
                        and not (lv[d] & storage) - prev_l - {prev_v}]
            if not lane:
                break
            valids.append(v)
            lanes.append(lane)
            prev_v, prev_l = v, set(lane)
            nx = succ.get(v, [])
            if len(nx) != 1 or nx[0] in valids:
                break
            v = nx[0]
        if len(valids) < MIN_STAGES or valids[-1] not in read:
            continue
        for k in range(len(lanes) - 2, -1, -1):     # keep lane registers the next stage reads
            lanes[k] = [d for d in lanes[k] if any(d in lv[e] for e in lanes[k + 1])]
        out.append({"head": head, "valids": valids, "lanes": lanes,
                    "width": sum(width[d] for d in lanes[-1])})
    return out


def match(design) -> list[Match]:
    out = []
    for p in pipelines(design):
        regs = p["valids"] + [d for lane in p["lanes"] for d in lane]
        hint = any(name_hint(s, _VALID) for s in [p["head"]] + p["valids"])
        out.append(Match(
            pattern=NAME, instances=sorted({s.rpartition(".")[0] for s in regs}),
            signals=[p["head"]] + regs,
            params={"head": p["head"], "valids": p["valids"], "lanes": p["lanes"],
                    "N": len(p["valids"]), "width": p["width"]},
            confidence=0.7 if hint else 0.6,
            evidence=[{"kind": "structural",
                       "ref": f"valid {p['head']} copied through {len(p['valids'])} registers "
                              f"with {p['width']}-bit data alongside, no ready; "
                              f"{p['valids'][-1]} is read"}]))
    return out
