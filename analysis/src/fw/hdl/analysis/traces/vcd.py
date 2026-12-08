"""Streaming VCD reader, sampled at clock edges.

Only the requested signals are kept. Values are 4-state strings, MSB first
(`"1"`, `"x"`, `"0101"`); a vector narrower than its declared width is
left-extended per IEEE 1364 (0/1 pad with 0, x/z pad with x/z).

Sampling: at each rising edge of the clock the values *before* the edge's
timestamp are taken, so registers that update in the same timestamp (zero-delay
simulation) are seen with their pre-edge value, as a flop would see them.
"""

from __future__ import annotations

import gzip
import os
from dataclasses import dataclass, field
from typing import Iterable, Iterator


class VcdError(Exception):
    pass


@dataclass
class VcdVar:
    name: str        # full dotted path, without bit range: "tb.dut.p0.out_valid"
    code: str
    width: int


@dataclass
class VcdHeader:
    timescale: str = ""
    vars: dict[str, VcdVar] = field(default_factory=dict)   # name -> var

    def scopes(self) -> set[str]:
        out = set()
        for n in self.vars:
            parts = n.split(".")
            for i in range(1, len(parts)):
                out.add(".".join(parts[:i]))
        return out


def _open(path: str | os.PathLike):
    p = os.fspath(path)
    if p.endswith(".gz"):
        return gzip.open(p, "rt", encoding="ascii", errors="replace")
    return open(p, "rt", encoding="ascii", errors="replace")


def _tokens(f) -> Iterator[str]:
    for line in f:
        yield from line.split()


def _read_header(tok: Iterator[str]) -> VcdHeader:
    h = VcdHeader()
    scope: list[str] = []
    for t in tok:
        if t == "$enddefinitions":
            for t2 in tok:
                if t2 == "$end":
                    break
            return h
        if t == "$scope":
            _kind, name = next(tok), next(tok)
            scope.append(name)
            next(tok)  # $end
        elif t == "$upscope":
            scope.pop()
            next(tok)
        elif t == "$var":
            parts = []
            for t2 in tok:
                if t2 == "$end":
                    break
                parts.append(t2)
            # type width code ref [range]
            width, code, ref = int(parts[1]), parts[2], parts[3]
            if "[" in ref:
                ref = ref[: ref.index("[")]
            name = ".".join(scope + [ref])
            h.vars.setdefault(name, VcdVar(name, code, width))
        elif t == "$timescale":
            vals = []
            for t2 in tok:
                if t2 == "$end":
                    break
                vals.append(t2)
            h.timescale = "".join(vals)
        elif t.startswith("$"):
            for t2 in tok:
                if t2 == "$end":
                    break
    raise VcdError("no $enddefinitions")


def read_header(path: str | os.PathLike) -> VcdHeader:
    with _open(path) as f:
        return _read_header(_tokens(f))


def _extend(v: str, width: int) -> str:
    v = v.lower()
    if len(v) >= width:
        return v[-width:]
    pad = v[0] if v[0] in "xz" else "0"
    return pad * (width - len(v)) + v


@dataclass
class Samples:
    """Per-cycle values of the requested signals, one list entry per rising clock edge."""
    signals: list[str]
    values: dict[str, list[str]]
    edge_times: list[int]

    @property
    def cycles(self) -> int:
        return len(self.edge_times)


def sample(path: str | os.PathLike, clock: str, signals: Iterable[str],
           *, start: int | None = None, end: int | None = None) -> Samples:
    """Sample `signals` (full dotted VCD names) at each rising edge of `clock`.

    start/end limit the edges to a time window (VCD time units). A missing
    signal raises VcdError naming it.
    """
    signals = list(dict.fromkeys(signals))
    with _open(path) as f:
        tok = _tokens(f)
        h = _read_header(tok)
        missing = [s for s in [clock, *signals] if s not in h.vars]
        if missing:
            raise VcdError("signals not in VCD: " + ", ".join(missing))
        want: dict[str, list[str]] = {}
        for s in signals:
            want.setdefault(h.vars[s].code, []).append(s)
        clk_code = h.vars[clock].code
        width = {h.vars[s].code: h.vars[s].width for s in signals}
        cur: dict[str, str] = {c: "x" * width[c] for c in want}
        clk = "x"
        out = {s: [] for s in signals}
        times: list[int] = []
        pending: dict[str, str] = {}
        now = 0

        def flush():
            nonlocal clk
            new_clk = pending.pop(clk_code, None) if clk_code not in want else pending.get(clk_code)
            if new_clk is not None:
                if clk == "0" and new_clk == "1" and (start is None or now >= start) \
                        and (end is None or now <= end):
                    times.append(now)
                    for c, names in want.items():
                        for n in names:
                            out[n].append(cur[c])
                clk = new_clk
            for c, v in pending.items():
                if c in want:
                    cur[c] = v
            pending.clear()

        for t in tok:
            c0 = t[0]
            if c0 == "#":
                flush()
                now = int(t[1:])
            elif c0 in "01xXzZ":
                code = t[1:]
                if code == clk_code or code in want:
                    pending[code] = c0.lower() if code == clk_code else _extend(c0, width[code])
            elif c0 in "bB":
                code = next(tok)
                if code in want:
                    pending[code] = _extend(t[1:], width[code])
                elif code == clk_code:
                    pending[code] = t[-1].lower()
            elif c0 in "rR":
                next(tok)
            elif c0 == "$":
                # $dumpvars / $dumpall / $end etc: value changes inside are read normally
                if t == "$comment":
                    for t2 in tok:
                        if t2 == "$end":
                            break
        flush()
    return Samples(signals, out, times)
