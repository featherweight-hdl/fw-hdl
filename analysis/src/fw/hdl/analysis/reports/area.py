"""yosys `stat -liberty` and ORFS qor.json -> area records (plan section 5 M2a).

`parse_yosys_stat` reads every `=== <module>$<top>.<path> ===` section (yosys names a
hierarchy-kept module after its instance) and returns one `AreaSection` per section; the
`=== design hierarchy ===` roll-up is skipped except for its "Chip area for top module" line.
Section areas are *local* (excluding submodules); `rollup` sums a subtree. Exact areas come
from the "Chip area" and "used for sequential elements" lines; the per-cell column is
printed with 3 significant digits (`1.96E+03`), so it is not used for area.

Hierarchy-kept synthesis has no cross-module constant propagation: its total (142622 um^2
for wb_dma) is far above the flat one (84961). Use the per-module numbers as ratios.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from .textio import read_text

# sky130 sequential cells: flops (df*, edf*, sdf*, sedf*) and latches (dl*, *isolatch*).
FLOP_RE = re.compile(r"__(?:s?e?df|sdf|sedf)\w*$")
LATCH_RE = re.compile(r"__(?:dl\w*|\w*isolatch\w*)$")

_NUM = r"-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?"


@dataclass
class AreaSection:
    name: str                   # section name as printed
    module: str
    inst_path: str              # "" for the top, else "u1.u0" (top name stripped)
    area_um2: float = 0.0       # local, from "Chip area" (0 when the section has no cells)
    seq_area_um2: float = 0.0
    cell_count: int = 0
    cells: dict[str, int] = field(default_factory=dict)     # cell type -> count
    submodules: list[str] = field(default_factory=list)     # child section names

    @property
    def ff_count(self) -> int:
        return sum(n for c, n in self.cells.items() if FLOP_RE.search(c))

    @property
    def latch_count(self) -> int:
        return sum(n for c, n in self.cells.items() if LATCH_RE.search(c))

    def to_record(self) -> dict:
        """A HierRecord (report-records.schema.json `hier`); local area."""
        return {"inst_path": self.inst_path, "module": self.module,
                "area_logic_um2": round(self.area_um2 - self.seq_area_um2, 4),
                "area_ff_um2": self.seq_area_um2, "area_mem_um2": None,
                "cell_count": self.cell_count, "ff_count": self.ff_count,
                "power_mw": None}


@dataclass
class AreaReport:
    sections: list[AreaSection] = field(default_factory=list)
    top: str | None = None
    hier_total_um2: float | None = None    # "Chip area for top module" (hierarchy roll-up)

    def by_path(self, inst_path: str) -> AreaSection | None:
        return next((s for s in self.sections if s.inst_path == inst_path), None)

    def rollup(self, inst_path: str) -> float:
        """Area of `inst_path` and everything below it."""
        pre = inst_path + "."
        return sum(s.area_um2 for s in self.sections
                   if not inst_path or s.inst_path == inst_path or s.inst_path.startswith(pre))

    @property
    def area_um2(self) -> float:
        return self.hier_total_um2 if self.hier_total_um2 is not None else self.rollup("")

    @property
    def ff_count(self) -> int:
        return sum(s.ff_count for s in self.sections)

    @property
    def latch_count(self) -> int:
        return sum(s.latch_count for s in self.sections)

    def summary(self) -> dict:
        return {"area_um2": self.area_um2, "ff_count": self.ff_count}


def _split_name(name: str) -> tuple[str, str, str | None]:
    """'wb_dma_ch_sel$wb_dma_top.u1' -> (module, 'u1', 'wb_dma_top'); 'wb_dma_top' -> (.., '', None)."""
    if "$" in name:
        module, _, hpath = name.partition("$")
        top, _, rest = hpath.partition(".")
        return module, rest, top
    return name, "", None


def parse_yosys_stat(text: str) -> AreaReport:
    rep = AreaReport()
    sec: AreaSection | None = None
    mode = None    # None | "cells" | "sub"
    for raw in text.splitlines():
        ln = raw.strip()
        m = re.match(r"^=== (.+) ===$", ln)
        if m:
            name = m.group(1)
            if name == "design hierarchy":
                sec, mode = None, None
                continue
            module, inst_path, top = _split_name(name)
            if top and rep.top is None:
                rep.top = top
            # a later stat run of the same design (e.g. flat) replaces the section
            rep.sections = [s for s in rep.sections if s.name != name]
            sec = AreaSection(name, module, inst_path)
            rep.sections.append(sec)
            mode = None
            continue
        m = re.match(rf"^Chip area for top module '\\?(.+)': ({_NUM})", ln)
        if m:
            rep.hier_total_um2 = float(m.group(2))
            continue
        if sec is None:
            continue
        m = re.match(rf"^Chip area for module '\\?(.+)': ({_NUM})", ln)
        if m:
            sec.area_um2 = float(m.group(2))
            mode = None
            continue
        m = re.match(rf"^of which used for sequential elements: ({_NUM})", ln)
        if m:
            sec.seq_area_um2 = float(m.group(1))
            continue
        toks = ln.split()
        if len(toks) == 3 and toks[0].isdigit() and toks[2] == "cells":
            sec.cell_count = int(toks[0])
            mode = "cells"
            continue
        if len(toks) == 3 and toks[0].isdigit() and toks[2] == "submodules":
            mode = "sub"
            continue
        if not ln:
            mode = None
            continue
        if mode and len(toks) >= 3 and toks[0].isdigit():
            if mode == "cells":
                sec.cells[toks[-1]] = sec.cells.get(toks[-1], 0) + int(toks[0])
            else:
                sec.submodules.append(toks[-1])
    if rep.top is None and rep.sections:
        rep.top = rep.sections[0].module
    return rep


def load_yosys_stat(path: str | Path) -> AreaReport:
    return parse_yosys_stat(read_text(path))


def load_orfs_qor(path: str | Path) -> dict:
    """ORFS `qor.json` -> {summary, provenance-ish fields}. Design summary only."""
    d = json.loads(Path(path).read_text())
    return {
        "summary": {"wns_ps": d.get("wns_ps"), "tns_ps": d.get("tns_ps"),
                    "area_um2": d.get("cell_area_um2"), "ff_count": d.get("ff_count")},
        "design": d.get("design"),
        "cell_count": d.get("cell_count"),
        "clock_period_ps": d.get("clock_target_ps"),
        "min_period_ps": d.get("min_period_ps"),
        "liberty": (d.get("liberty") or [None])[0],
        "tools": d.get("tools", {}),
    }
