"""Protocol kits: descriptors (`<kit>.kit.json`) and port recognition.

A descriptor (schemas/kit.schema.json, draft) says what the analysis knows
about one protocol: channels, pin-name templates and facts. `rv.kit.json`, the
generic valid/ready kit, is hand-written; it is to be derived later from fw-hdl
std `fw_rv_*` (a hand-written descriptor has no `source`).

`match_ports` groups a module's ports into channels of a valid/ready kit by
name. It reports what it cannot place as partial matches and does not guess.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path
from typing import Any, Iterable

from ..schemas import validate

_SUFFIX = ".kit.json"


def list_kits() -> list[str]:
    """Names of the shipped kits."""
    return sorted(
        f.name[: -len(_SUFFIX)]
        for f in resources.files(__name__).iterdir()
        if f.name.endswith(_SUFFIX)
    )


def load_kit(name_or_path: str | Path) -> dict[str, Any]:
    """Load a shipped kit by name, or a descriptor file; validate it."""
    p = Path(name_or_path)
    if p.suffix == ".json" or p.exists():
        kit = json.loads(p.read_text())
    else:
        kit = json.loads(resources.files(__name__).joinpath(str(name_or_path) + _SUFFIX).read_text())
    validate("kit", kit)
    return kit


@dataclass
class KitChannel:
    """A channel recognized at a module's ports."""

    kit: str
    prefix: str           # the pin-name prefix, e.g. 's_axis_desc_'
    valid: str
    ready: str | None     # None: valid-only variant, the receiver is always ready
    payload: list[str] = field(default_factory=list)
    role: str = ""        # the module's kit role: kit roles[0] if it drives valid

    @property
    def variant(self) -> str:
        return "rv" if self.ready else "valid_only"

    @property
    def name(self) -> str:
        return self.prefix.rstrip("_")

    def pins(self) -> list[str]:
        return [self.valid, *([self.ready] if self.ready else []), *self.payload]


@dataclass
class PartialMatch:
    """Ports that look like a channel but don't make one."""

    kit: str
    prefix: str
    pins: list[str]
    reason: str


def _port(p: Any) -> tuple[str, str]:
    """(name, direction) of a port given as an object or a (name, dir) tuple."""
    if isinstance(p, (tuple, list)):
        return str(p[0]), str(p[1])
    return p.name, getattr(p, "direction", getattr(p, "dir", ""))


def _templates(kit: dict[str, Any], hs: str) -> list[tuple[str, str]]:
    """(head, tail) around the instance prefix for handshake pin `hs`.

    For pin_fmt '{ch}_{field}' and a channel '' this is ('', '_valid'): a pin
    '<p>_valid' names prefix '<p>'.
    """
    out = []
    for ch in kit["channels"]:
        if ch["handshake"] != "rv":
            continue
        for fmt in kit["pin_fmt"]:
            out.append(("", fmt.replace("{ch}", ch["name"]).replace("{field}", hs).lower()))
    # longest tail first, so '_valid' wins over 'valid'
    return sorted(set(out), key=lambda t: -len(t[1]))


