"""OpenSTA timing reports -> path records (plan section 5 M2a; interfaces section 4).

Two inputs give the same `StaReport`:

- `parse_sta_text`: `report_checks -path_delay max -fields {fanout cap slew input_pins}
  -digits 3` text, followed by optional `report_wns`/`report_tns`/`report_clock_min_period`
  lines (`wns max -10.809`, `tns max ...`, `worst slack max ...`, `<clk> period_min = ...`).
  Also reads ORFS `*_report.log` (no `input_pins`, no net rows).
- `parse_sta_json`: `report_checks -format json` (`{"checks": [...]}`, times in seconds).
  OpenSTA 3.2.0 writes 3 significant digits there, so text is the more precise input
  (a 20.419 ns arrival is 2.04e-08 in JSON); JSON has no fanout.

Names are normalized so text and JSON agree: `startpoint` is the pin where the data path
starts (`_10881_/Q` for a flop, the port name for an input), `endpoint` the data pin
(`_11804_/DE`). The header names (`_10881_`) are `start_inst`/`end_inst`. `cells` are the
instances that drive a stage of the data path, the launch flop first; the capture flop is
not a cell. `logic_depth` counts the cells other than the launch flop. All times in ps.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from .textio import read_text

_NUM = r"-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?"
_PIN_RE = re.compile(r"^(?P<pin>\S+) \((?P<cell>[^()]+)\)$")
_HDR_RE = re.compile(r"^(Startpoint|Endpoint|Path Group|Path Type): (.*)$")


@dataclass
class PathCell:
    inst: str
    cell_type: str
    delay_ps: float | None = None
    fanout: int | None = None

    def to_record(self) -> dict:
        return {"inst": self.inst, "cell_type": self.cell_type,
                "delay_ps": self.delay_ps, "fanout": self.fanout}


@dataclass
class StaPath:
    id: str
    group: str
    startpoint: str
    endpoint: str
    start_inst: str
    end_inst: str
    start_clock: str | None = None
    end_clock: str | None = None
    slack_ps: float = 0.0
    required_ps: float | None = None
    arrival_ps: float | None = None
    cells: list[PathCell] = field(default_factory=list)
    pins: list[str] = field(default_factory=list)     # data-path pins in order
    nets: list[str] = field(default_factory=list)     # data-path nets in order (RTL names when kept)

    @property
    def logic_depth(self) -> int:
        start = self.start_inst
        return sum(1 for c in self.cells if c.inst != start)

    def to_record(self) -> dict:
        """A PathRecord (report-records.schema.json `path`)."""
        return {"id": self.id, "startpoint": self.startpoint, "endpoint": self.endpoint,
                "start_clock": self.start_clock, "end_clock": self.end_clock,
                "slack_ps": self.slack_ps, "required_ps": self.required_ps,
                "arrival_ps": self.arrival_ps, "logic_depth": self.logic_depth,
                "cells": [c.to_record() for c in self.cells], "hier_pins": [],
                "attributed": None}


@dataclass
class StaReport:
    paths: list[StaPath] = field(default_factory=list)
    wns_ps: float | None = None
    tns_ps: float | None = None
    min_period_ps: dict[str, float] = field(default_factory=dict)   # clock -> period_min

    def group(self, name: str) -> list[StaPath]:
        return [p for p in self.paths if p.group == name]

    def worst(self, group: str | None = None) -> StaPath | None:
        ps = self.paths if group is None else self.group(group)
        return min(ps, key=lambda p: p.slack_ps) if ps else None

    def summary(self) -> dict:
        wns = self.wns_ps
        if wns is None and self.paths:
            wns = min(0.0, self.worst().slack_ps)
        return {"wns_ps": wns, "tns_ps": self.tns_ps}


def _ps(ns: str | float) -> float:
    return round(float(ns) * 1000.0, 3)


def _s_to_ps(s: float | None) -> float | None:
    return None if s is None else round(s * 1e12, 3)


def _hdr_clock(text: str) -> str | None:
    m = re.search(r"clocked by (\S+?)\)", text) or re.search(r"clock (\S+?)\)", text)
    return m.group(1) if m else None


# ---------------------------------------------------------------- text

def parse_sta_text(text: str) -> StaReport:
    rep = StaReport()
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        ln = lines[i].strip()
        if ln.startswith("Startpoint:"):
            i = _parse_text_path(lines, i, rep)
            continue
        m = re.match(rf"^(?:wns max|worst slack max|wns)\s+({_NUM})$", ln)
        if m:
            rep.wns_ps = _ps(m.group(1))
        m = re.match(rf"^(?:tns max|tns)\s+({_NUM})$", ln)
        if m:
            rep.tns_ps = _ps(m.group(1))
        m = re.match(rf"^(\S+) period_min = ({_NUM})", ln)
        if m:
            rep.min_period_ps[m.group(1)] = _ps(m.group(2))
        i += 1
    return rep


def _parse_text_path(lines: list[str], i: int, rep: StaReport) -> int:
    hdr: dict[str, str] = {}
    while i < len(lines) and not lines[i].startswith("Fanout") and not lines[i].strip().startswith("Delay"):
        m = _HDR_RE.match(lines[i].strip())
        if m:
            hdr[m.group(1)] = m.group(2)
        i += 1
    i += 2   # column header + dashes
    start_name, _, start_rest = hdr.get("Startpoint", "").partition(" ")
    end_name, _, end_rest = hdr.get("Endpoint", "").partition(" ")
    path = StaPath(id="", group=hdr.get("Path Group", ""), startpoint=start_name,
                   endpoint=end_name, start_inst=start_name, end_inst=end_name,
                   start_clock=_hdr_clock(start_rest), end_clock=_hdr_clock(end_rest))
    # Data section: rows up to "data arrival time"; each row is numbers then a description.
    rows = []
    while i < len(lines):
        s = lines[i].rstrip()
        i += 1
        if s.strip().endswith("data arrival time"):
            path.arrival_ps = _ps(s.split()[0])
            break
        toks = s.split()
        nums = []
        while toks and re.fullmatch(_NUM, toks[0]):
            nums.append(toks.pop(0))
        if toks and toks[0] in ("^", "v"):
            toks.pop(0)
        rows.append((s, nums, " ".join(toks)))
    for s, nums, desc in rows:
        if desc.endswith(" (net)"):
            path.nets.append(desc[:-6])
            continue
        m = _PIN_RE.match(desc)
        if not m:
            continue
        pin, cell = m.group("pin"), m.group("cell")
        if cell in ("in", "out"):           # top port
            path.pins.append(pin)
            continue
        inst = pin.rsplit("/", 1)[0]
        # fanout/cap columns are present only on driving (output) pin rows: 5 numbers
        # (fanout cap slew delay time); input-pin rows have 3 (slew delay time).
        if len(nums) >= 5:
            fanout = int(nums[0]) if "." not in nums[0] else None
            path.cells.append(PathCell(inst, cell, _ps(nums[-2]), fanout))
            path.pins.append(pin)
        elif len(nums) == 3:
            if not path.pins and inst == start_name:
                continue    # launch flop clock pin: not part of the data path
            path.pins.append(pin)
    if path.pins:
        path.endpoint = path.pins[-1]
        path.startpoint = path.pins[0]
    # Required time and slack
    while i < len(lines):
        s = lines[i].strip()
        i += 1
        if s.endswith("data required time") and path.required_ps is None:
            path.required_ps = _ps(s.split()[0])
        m = re.match(rf"^({_NUM})\s+slack \((MET|VIOLATED)\)", s)
        if m:
            path.slack_ps = _ps(m.group(1))
            break
    path.id = f"{path.group}:{len(rep.group(path.group))}"
    rep.paths.append(path)
    return i


# ---------------------------------------------------------------- json

def parse_sta_json(text: str) -> StaReport:
    d = json.loads(text)
    rep = StaReport()
    for c in d.get("checks", []):
        group = c.get("path_group", "")
        src = c.get("source_path", [])
        path = StaPath(id=f"{group}:{len(rep.group(group))}", group=group,
                       startpoint=c.get("startpoint", ""), endpoint=c.get("endpoint", ""),
                       start_inst=c.get("startpoint", "").rsplit("/", 1)[0],
                       end_inst=c.get("endpoint", "").rsplit("/", 1)[0],
                       start_clock=c.get("source_clock"), end_clock=c.get("target_clock"),
                       slack_ps=_s_to_ps(c.get("slack")) or 0.0,
                       required_ps=_s_to_ps(c.get("required_time")),
                       arrival_ps=_s_to_ps(c.get("data_arrival_time")))
        clk = c.get("source_clock_path") or []
        prev_arr = clk[-1].get("arrival") if clk else None   # launch clock at the flop
        for k, p in enumerate(src):
            path.pins.append(p["pin"])
            if p.get("net") and (not path.nets or path.nets[-1] != p["net"]):
                path.nets.append(p["net"])
            inst = p.get("instance", "")
            arr = p.get("arrival")
            # a driving pin is the last row of its instance, and not the endpoint
            last_of_inst = k + 1 < len(src) and src[k + 1].get("instance") != inst
            if inst and last_of_inst:
                delay = None if prev_arr is None or arr is None else _s_to_ps(arr - prev_arr)
                path.cells.append(PathCell(inst, p.get("cell", ""), delay, None))
            prev_arr = arr
        rep.paths.append(path)
    return rep


def load_sta(path: str | Path) -> StaReport:
    p = Path(path)
    t = read_text(p)
    return parse_sta_json(t) if t.lstrip().startswith("{") else parse_sta_text(t)
