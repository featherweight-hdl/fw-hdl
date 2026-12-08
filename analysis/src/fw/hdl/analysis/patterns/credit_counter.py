"""`credit_counter`: a counter raised by one event and lowered by another (plan section 5, M3).

Structural test, per register `C` of a seq block:
- the block has a `+` and a `-` whose operands read `C` (`Block.arith`);
- the events: signals in the block's branch conditions and in those `+`/`-` operands,
  less `C`, clock and resets; at least two (one per direction; a handshake fire `v & r`
  counts as its signals);
- `C` is compared: some other block of the instance reads only `C` (`credits != 0`) or
  tests it in a branch condition;
- the instance writes no memory: an up/down count beside a memory is a FIFO's
  occupancy, not a credit (guess: count-register FIFOs are not matched by `fifo` yet).

Not checked: which event drives which direction (`Block.guards` per path), or that an
event is a handshake (a credit-return pulse is one signal).

Params: `counter`, `width`, `events` (signal ids), `compare` (block ids). Confidence 0.5,
0.6 with a credit-like name.
"""
from __future__ import annotations

from . import Match, name_hint
from .valid_pipeline import reg_widths

NAME = "credit_counter"
_HINT = ("credit", "cred", "tok")


def match(design) -> list[Match]:
    width = reg_widths(design)
    out = []
    for path in design.instances:
        blocks = design.blocks_of(path)
        if any(a["dir"] == "write" for b in blocks for a in b.mem_access):
            continue
        for b in blocks:
            if b.kind != "seq":
                continue
            skip = {b.clock} | {r.signal for r in b.resets}
            for c in b.reg_writes:
                up = [o for o in b.arith if o["op"] == "+" and c in o["reads"]]
                down = [o for o in b.arith if o["op"] == "-" and c in o["reads"]]
                if not (up and down):
                    continue
                events = set(b.cond_reads) | {s for o in up + down for s in o["reads"]}
                events -= skip | {c}
                if len(events) < 2:
                    continue
                cmp = [o.id for o in blocks if o is not b and (
                    c in o.cond_reads
                    or (o.kind == "comb" and not o.arith and {a.signal for a in o.reads} == {c}))]
                if not cmp:
                    continue
                rid = f"{path}.{c}"
                ev = sorted(f"{path}.{s}" for s in events)
                out.append(Match(
                    pattern=NAME, instances=[path], blocks=[b.id] + cmp, signals=[rid] + ev,
                    params={"counter": rid, "width": width.get(rid, 1), "events": ev,
                            "compare": cmp},
                    confidence=0.6 if name_hint(rid, _HINT) else 0.5,
                    evidence=[{"kind": "structural",
                               "ref": f"{c} counts up and down on "
                                      f"{', '.join(sorted(events))}; compared in {cmp[0]}"}]))
    return out