def match_ports(ports: Iterable[Any], kit: dict[str, Any]) -> tuple[list[KitChannel], list[PartialMatch]]:
    """Group ports into channels of valid/ready kit `kit` (generic: channel '').

    A channel is a valid pin and a ready pin with the same prefix and opposite
    directions; its payload is every other port that starts with the prefix and
    is not claimed by a longer prefix. A valid without a ready is a channel of the
    valid-only variant (`ready` None: the receiver is always ready). A ready
    without a valid, or a pair in the same direction, is a partial match.
    """
    plist = [_port(p) for p in ports]
    dirs = {n: d for n, d in plist}
    lower = {n.lower(): n for n, _ in plist}

    def find(hs: str) -> dict[str, str]:
        """prefix (as written, with any separator) -> pin, for handshake `hs`."""
        found: dict[str, str] = {}
        for low, name in lower.items():
            for _, tail in _templates(kit, hs):
                if low.endswith(tail) and len(low) > len(tail):
                    found.setdefault(name[: len(name) - len(tail) + len(tail) - len(hs)], name)
                    break
        return found

    valids, readys = find("valid"), find("ready")
    channels: list[KitChannel] = []
    partial: list[PartialMatch] = []
    roles = kit["roles"]
    for pfx, v in sorted(valids.items()):
        r = readys.get(pfx)
        if r is None:
            if dirs[v] in ("input", "output"):
                role = roles[0] if dirs[v] == "output" else roles[1 % len(roles)]
                channels.append(KitChannel(kit["kit"], pfx, v, None, role=role))
            else:
                partial.append(PartialMatch(kit["kit"], pfx, [v], f"valid without ready, {dirs[v]}"))
            continue
        dv, dr = dirs[v], dirs[r]
        if dv == dr or "inout" in (dv, dr):
            partial.append(PartialMatch(kit["kit"], pfx, [v, r], f"valid and ready both {dv}"))
            continue
        role = roles[0] if dv == "output" else roles[1 % len(roles)]
        channels.append(KitChannel(kit["kit"], pfx, v, r, role=role))
    for pfx, r in sorted(readys.items()):
        if pfx not in valids:
            partial.append(PartialMatch(kit["kit"], pfx, [r], "ready without valid"))

    # payload: longest matching prefix wins; channel and partial prefixes both claim
    hs_pins = {p for c in channels for p in (c.valid, c.ready) if p} | {p for m in partial for p in m.pins}
    claim = sorted([(c.prefix, c) for c in channels] + [(m.prefix, m) for m in partial],
                   key=lambda t: -len(t[0]))
    for name, _ in plist:
        if name in hs_pins:
            continue
        for pfx, owner in claim:
            if pfx and name.lower().startswith(pfx.lower()):
                (owner.payload if isinstance(owner, KitChannel) else owner.pins).append(name)
                break
    return channels, partial


@dataclass
class KitBus:
    """A bus of a multi-channel kit (axi4, axi4l, axi4s) recognized at a module's ports."""

    kit: str
    prefix: str                     # the bus prefix, e.g. 's00_axi_'
    role: str                       # the module's kit role on the bus (kit roles[0]: drives fwd valid)
    channels: dict[str, KitChannel] = field(default_factory=dict)   # kit channel name -> channel
    absent: list[str] = field(default_factory=list)                 # optional fields absent, 'aw.qos'

    @property
    def name(self) -> str:
        return self.prefix.rstrip("_")


def _groups(kit: dict[str, Any]) -> list[list[str]]:
    """Channel sets a bus may have alone: the write group (aw w b) and the read group (ar r).

    Grouped by the facts that tie channels together; a kit with no such facts is one group
    per channel (axi4s: t).
    """
    names = [c["name"] for c in kit["channels"]]
    parent = {n: n for n in names}

    def root(n):
        while parent[n] != n:
            n = parent[n]
        return n
    for f in kit["facts"]:
        chs = [c for c in f["channels"] if c in parent]
        # a fact over both groups (axi4 exokay_excl, axi4l no_exokay) does not merge
        # them: it binds each response
        if {"aw", "ar"} <= set(chs) or {"b", "r"} <= set(chs):
            continue
        for c in chs[1:]:
            parent[root(c)] = root(chs[0])
    out: dict[str, list[str]] = {}
    for n in names:
        out.setdefault(root(n), []).append(n)
    return list(out.values())


