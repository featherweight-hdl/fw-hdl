"""`width_conv` (plan section 5, M3): logic that changes the width or lane layout of data.

Structural test, from the model's `Block.reshape` records. A block is a converter if it has

- a *shift* by a variable amount whose result is >= `MIN_WIDTH` bits (a barrel shifter,
  lane alignment);
- a *pack*: a concatenation of >= 2 non-constant operands, each >= `MIN_WIDTH` bits, of
  differing widths, reading >= 2 signals (narrow words merged into a wider one, or a part
  of a word re-packed with other data). Register field splits (all slices of one bus
  word) and readback packing (1-bit status fields) do not pass;
- a *fanout*: a concatenation of replications of >= 2 single bits of one vector (a byte
  enable widened to a bit mask).

Matches are per instance, sibling copies not folded. Not checked (guess): pack/unpack
across a sequence of cycles (a counter selecting a lane), which is the converter shape a
posted channel would replace; the data's consumer.

Params: `kinds` (sorted), `ops` (the passing reshape records, with block ids).
Confidence 0.5, +0.1 if >= 2 kinds in one instance.
"""
from __future__ import annotations

from . import Match

NAME = "width_conv"
MIN_WIDTH = 8


def _passes(r: dict) -> bool:
    if r["kind"] == "shift":
        return r["width"] >= MIN_WIDTH
    if r["kind"] == "pack":
        p = r["parts"]
        return len(p) >= 2 and min(p) >= MIN_WIDTH and len(set(p)) >= 2 \
            and len(r["reads"]) >= 2
    return r["kind"] == "fanout" and len(r["bits"]) >= 2


def match(design) -> list[Match]:
    out: list[Match] = []
    for path in design.instances:
        ops = [dict(r, block=b.id) for b in design.blocks_of(path) for r in b.reshape
               if _passes(r)]
        if not ops:
            continue
        kinds = sorted({r["kind"] for r in ops})
        out.append(Match(
            pattern=NAME, instances=[path], blocks=sorted({r["block"] for r in ops}),
            params={"kinds": kinds, "ops": ops},
            confidence=0.6 if len(kinds) >= 2 else 0.5,
            evidence=[{"kind": "structural",
                       "ref": f"{r['block']}: {r['kind']} to {r['width']} bits"}
                      for r in ops]))
    return out
