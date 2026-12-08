"""`skid_buffer`: a 2-entry register pair on a handshake (plan section 5, M3).

Structural test: a `handshake_register` stage (see `handshake_register.stages`) whose
upstream ready `r_in` is driven only by registers, not by `r_out` (ready registered),
plus a second data register (the skid) that `d_in` feeds and that feeds the output data
register. The skid is written under a guard (held under stall), not every cycle.

Params: the stage's ports, `width`, `skid` (register id). Confidence 0.6, 0.7 with
skid/valid/ready names.
"""
from __future__ import annotations

from . import Match, name_hint
from .handshake_register import _short, _uniq, fold, fold_params, stages

NAME = "skid_buffer"


def _names(t, acc: set) -> bool:
    """Collect signal names of a guard tree into acc; False if it has an unknown part."""
    if t is None:
        return False
    if isinstance(t, str):
        acc.add(t)
        return True
    if isinstance(t, list):
        return all(_names(x, acc) for x in t[1:])
    return True                              # constant


def _guarded(design, path: str, reg: str) -> bool:
    """Some assigning path of `reg` has a condition other than a reset."""
    for b in design.blocks_of(path):
        guards = b.hold_guards()
        if b.kind != "seq" or reg not in guards:
            continue
        rst = {r.signal for r in b.resets}
        for p in guards[reg]:
            for c in p:
                acc: set = set()
                if not _names(c, acc) or acc - rst:
                    return True
    return False


def match(design) -> list[Match]:
    out = []
    sts = [st for st in stages(design) if st.ready_regs and st.skid
           and _guarded(design, st.path, st.skid[len(st.path) + 1:])]
    for grp in fold(design, sts):
        st = grp[0]
        hint = name_hint(st.skid, ("skid", "buf", "hold")) or name_hint(st.r_in, ("ready", "rdy"))
        path = "; ".join(f"{_short(s.d_in)} -> {_short(s.skid)} -> {_short(s.dreg)} -> {_short(s.d_out)}"
                         for s in grp)
        out.append(Match(
            pattern=NAME, instances=[st.path],
            signals=_uniq([st.v_in, st.r_in, *(s.d_in for s in grp), st.v_out, st.r_out,
                           *(s.d_out for s in grp), *(s.dreg for s in grp), *(s.skid for s in grp)]),
            params=fold_params(design, grp) | {"skid": st.skid}, confidence=0.7 if hint else 0.6,
            evidence=[{"kind": "structural",
                       "ref": f"{_short(st.r_in)} registered ({', '.join(map(_short, st.ready_regs))}); "
                              f"{path}"}]))
    return out
