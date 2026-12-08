"""fw.hdl.analysis.patterns: structural pattern matchers (plan section 5, M3).

Each pattern module has `NAME` and `match(design) -> list[Match]`. Matching is structural;
names only adjust `confidence`. `match_all` runs every registered pattern.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass
class Match:
    pattern: str
    instances: list[str] = field(default_factory=list)   # instance paths
    blocks: list[str] = field(default_factory=list)      # Block ids
    signals: list[str] = field(default_factory=list)     # hierarchical signal ids
    params: dict = field(default_factory=dict)           # e.g. width, depth, N
    confidence: float = 0.5                              # 0..1
    evidence: list[dict] = field(default_factory=list)   # {kind: structural|..., ref}

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Match":
        return cls(**d)


def name_hint(sig: str, words) -> bool:
    """True if the last component of `sig` contains any of `words` (case-insensitive)."""
    leaf = sig.rsplit(".", 1)[-1].lower()
    return any(w in leaf for w in words)


def _registry():
    from . import (arbiter, cdc_channel, credit_counter, cross_boundary_waste, cycle_counted, fifo,
                   fixed_delay, glue,
                   handshake_register, held_read, mmio_regfile, multi_writer, pin_interface,
                   recurrence, replicated_logic, shared_state, skid_buffer, valid_pipeline,
                   wide_mux, width_conv)
    return {m.NAME: m for m in (recurrence, held_read, arbiter, wide_mux, fifo, skid_buffer,
                                handshake_register, valid_pipeline, credit_counter,
                                replicated_logic, shared_state, width_conv,
                                cross_boundary_waste, cdc_channel,
                                mmio_regfile, glue, cycle_counted,
                                pin_interface, fixed_delay, multi_writer)}


PATTERNS = _registry()


def match_all(design, names=None) -> list[Match]:
    """Run the named patterns (default: all) and return their matches in order."""
    out: list[Match] = []
    for name, mod in PATTERNS.items():
        if names is None or name in names:
            out.extend(mod.match(design))
    return out


__all__ = ["Match", "PATTERNS", "match_all", "name_hint"]
