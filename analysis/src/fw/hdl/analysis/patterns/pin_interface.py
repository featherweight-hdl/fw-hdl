"""`pin_interface`: a poor-fit region classifier (plan section 5, M3).

A top-level port group matched as `cycle_counted` (see `cycle_counted.top_pin_groups`) that
also carries ports wider than its req/ack strobes (data, address): a pin-level bus whose
timing an external spec fixes, e.g. a Wishbone slave or master.

Ports a protocol kit recognizes (`kits/`) never match.

Params: `instance`, `ports` (`.<top port>`), `pairs` ([ack, req]). Confidence 0.7.
"""
from __future__ import annotations

from . import Match
from .cycle_counted import to_match, top_pin_groups

NAME = "pin_interface"


def match(design) -> list[Match]:
    # ports a protocol kit recognized are typed channels, not a pin-level bus
    from ..rank.boundaries import kit_port_names

    kit = kit_port_names(design)
    return [to_match(NAME, g, 0.7) for g in top_pin_groups(design)
            if g["wide"] and not any(p.lstrip(".") in kit for pr in g["pairs"] for p in pr)]
