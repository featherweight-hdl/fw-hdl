"""Instance tree of the design model (plan section 5, M1 "Design model").

Plain dataclasses, JSON round-trippable through `to_dict` / `from_dict`.
An instance's id is its hierarchical path (e.g. `wb_dma_top.u0.u1`), which is
stable across runs for the same sources and parameters.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Iterable

# Member kinds that a module with "no body" may still contain.
_PORT_ONLY_KINDS = {"Port", "MultiPort", "InterfacePort", "Parameter", "TypeParameter",
                    "Net", "Variable", "TransparentMember", "EmptyMember"}


@dataclass
class Src:
    file: str
    line: int


@dataclass
class Port:
    name: str
    dir: str        # in | out | inout | ref
    width: int


@dataclass
class Instance:
    path: str                       # id: hierarchical path
    module: str                     # definition name
    params: dict[str, str] = field(default_factory=dict)       # resolved, non-local
    localparams: dict[str, str] = field(default_factory=dict)
    ports: list[Port] = field(default_factory=list)
    children: list[str] = field(default_factory=list)          # child paths, source order
    black_box: bool = False
    src: Src | None = None          # instantiation site
    module_src: Src | None = None   # module definition
    # port -> signals of the connected expression in the parent, relative to the parent
    # instance path (read for inputs, assigned for outputs). Top instances: empty.
    conns: dict[str, list[str]] = field(default_factory=dict)


@dataclass
class Design:
    top: list[str]
    instances: dict[str, Instance] = field(default_factory=dict)  # by path
    diagnostics: list[str] = field(default_factory=list)
    # Filled by build_design (model/blocks.py). Blocks are stored once per analyzed
    # body; body_of maps every instance path to the path its blocks are stored under.
    body_of: dict[str, str] = field(default_factory=dict)
    blocks: list = field(default_factory=list)                 # [Block]
    signals: dict[str, dict[str, str]] = field(default_factory=dict)  # body -> sig -> kind
    clock_resets: dict = field(default_factory=dict)           # body -> ClockReset
    cones: dict = field(default_factory=dict)                  # register id -> Cone
    handshakes: list = field(default_factory=list)             # [Handshake]
    memories: dict = field(default_factory=dict)               # memory id -> Memory

    def to_dict(self) -> dict:
        return {"top": list(self.top),
                "instances": [asdict(i) for i in self.instances.values()],
                "diagnostics": list(self.diagnostics),
                "body_of": dict(self.body_of),
                "blocks": [asdict(b) for b in self.blocks],
                "signals": {k: dict(v) for k, v in self.signals.items()},
                "clock_resets": {k: asdict(v) for k, v in self.clock_resets.items()},
                "cones": {k: asdict(v) for k, v in self.cones.items()},
                "handshakes": [asdict(h) for h in self.handshakes],
                "memories": {k: asdict(v) for k, v in self.memories.items()}}

    def blocks_of(self, path: str) -> list:
        body = self.body_of.get(path, path)
        return [b for b in self.blocks if b.instance == body]

    def wire_exprs(self, path: str) -> dict:
        """1-bit comb signal -> boolean tree, from assigns (`Block.expr`) and comb always
        blocks (`Block.exprs`), relative to the instance. Also a 1-bit register `r1` loaded
        every non-reset cycle from a wire `w` (`Block.loads`) whose leaves are all loaded,
        in the same block, into registers: `r1` is `w` with each leaf replaced by its
        register (e.g. `ready_reg <= !valid_next`, `valid_reg <= valid_next` gives
        `ready_reg = !valid_reg`). It holds from the first cycle after a non-reset cycle."""
        out: dict = {}
        blocks = self.blocks_of(path)
        for b in blocks:
            if b.proc == "assign" and b.expr is not None:
                out[b.writes[0].signal] = b.expr
            elif b.kind == "comb":
                out.update(b.exprs)
        for b in blocks:
            reg_of = {x: r for r, x in sorted(b.loads.items())}

            def sub(t, r):
                if isinstance(t, str):
                    x = reg_of.get(t)
                    return None if x == r else x
                if isinstance(t, list):
                    args = [sub(x, r) for x in t[1:]]
                    return None if None in args else [t[0], *args]
                return t

            for r, w in sorted(b.loads.items()):
                if r not in out and w in out:
                    t = sub(out[w], r)
                    if t is not None:
                        out[r] = t
        return out

    @classmethod
    def from_dict(cls, d: dict) -> "Design":
        insts = {}
        for i in d.get("instances", []):
            i = dict(i)
            i["ports"] = [Port(**p) for p in i.get("ports", [])]
            for k in ("src", "module_src"):
                if i.get(k) is not None:
                    i[k] = Src(**i[k])
            inst = Instance(**i)
            insts[inst.path] = inst
        from .blocks import Access, Block, ClockReset, Reset
        from .cones import Cone
        from .handshakes import Handshake
        from .memories import Memory

        def blk(b):
            b = dict(b)
            b["writes"] = [Access(**a) for a in b.get("writes", [])]
            b["reads"] = [Access(**a) for a in b.get("reads", [])]
            b["resets"] = [Reset(**r) for r in b.get("resets", [])]
            if b.get("src") is not None:
                b["src"] = Src(**b["src"])
            return Block(**b)

        def cr(c):
            return ClockReset(c["instance"], list(c.get("clocks", [])),
                              [Reset(**r) for r in c.get("resets", [])])
        return cls(top=list(d["top"]), instances=insts,
                   diagnostics=list(d.get("diagnostics", [])),
                   body_of=dict(d.get("body_of", {})),
                   blocks=[blk(b) for b in d.get("blocks", [])],
                   signals={k: dict(v) for k, v in d.get("signals", {}).items()},
                   clock_resets={k: cr(v) for k, v in d.get("clock_resets", {}).items()},
                   cones={k: Cone(**v) for k, v in d.get("cones", {}).items()},
                   handshakes=[Handshake(**h) for h in d.get("handshakes", [])],
                   memories={k: Memory.from_dict(v)
                             for k, v in d.get("memories", {}).items()})

    def black_boxes(self) -> dict[str, dict]:
        """Per black-box module: its instances and port directions/widths."""
        out: dict[str, dict] = {}
        for i in self.instances.values():
            if not i.black_box:
                continue
            e = out.setdefault(i.module, {"instances": [], "ports": [asdict(p) for p in i.ports]})
            e["instances"].append(i.path)
        return dict(sorted(out.items()))

    def modules(self) -> dict[str, int]:
        """Instance count per module name."""
        out: dict[str, int] = {}
        for i in self.instances.values():
            out[i.module] = out.get(i.module, 0) + 1
        return dict(sorted(out.items()))


_DIR = {"In": "in", "Out": "out", "InOut": "inout", "Ref": "ref"}


def _param_value(p) -> str:
    if p.kind.name == "TypeParameter":
        return str(p.targetType.type)
    return str(p.value)


def _child_instances(scope) -> Iterable:
    """Instances directly below `scope`, looking through generate blocks and arrays."""
    for m in scope:
        k = m.kind.name
        if k == "Instance":
            yield m
        elif k == "GenerateBlock":
            if not m.isUninstantiated:
                yield from _child_instances(m)
        elif k in ("GenerateBlockArray", "InstanceArray"):
            yield from _child_instances(m)


def _conn_signals(e, parent: str) -> list[str]:
    if e is None:
        return []
    if e.kind.name == "Assignment":      # output port: parent side is the left-hand side
        e = e.left
    out: list[str] = []

    def cb(x):
        if getattr(x, "kind", None) is not None and \
                x.kind.name in ("NamedValue", "HierarchicalValue"):
            p = str(x.symbol.hierarchicalPath)
            p = p[len(parent) + 1:] if p.startswith(parent + ".") else p
            if p not in out:
                out.append(p)
    e.visit(cb)
    return out


def _is_black_box(body) -> bool:
    port_names = {p.name for p in body.portList}
    for m in body:
        k = m.kind.name
        if k not in _PORT_ONLY_KINDS:
            return False
        if k in ("Net", "Variable") and m.name not in port_names:
            return False
    return True


def build_instances(loaded, black_box: Iterable[str] = ()) -> Design:
    """Build the instance tree from a `frontend.load.Loaded`.

    black_box: module names to treat as black boxes even if they have a body
    (their children are not descended into).
    """
    forced = set(black_box)
    design = Design(top=[t.name for t in loaded.top_instances()],
                    diagnostics=list(loaded.warnings))

    def src(loc) -> Src:
        return Src(loaded.file_of(loc), loaded.line_of(loc))

    def add(sym, parent: str | None = None) -> str:
        body = sym.body
        path = str(sym.hierarchicalPath)
        params, local = {}, {}
        for p in body.parameters:
            (local if p.isLocalParam else params)[p.name] = _param_value(p)
        bb = body.definition.name in forced or _is_black_box(body)
        inst = Instance(
            path=path, module=body.definition.name, params=params, localparams=local,
            ports=[Port(p.name, _DIR.get(p.direction.name, p.direction.name.lower()),
                        int(p.type.bitWidth)) for p in body.portList],
            black_box=bb, src=src(sym.location), module_src=src(body.definition.location))
        if parent is not None:
            inst.conns = {pc.port.name: _conn_signals(pc.expression, parent)
                          for pc in sym.portConnections}
        design.instances[path] = inst
        if not bb:
            inst.children = [add(c, path) for c in _child_instances(body)]
        return path

    for t in loaded.top_instances():
        add(t)
    return design
