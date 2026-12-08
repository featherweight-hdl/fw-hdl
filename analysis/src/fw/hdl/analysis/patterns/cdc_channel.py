"""`cdc_channel`: kit channels carried across a clock-domain crossing (plan K6 item 2).

Structural test: an instance whose ports carry kit channels (`handshake_register.
_kit_channels`) and inside which one or more register chains copy a register of one clock
into another clock with no taps (`fixed_delay.chains` with `cdc`: a 2-flop synchronizer of
a toggle/flag handshake, as `axil_cdc_rd`). The channels are latency-insensitive: the
handshake absorbs the synchronizer's delay, so those chains are not `fixed_delay`
negatives. One match per instance.

Params: `channels` (kit channel labels at the instance), `synchronizers` (one per chain:
{head, stages}), `N` (the longest chain). Confidence 0.7.
"""
from __future__ import annotations

from . import Match

NAME = "cdc_channel"


def match(design) -> list[Match]:
    from .fixed_delay import chains
    from .handshake_register import _kit_channels

    def owner(sig: str) -> str:
        # the instance holding `sig`: its longest instance-path prefix (a register in a
        # generate block, `axi_vfifo.axi_ch[0].x_reg`, has dots of its own)
        path = sig.rpartition(".")[0]
        while path and path not in design.instances:
            path = path.rpartition(".")[0]
        return path

    per: dict[str, list[dict]] = {}
    for c in chains(design):
        if c["cdc"]:
            per.setdefault(owner(c["stages"][0]), []).append(c)
    out = []
    for path in sorted(per):
        ch = sorted({lbl for lbl, _p in _kit_channels(design, path).values()})
        if not ch:
            continue                             # no kit: fixed_delay skips it, unlabelled
        syncs = per[path]
        out.append(Match(
            pattern=NAME, instances=[path],
            signals=[s for c in syncs for s in [c["head"]] + c["stages"]],
            params={"channels": ch,
                    "synchronizers": [{"head": c["head"], "stages": c["stages"]} for c in syncs],
                    "N": max(len(c["stages"]) for c in syncs)},
            confidence=0.7,
            evidence=[{"kind": "structural",
                       "ref": f"{len(syncs)} flag synchronizer(s) across clocks carry "
                              f"{', '.join(ch)}: latency-insensitive, delay absorbed"}]))
    return out
