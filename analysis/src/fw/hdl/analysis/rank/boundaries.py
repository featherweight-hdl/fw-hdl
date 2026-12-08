"""Candidate boundaries and their labels (plan section 5 M4, spec section 5).

A boundary is the group of ports through which one instance drives a sibling (same parent),
or through which the top's own ports reach a child. It is directional: producer -> consumer.
A valid/ready pair across it is recorded as its handshake; the ready port then runs the other
way.

Labels, from fixed rules, first match wins:

- `unknown` if either side is (or holds) a black box;
- `proven` only if a fact for the boundary id is given (a designer's confirmation or a formal
  result); the tool never decides this itself;
- `observed` if a trace of the handshake meets the `traces.handshakes` thresholds
  (`observed`) and showed data held under stall;
- `handshake-shaped` if the producer's handshake is structurally right: data held under stall
  and valid not combinationally dependent on ready;
- `unknown` otherwise.

Connections are followed through the parent's own `assign`s without arithmetic (renames,
slices, concatenations, gates). Not checked: through always blocks or arithmetic in the
parent; inout ports.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field

LABELS = ("proven", "observed", "handshake-shaped", "unknown")
TOP = "."          # the top's own ports as one side of a boundary


@dataclass
class Boundary:
    id: str                          # "<producer>-><consumer>", paths relative to the top
    producer: str                    # instance path, or the top path for its input ports
    consumer: str                    # instance path, or the top path for its output ports
    ports: list[list[str]] = field(default_factory=list)  # [producer port, consumer port]
    width: int = 0                   # bits producer -> consumer
    handshake: dict | None = None    # {side, instance, valid, ready, data, flags}
    black_box: bool = False
    label: str = "unknown"
    kind: str | None = None          # channel when a handshake is found; else set later
    evidence: list[dict] = field(default_factory=list)   # [{kind, ref}]
    kit: dict | None = None          # {kit, channel, role, facts: [{id, stmt, by}]}: a port channel

    def to_dict(self) -> dict:
        return asdict(self)


def _rel(design, path: str) -> str:
    top = next(t for t in design.top if path == t or path.startswith(t + "."))
    return TOP if path == top else path[len(top) + 1:]


def _clock_reset_ports(design, path: str) -> set[str]:
    cr = design.clock_resets.get(design.body_of.get(path, ""))
    if cr is None:
        return set()
    return set(cr.clocks) | {r.signal for r in cr.resets}


def _has_black_box(design, path: str) -> bool:
    inst = design.instances[path]
    return inst.black_box or any(_has_black_box(design, c) for c in inst.children)


def _parent_aliases(design, path: str) -> dict[str, set[str]]:
    """Signal -> signals it is assigned from by the parent's own `assign`s without arithmetic
    (renames, slices, concatenations: `assign dma_req = dma_req_i;`)."""
    out: dict[str, set[str]] = {}
    for b in design.blocks_of(path):
        if b.proc != "assign" or len(b.writes) != 1:
            continue
        if any(a["reads"] for a in b.arith):      # constant index math (`[ch_count-1:0]`) is fine
            continue
        out.setdefault(b.writes[0].signal, set()).update(a.signal for a in b.reads)
    return out


def _sources(alias: dict[str, set[str]], s: str) -> list[str]:
    seen, todo = {s}, [s]
    while todo:
        for x in alias.get(todo.pop(), ()):
            if x not in seen:
                seen.add(x)
                todo.append(x)
    return sorted(seen)


def enumerate_boundaries(design) -> list[Boundary]:
    """Every sibling-to-sibling and top-to-child port group, sorted by id. Unlabelled."""
    groups: dict[tuple[str, str], dict] = {}

    def add(prod, pport, cons, cport, width):
        g = groups.setdefault((prod, cons), {})
        g[(pport, cport)] = width

    for ppath, parent in design.instances.items():
        if not parent.children:
            continue
        skip = _clock_reset_ports(design, ppath)
        drivers: dict[str, list[tuple[str, str]]] = {}     # parent signal -> [(child, port)]
        readers: dict[str, list[tuple[str, str, int]]] = {}
        for c in parent.children:
            child = design.instances[c]
            cskip = _clock_reset_ports(design, c)
            for p in child.ports:
                if p.name in cskip:
                    continue
                for s in child.conns.get(p.name, []):
                    if s in skip:
                        continue
                    if p.dir == "out":
                        drivers.setdefault(s, []).append((c, p.name))
                    elif p.dir == "in":
                        readers.setdefault(s, []).append((c, p.name, p.width))
        if ppath in design.top:
            for p in parent.ports:
                if p.name in skip:
                    continue
                if p.dir == "in":
                    drivers.setdefault(p.name, []).append((ppath, p.name))
                elif p.dir == "out":
                    readers.setdefault(p.name, []).append((ppath, p.name, p.width))
        alias = _parent_aliases(design, ppath)
        for s, rs in readers.items():
            for prod, pport in [d for x in _sources(alias, s) for d in drivers.get(x, [])]:
                for cons, cport, w in rs:
                    if cons != prod:
                        add(prod, pport, cons, cport, w)

    out = []
    for (prod, cons), g in groups.items():
        ports = sorted([list(k) for k in g])
        out.append(Boundary(
            id=f"{_rel(design, prod)}->{_rel(design, cons)}", producer=prod, consumer=cons,
            ports=ports, width=sum(g.values()),
            black_box=any(_has_black_box(design, x) for x in (prod, cons)
                          if x not in design.top)))
    _attach_handshakes(design, out)
    # a reverse group made only of handshake readies belongs to its forward boundary
    readies = {(b.consumer, b.producer, tuple(b.handshake["ready_ports"]))
               for b in out if b.handshake}
    out = [b for b in out
           if not all((b.producer, b.consumer, tuple(pp)) in readies for pp in b.ports)]
    return sorted(out, key=lambda b: b.id)


def _attach_handshakes(design, bounds: list[Boundary]) -> None:
    by_pair = {(b.producer, b.consumer): b for b in bounds}
    for h in sorted(design.handshakes, key=lambda h: (h.side != "producer", h.instance,
                                                       h.valid)):
        for b in bounds:
            if b.handshake is not None:
                continue
            if h.side == "producer" and h.instance == b.producer:
                own, other = 0, b.consumer
            elif h.side == "consumer" and h.instance == b.consumer:
                own, other = 1, b.producer
            else:
                continue
            if not any(pp[own] == h.valid for pp in b.ports):
                continue
            # ready runs the other way across the same pair of instances
            back = by_pair.get((b.consumer, b.producer))
            rp = [pp for pp in back.ports if pp[1 - own] == h.ready] if back else []
            if not rp:
                continue
            b.handshake = {
                "side": h.side, "instance": h.instance, "valid": h.valid, "ready": h.ready,
                "ready_ports": rp[0],            # [consumer port, producer port]
                "data": sorted(h.data),
                "data_held_under_stall": h.data_held_under_stall,
                "valid_depends_on_ready_comb": h.valid_depends_on_ready_comb,
                "ready_depends_on_valid_comb": h.ready_depends_on_valid_comb}
            b.kind = "channel"


def _stats_for(b: Boundary, stats) -> object | None:
    h = b.handshake
    for st in stats or ():
        if st.instance == h["instance"] and st.side == h["side"] \
                and st.valid.rsplit(".", 1)[-1] == h["valid"]:
            return st
    return None


def label_boundaries(bounds: list[Boundary], *, stats=None,
                     facts: dict[str, list] | None = None) -> list[Boundary]:
    """Set `label` and `evidence` on each boundary (in place) and return the list.

    stats: `traces.handshakes.HandshakeStats` for the design's handshakes (optional).
    facts: boundary id -> facts from contracts (designer confirmations, formal results).
    """
    facts = facts or {}
    for b in bounds:
        b.evidence = []
        h = b.handshake
        if h is not None:
            b.evidence.append({"kind": "structural",
                               "ref": f"handshake:{h['instance']}:{h['valid']}/{h['ready']}"})
        if b.kit is not None:
            b.evidence.append({"kind": "kit", "ref": f"protocol:{b.kit['kit']}"})
        if b.black_box:
            b.label = "unknown"
            continue
        fs = facts.get(b.id) or []
        if fs:
            b.label = "proven"
            b.evidence.append({"kind": "formal", "ref": f"contract:{b.id}"})
            continue
        if h is None:
            b.label = "unknown"
            continue
        st = _stats_for(b, stats)
        if st is not None:
            b.evidence.append({"kind": "trace", "ref": f"vcd:{st.valid}"})
        if st is not None and st.observed and st.data_held_under_stall_observed is True:
            b.label = "observed"
        elif h["data_held_under_stall"] is True and h["valid_depends_on_ready_comb"] is not True:
            b.label = "handshake-shaped"
        else:
            b.label = "unknown"
    return bounds


def _kit_facts(kit, ch: str) -> list[dict]:
    """Facts of `kit` on channel `ch`, in the contract form `by: protocol:<kit>#<id>`."""
    return [{"id": f["id"], "stmt": f["stmt"], "by": f"protocol:{kit['kit']}#{f['id']}",
             **({"channels": f["channels"]} if len(f["channels"]) > 1 else {})}
            for f in kit["facts"] if ch in f["channels"]]


def kit_boundaries(design, kits=("axi4", "axi4l", "axi4s", "rv")) -> list[Boundary]:
    """One boundary per kit channel recognized at each top's ports (flat tops too).

    Producer and consumer are both the top: the other side is outside the design. A
    multi-channel kit (axi4, axi4l, axi4s: `inherits` rv) is matched first, the
    fuller kit before the leaner (an AXI4 bus also has every AXI4-Lite field): each bus gives one
    boundary per channel, id `.:<bus>.<ch>`, `kit.bus` naming the bus, and carries the
    base kit's facts plus the kit's facts on that channel (cross-channel facts list
    their `channels`: the group on the bus). The ports of a bus are not matched again.
    Facts have `by: protocol:<kit>#<id>` (report only). Label: structural, as any
    boundary; with no handshake analysis at the ports it stays `unknown`.
    """
    from ..kits import load_kit, match_bus, match_ports

    out = []
    for top in design.top:
        tinst = design.instances[top]
        widths = {p.name: p.width for p in tinst.ports}
        dirs = {p.name: p.dir for p in tinst.ports}
        ports = [(p.name, {"in": "input", "out": "output"}.get(p.dir, p.dir)) for p in tinst.ports]
        taken: set[str] = set()

        def add(bid, c, kinfo):
            fpins = [x for x in [c.valid, *c.payload] if dirs[x] == dirs[c.valid]]
            out.append(Boundary(
                id=f"{_rel(design, top)}:{bid}", producer=top, consumer=top,
                ports=[[x, x] for x in c.pins()], width=sum(widths[x] for x in fpins),
                handshake={"side": "port", "instance": _rel(design, top),
                           "valid": c.valid, "ready": c.ready, "ready_ports": [c.ready] if c.ready else [],
                           "data": sorted(c.payload), "data_held_under_stall": None,
                           "valid_depends_on_ready_comb": None,
                           "ready_depends_on_valid_comb": None},
                kind="channel", kit={**kinfo, "role": c.role, "dir": dirs[c.valid], "variant": c.variant}))

        for kname in kits:
            kit = load_kit(kname)
            left = [p for p in ports if p[0] not in taken]
            if kit.get("inherits"):
                base = load_kit(kit["inherits"][0])
                buses, _, _ = match_bus(left, kit, base)
                for bus in buses:
                    for ch, c in bus.channels.items():
                        add(f"{bus.name}.{ch}", c,
                            {"kit": kit["kit"], "bus": bus.name, "channel": ch,
                             "facts": _kit_facts(base, "") + _kit_facts(kit, ch)})
                        taken |= set(c.pins())
                continue
            chans, _ = match_ports(left, kit)
            for c in chans:
                add(c.name, c, {"kit": kit["kit"], "channel": c.name,
                                "facts": _kit_facts(kit, "")})
                taken |= set(c.pins())
    return sorted(out, key=lambda b: b.id)


def kit_port_names(design, kits=("axi4", "axi4l", "axi4s", "rv")) -> set[str]:
    """Top port names that belong to a recognized kit channel."""
    return {p for b in kit_boundaries(design, kits) for p, _ in b.ports}


def boundaries(design, *, stats=None, facts=None) -> list[Boundary]:
    """Enumerate and label in one call (port channels from kits included)."""
    return label_boundaries(enumerate_boundaries(design) + kit_boundaries(design),
                            stats=stats, facts=facts)
