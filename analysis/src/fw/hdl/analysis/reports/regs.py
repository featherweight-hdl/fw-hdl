"""Flop/latch instance -> RTL register map (`ref_regs.txt`, written by the wb_dma flow).

Yosys names mapped cells `_NNNNN_`, so the flow lists each sequential cell with the net on
its output: `<instance> <cell> <pin> <net>`, e.g. `_10729_ sky130_fd_sc_hd__dfrtp_1
_10729_/Q u0.int_maska_r[0]`. The net is the flattened RTL register name (hierarchy joined
with '.'), optionally with a bit index. Used by report attribution (outline 2d).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .textio import read_text

_BIT_RE = re.compile(r"^(?P<reg>.+?)\[(?P<bit>\d+)\]$")


@dataclass(frozen=True)
class RegBit:
    inst: str
    cell_type: str
    pin: str
    net: str

    @property
    def register(self) -> str:
        """Hierarchical register name without the bit index (`u0.int_maska_r`)."""
        m = _BIT_RE.match(self.net)
        return m.group("reg") if m else self.net

    @property
    def bit(self) -> int | None:
        m = _BIT_RE.match(self.net)
        return int(m.group("bit")) if m else None

    @property
    def scope(self) -> str:
        """Instance path that holds the register (`u0.u0` for `u0.u0.ch_done`)."""
        return self.register.rpartition(".")[0]


def parse_regs(text: str) -> dict[str, RegBit]:
    out: dict[str, RegBit] = {}
    for ln in text.splitlines():
        toks = ln.split()
        if len(toks) != 4 or ln.startswith("#"):
            continue
        out[toks[0]] = RegBit(*toks)
    return out


def load_regs(path: str | Path) -> dict[str, RegBit]:
    return parse_regs(read_text(path))