def match_bus(ports: Iterable[Any], kit: dict[str, Any],
              base: dict[str, Any] | None = None) -> tuple[list[KitBus], list[KitChannel], list[PartialMatch]]:
    """Group ports into buses of multi-channel kit `kit` (e.g. axi4).

    Channels are found by the base kit (`kit["inherits"][0]`, rv): a channel with
    prefix '<bus><ch>' is kit channel `ch` of bus '<bus>'. A bus is recognized when
    it has every channel of at least one group (write: aw w b; read: ar r), each with
    the directions the kit gives (rev opposite to fwd) and every required field;
    optional fields may be absent (listed in `absent`). A kit channel with no required
    field (axi4s t) takes a channel only when every payload pin is one of its fields;
    others may carry extra pins (axi_vfifo's 'm_axi_rst' sits on 'm_axi_r'). The bus
    prefix must end in '_' (so 'outvalid' is not axi4s bus 'ou'). Returns the buses, the base
    channels left over (unchanged), and the base kit's partial matches.
    """
    base = base if base is not None else load_kit(kit["inherits"][0])
    chans, partial = match_ports(ports, base)
    plist = [_port(p) for p in ports]
    dirs = {n: d for n, d in plist}
    kch = {c["name"]: c for c in kit["channels"]}
    fmt = kit["pin_fmt"][0]

    def pin(pfx: str, ch: str, fld: str) -> str:
        return (pfx + fmt.replace("{ch}", ch).replace("{field}", fld)).lower()

    # candidate buses: prefix -> {kit channel: base channel}
    cand: dict[str, dict[str, KitChannel]] = {}
    for c in chans:
        for ch in kch:
            if c.prefix.lower().endswith(ch) and len(c.prefix) > len(ch) \
                    and c.prefix[len(c.prefix) - len(ch) - 1] == "_":
                cand.setdefault(c.prefix[: len(c.prefix) - len(ch)], {})[ch] = c
    buses: list[KitBus] = []
    used: set[int] = set()
    for pfx, found in sorted(cand.items()):
        fwd_dir = {c.valid: dirs[c.valid] for n, c in found.items() if kch[n]["dir"] == "fwd"}
        if len(set(fwd_dir.values())) != 1:
            continue
        mdir = next(iter(fwd_dir.values()))          # 'output': the module is the manager
        absent: list[str] = []
        ok: dict[str, KitChannel] = {}
        for n, c in found.items():
            want = mdir if kch[n]["dir"] == "fwd" else ("input" if mdir == "output" else "output")
            if dirs[c.valid] != want:
                continue
            have = {p.lower() for p in c.payload}
            flds = kch[n]["fields"] or []
            if any(pin(pfx, n, f["name"]) not in have for f in flds if "opt" not in f):
                continue
            if all("opt" in f for f in flds) and have - {pin(pfx, n, f["name"]) for f in flds}:
                continue
            absent += [f"{n}.{f['name']}" for f in flds if "opt" in f and pin(pfx, n, f["name"]) not in have]
            ok[n] = c
        groups = [g for g in _groups(kit) if all(n in ok for n in g)]
        if not groups:
            continue
        keep = [n for g in groups for n in g]
        role = kit["roles"][0] if mdir == "output" else kit["roles"][1 % len(kit["roles"])]
        bus = KitBus(kit["kit"], pfx, role, {n: ok[n] for n in kch if n in keep},
                     sorted(a for a in absent if a.split(".")[0] in keep))
        for n, c in bus.channels.items():
            c.kit, c.role = kit["kit"], role
            used.add(id(c))
        buses.append(bus)
    return buses, [c for c in chans if id(c) not in used], partial


DEFAULT_KITS = ("axi4", "axi4l", "axi4s", "rv")


def match_kits(ports: Iterable[Any], kits: Iterable[str] = DEFAULT_KITS
               ) -> list[tuple[KitChannel, dict[str, Any], dict[str, Any]]]:
    """Every kit channel at a module's ports: `(channel, kit, info)` per channel.

    Kits are tried in order (the fuller multi-channel kit first; its pins are not
    matched again). `info` is `{kit, bus, channel}` for a bus channel, `{kit, channel}`
    for a single channel; for a bus channel the facts' kit is the bus kit and its base.
    """
    io = {"in": "input", "out": "output"}
    plist = [(n, io.get(d, d)) for n, d in map(_port, ports)]
    taken: set[str] = set()
    out: list[tuple[KitChannel, dict[str, Any], dict[str, Any]]] = []
    for kname in kits:
        kit = load_kit(kname)
        left = [p for p in plist if p[0] not in taken]
        if kit.get("inherits"):
            buses, _, _ = match_bus(left, kit, load_kit(kit["inherits"][0]))
            for bus in buses:
                for ch, c in bus.channels.items():
                    out.append((c, kit, {"kit": kit["kit"], "bus": bus.name, "channel": ch}))
                    taken |= set(c.pins())
            continue
        chans, _ = match_ports(left, kit)
        for c in chans:
            out.append((c, kit, {"kit": kit["kit"], "channel": c.name}))
            taken |= set(c.pins())
    return out
