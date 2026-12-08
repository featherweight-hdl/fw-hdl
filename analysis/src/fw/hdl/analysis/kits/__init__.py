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
