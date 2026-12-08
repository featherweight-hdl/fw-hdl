"""Model variants: alternative readings of the same RTL, for A/B runs (dataset records).

`baseline` is the model every command uses by default. A variant changes one modelling
choice whose effect on ranking is still being measured across IPs
(`analysis/dataset/README.md`); it is applied in `build_design` before registers, cones,
handshakes and memories are derived, so every pattern sees it.

- `composed-guards`: every pattern reads `Block.hold_guards()` (guards composed through a
  two-process `x_next` comb block) in place of `Block.guards`. By default only the
  handshake detectors do (docs/analysis/verilog-axi.md, follow-up 4).
"""
from __future__ import annotations

VARIANTS = {
    "baseline": "the default model",
    "composed-guards": "all patterns read guards composed through `x_next` comb blocks",
}


def apply(blocks: list, variant: str | None) -> None:
    """Apply `variant` to the analyzed blocks in place (None or `baseline`: no change)."""
    if variant in (None, "baseline"):
        return
    if variant not in VARIANTS:
        raise ValueError(f"unknown model variant {variant!r}; known: {', '.join(VARIANTS)}")
    if variant == "composed-guards":
        for b in blocks:
            if b.next_guards:
                b.guards = b.hold_guards()
                b.next_guards = {}
