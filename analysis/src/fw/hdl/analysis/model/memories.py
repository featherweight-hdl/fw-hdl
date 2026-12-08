"""Memories of the design model (plan section 5, M1 "Memory").

A memory is an unpacked array variable or net (`reg [W-1:0] mem [0:D-1]`). Its ports come
from the element selects recorded per block (`Block.mem_access`, model/blocks.py):
write ports are blocks that assign `mem[addr]`, read ports are blocks that read
`mem[addr]`. Memories are stored once per analyzed body, like blocks.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class MemPort:
    block: str                  # block id
    kind: str                   # seq | comb | latch (the block's kind)
    addr: list[str] = field(default_factory=list)   # signals in the index expression
    # write ports: one list per assigning path of the enclosing if-conditions
    # (see Block.guards); [] for read ports
    enable: list[list] = field(default_factory=list)


@dataclass
class Memory:
    id: str                     # <body>.<name>
    instance: str               # body path (Design.body_of)
    name: str
    module: str
    width: int
    depth: int
    instances: list[str] = field(default_factory=list)   # every instance sharing the body
    write_ports: list[MemPort] = field(default_factory=list)
    read_ports: list[MemPort] = field(default_factory=list)
    writer_modules: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, d: dict) -> "Memory":
        d = dict(d)
        d["write_ports"] = [MemPort(**p) for p in d.get("write_ports", [])]
        d["read_ports"] = [MemPort(**p) for p in d.get("read_ports", [])]
        return cls(**d)


def find_memories(design) -> dict[str, Memory]:
    out: dict[str, Memory] = {}
    users: dict[str, list[str]] = {}
    for path, body in design.body_of.items():
        users.setdefault(body, []).append(path)
    for b in design.blocks:
        for a in b.mem_access:
            mid = f"{b.instance}.{a['mem']}"
            inst = design.instances.get(b.instance)
            module = inst.module if inst is not None else ""
            m = out.get(mid)
            if m is None:
                m = out[mid] = Memory(mid, b.instance, a["mem"], module, a["width"],
                                      a["depth"], sorted(users.get(b.instance, [b.instance])))
            if a["dir"] == "write":
                m.write_ports.append(MemPort(b.id, b.kind, list(a["addr"]),
                                             b.guards.get(a["mem"], [])))
                if module and module not in m.writer_modules:
                    m.writer_modules.append(module)
            else:
                m.read_ports.append(MemPort(b.id, b.kind, list(a["addr"])))
    return dict(sorted(out.items()))
