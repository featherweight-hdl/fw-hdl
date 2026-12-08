"""`arbiter`: a grant register chosen from >= 2 request bits (plan section 5, M3).

Structural test: a register R (the grant) whose next value is decided, in R's seq block or
the comb blocks of the same instance that feed its D input, by branch conditions on >= 2
distinct constant bits of one request vector V (a priority chain `if (req[0]) .. else if
(req[1]) ..` or `?:`). R must hold its value (R is in its own fan-in), and its width must fit
the request count: encoded (>= ceil(log2 N)) up to one-hot (N). A grant that does not hold
is still matched when it is a registered priority encoder: every assignment a constant and
R strictly narrower than N. Pure comb priority encoders without a grant register are not
matched.

Params: `requests` (N), `width` (R bits), `request_vector`, `kind` (`round_robin` when R also
steers its own next value through a condition, else `priority`). Sibling instances of one
module under one parent are folded into one match (`count`). Confidence 0.6, +0.1
round-robin, +0.1 V is an input port, +0.1 grant/request name hint.
"""
from __future__ import annotations

from . import Match, name_hint

NAME = "arbiter"
MIN_REQUESTS = 2
_HINTS = ("gnt", "grant", "arb", "req", "sel", "state")


def _reg_width(blocks, reg_rel: str) -> int | None:
    lo = hi = None
    for b in blocks:
        for a in b.writes:
            if a.signal == reg_rel and a.lo is not None and a.hi is not None:
                lo = a.lo if lo is None else min(lo, a.lo)
                hi = a.hi if hi is None else max(hi, a.hi)
    return None if lo is None else hi - lo + 1


def _decision_blocks(design, path: str, seq_block, reg_rel: str) -> list:
    """`seq_block` plus the comb blocks of `path` that feed its non-reset reads."""
    comb: dict[str, list] = {}
    for b in design.blocks_of(path):
        if b.kind != "seq":
            for a in b.writes:
                comb.setdefault(a.signal, []).append(b)
    resets = {r.signal for r in seq_block.resets}
    out, seen = [seq_block], {seq_block.id}
    todo = [a.signal for a in seq_block.reads if a.signal not in resets]
    while todo:
        s = todo.pop()
        for b in comb.get(s, []):
            if b.id in seen:
                continue
            seen.add(b.id)
            out.append(b)
            todo.extend(a.signal for a in b.reads)
    return out


def _find(design) -> list[dict]:
    """One record per grant register (before folding siblings)."""
    found = []
    for path, inst in design.instances.items():
        if inst.black_box:
            continue
        in_ports = {p.name for p in inst.ports if p.dir == "in"}
        for sb in design.blocks_of(path):
            if sb.kind != "seq":
                continue
            resets = {r.signal for r in sb.resets}
            for reg in sb.reg_writes:
                rid = f"{path}.{reg}"
                cone = design.cones.get(rid)
                if cone is None:
                    continue
                # a grant that does not hold its value must be a registered encoder: every
                # assignment a constant (no data read), checked against the width below
                holds = rid in cone.leaves
                if not holds and (reg not in sb.reg_data_reads
                                  or set(sb.reg_data_reads[reg]) - resets):
                    continue
                blocks = _decision_blocks(design, path, sb, reg)
                bits: dict[str, set] = {}
                steer = False
                for b in blocks:
                    for sig, idx in b.cond_reads.items():
                        if sig in resets or sig == reg:
                            continue
                        bits.setdefault(sig, set()).update(idx)
                    # R (or the comb copy fed by it) steers its own next value
                    if reg in b.cond_reads:
                        steer = True
                if not bits:
                    continue
                vec, idx = max(bits.items(), key=lambda kv: (len(kv[1]), kv[0]))
                n = len(idx)
                if n < MIN_REQUESTS:
                    continue
                width = _reg_width([sb], reg)
                if width is None or width > n or (1 << width) < n:
                    continue
                if not holds and width >= n:
                    continue                    # a constant decode, not an encoder
                found.append({"path": path, "module": inst.module, "rid": rid,
                              "vec": vec, "n": n, "width": width, "steer": steer,
                              "port": vec in in_ports,
                              "blocks": sorted(b.id for b in blocks), "src": sb.src})
    return found


def match(design) -> list[Match]:
    parent_of = {c: p for p, i in design.instances.items() for c in i.children}
    groups: dict[tuple, list[dict]] = {}
    for f in _find(design):
        key = (parent_of.get(f["path"]), f["module"], f["rid"][len(f["path"]):])
        groups.setdefault(key, []).append(f)
    out: list[Match] = []
    for _key, fs in groups.items():
        f = fs[0]
        conf = 0.6 + (0.1 if f["steer"] else 0.0) + (0.1 if f["port"] else 0.0) \
            + (0.1 if name_hint(f["rid"], _HINTS) or name_hint(f["vec"], _HINTS) else 0.0)
        ev = [{"kind": "structural",
               "ref": f"{f['rid']} ({f['width']} bits) is chosen by conditions on "
                      f"{f['n']} bits of {f['vec']}"
                      + (" and on itself (rotating)" if f["steer"] else "")}]
        if f["src"] is not None:
            ev.append({"kind": "structural", "ref": f"{f['src'].file}:{f['src'].line}"})
        if len(fs) > 1:
            ev.append({"kind": "structural",
                       "ref": f"{len(fs)} sibling instances of {f['module']}"})
        out.append(Match(
            pattern=NAME, instances=[x["path"] for x in fs],
            blocks=sorted({b for x in fs for b in x["blocks"]}),
            signals=[x["rid"] for x in fs],
            params={"requests": f["n"], "width": f["width"],
                    "request_vector": f"{f['path']}.{f['vec']}",
                    "kind": "round_robin" if f["steer"] else "priority",
                    "module": f["module"], "count": len(fs)},
            confidence=round(min(conf, 0.95), 2), evidence=ev))
    return out
