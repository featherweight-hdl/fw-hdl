"""Attribute timing paths to RTL (plan section 5 M2c; outline 2d).

Each `StaPath` endpoint is resolved to an RTL storage element or a top-level port:

1. A mapped cell named in the flop/latch map (`regs.load_regs`): `_10881_` -> `u2.state[6]`
   -> model signal id `<top>.u2.state`.
2. A top-level port (`rst_i`): `<top>.rst_i`.
3. A cell that kept its hierarchical name (yosys flatten without renaming, escaped
   `\\u0.u1.x_reg[3]`): strip `\\`, `[n]`, `_reg` and `$...` suffixes and match the register;
   failing that, the longest prefix that is an instance path gives the scope only.

Model signal ids are `<instance path>.<signal>`, with the top's name as the first element;
netlist names have no top prefix. Blocks are stored per analyzed body (`Design.body_of`), so
the block ids of an instance that shares another's body name that body's blocks.

`attributed.module_inst` is the deepest instance that holds both endpoints (the common
prefix of their scopes). `always_block_ids` are the blocks that write the start and end
storage, then those that write intermediate nets that kept an RTL name (`u2.state[6]`);
`_NNNNN_` nets carry no name. `hier_pins` lists those RTL-named nets as model signal ids.
`structure_ids` are the structures (M3 pattern matches; passed in as id -> signal ids) whose
signals the path touches.

Tolerant: every path is kept. When an endpoint cannot be resolved to a register or port
(retiming, duplication `x_reg_dup`, `$abc$` names), `attributed` is null and
`unattributed_reason` says why; an endpoint that only resolved to an instance (kind `scope`)
still records that instance on the `Attribution` as a hint.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Iterable, Mapping

from .regs import RegBit
from .sta import StaPath, StaReport

_YOSYS_NET = re.compile(r"^_\d+_$")
_BIT = re.compile(r"\[\d+\]$")
_DOLLAR = re.compile(r"\$.*$")


@dataclass
class Endpoint:
    name: str                   # netlist instance or port name
    kind: str                   # reg | latch | port | scope | unknown
    signal: str | None = None   # model signal id (`wb_dma_top.u2.state`)
    scope: str | None = None    # model instance path that holds it
    bit: int | None = None


@dataclass
class Attribution:
    path_id: str
    start: Endpoint
    end: Endpoint
    module_inst: str | None = None
    always_block_ids: list[str] = field(default_factory=list)
    structure_ids: list[str] = field(default_factory=list)
    hier_nets: list[str] = field(default_factory=list)
    reason: str | None = None

    @property
    def attributed(self) -> dict | None:
        if self.module_inst is None:
            return None
        return {"module_inst": self.module_inst, "always_block_ids": list(self.always_block_ids),
                "structure_ids": list(self.structure_ids)}


class Attributor:
    """Index of a design model for resolving netlist names."""

    def __init__(self, design, regs: Mapping[str, RegBit],
                 structures: Mapping[str, Iterable[str]] | None = None):
        self.design = design
        self.regs = regs
        self.top = design.top[0]
        self.ports = {p.name for p in design.instances[self.top].ports}
        # model signal id -> [(block id, kind)] for every block that writes it
        self.writers: dict[str, list[tuple[str, str]]] = {}
        for path, inst in design.instances.items():
            if inst.black_box:
                continue
            for b in design.blocks_of(path):
                for s in {a.signal for a in b.writes} | set(b.reg_writes) | set(b.latch_writes):
                    self.writers.setdefault(f"{path}.{s}", []).append((b.id, b.kind))
        self.structures: dict[str, set[str]] = {k: set(v) for k, v in (structures or {}).items()}

    # -- names -------------------------------------------------------------------------
    def _sig(self, rtl: str) -> str:
        """Netlist hierarchical name (no top) -> model signal id."""
        return f"{self.top}.{rtl}" if rtl else self.top

    def _scope_of(self, sig: str) -> str:
        """Deepest instance path that is a prefix of `sig`."""
        parts = sig.split(".")
        for n in range(len(parts) - 1, 0, -1):
            p = ".".join(parts[:n])
            if p in self.design.instances:
                return p
        return self.top

    def net_signal(self, net: str) -> str | None:
        """RTL-named net (`u2.state[6]`) -> model signal id, or None for `_NNNNN_`/unknown."""
        if _YOSYS_NET.match(net) or net.startswith("$"):
            return None
        sig = self._sig(_BIT.sub("", net.lstrip("\\")))
        return sig if sig in self.writers or sig.rpartition(".")[2] in self.ports else None

    def endpoint(self, name: str) -> Endpoint:
        rb = self.regs.get(name)
        if rb is not None:
            sig = self._sig(rb.register)
            kind = "latch" if any(k == "latch" for _, k in self.writers.get(sig, [])) else "reg"
            if sig not in self.writers:
                return Endpoint(name, "scope", None, self._scope_of(sig), rb.bit)
            return Endpoint(name, kind, sig, self._scope_of(sig), rb.bit)
        port = _BIT.sub("", name)
        if "/" not in name and port in self.ports:
            m = _BIT.search(name)
            return Endpoint(name, "port", self._sig(port), self.top,
                            int(m.group(0)[1:-1]) if m else None)
        raw = name.lstrip("\\")
        if "." in raw and not raw.startswith("$"):
            m = _BIT.search(raw)
            base = _BIT.sub("", _DOLLAR.sub("", raw))
            for cand in (base, re.sub(r"_reg$", "", base)):
                sig = self._sig(cand)
                if sig in self.writers:
                    return Endpoint(name, "reg", sig, self._scope_of(sig),
                                    int(m.group(0)[1:-1]) if m else None)
            scope = self._scope_of(self._sig(base))
            if scope != self.top or base.split(".")[0] in self.design.instances[self.top].children:
                return Endpoint(name, "scope", None, scope)
        return Endpoint(name, "unknown")

    # -- paths -------------------------------------------------------------------------
    def attribute(self, p: StaPath) -> Attribution:
        s, e = self.endpoint(p.start_inst), self.endpoint(p.end_inst)
        a = Attribution(p.id, s, e)
        bad = [x for x in (s, e) if x.kind in ("unknown", "scope")]
        if bad:
            a.reason = "; ".join(
                f"{'start' if x is s else 'end'}point {x.name}: "
                + ("no RTL name" if x.kind == "unknown" else f"no RTL register in {x.scope}")
                for x in bad)
            return a
        sa, sb = s.scope.split("."), e.scope.split(".")
        n = 0
        while n < min(len(sa), len(sb)) and sa[n] == sb[n]:
            n += 1
        a.module_inst = ".".join(sa[:n]) or self.top
        blocks: list[str] = []

        def add(sig, kinds=None):
            for bid, k in self.writers.get(sig, []):
                if (kinds is None or k in kinds) and bid not in blocks:
                    blocks.append(bid)
        for x in (s, e):
            if x.signal is not None and x.kind in ("reg", "latch"):
                add(x.signal, {"seq", "latch"})
        for net in p.nets:
            sig = self.net_signal(net)
            if sig is not None and sig not in a.hier_nets:
                a.hier_nets.append(sig)
        for sig in a.hier_nets:
            add(sig)
        a.always_block_ids = blocks
        touched = {x.signal for x in (s, e) if x.signal} | set(a.hier_nets)
        a.structure_ids = sorted(k for k, sigs in self.structures.items() if sigs & touched)
        return a


def attribute_paths(sta: StaReport | Iterable[StaPath], design, regs: Mapping[str, RegBit],
                    structures: Mapping[str, Iterable[str]] | None = None) -> list[Attribution]:
    """One `Attribution` per path, in report order."""
    paths = sta.paths if isinstance(sta, StaReport) else list(sta)
    at = Attributor(design, regs, structures)
    return [at.attribute(p) for p in paths]


def apply(records: list[dict], attributions: list[Attribution]) -> list[dict]:
    """Fill PathRecords (from `StaPath.to_record`) in place by id."""
    by_id = {a.path_id: a for a in attributions}
    for r in records:
        a = by_id.get(r["id"])
        if a is None:
            continue
        r["attributed"] = a.attributed
        r["hier_pins"] = list(a.hier_nets)
        if a.attributed is None:
            r["unattributed_reason"] = a.reason
        else:
            r.pop("unattributed_reason", None)
    return records
