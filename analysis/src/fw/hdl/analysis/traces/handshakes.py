"""Per-handshake counts from a sampled VCD (plan section 5 M2b).

A handshake from the model (`model.handshakes.Handshake`) names an instance and
its valid/ready/data ports. In the VCD those are `<scope>.<rest of instance
path>.<port>`, where `scope` is the VCD scope of the model's top (for example
`tb.dut` for model top `handshake`).

Per cycle (rising edge): fire = valid & ready, stall = valid & !ready,
consumer gap = !valid & !ready (the consumer not ready while the producer is
idle). Cycles where valid or ready is x/z are counted in `unknown_cycles` and
break any stall run.

`data_held_under_stall_observed`: for every stall cycle followed by a known
cycle, valid is still 1 and every data port has the same value in the next
cycle. None when there is no such stall cycle.

`observed` is True when stall_cycles >= min_stall_cycles, stall_episodes >=
min_stall_episodes and data was held on every stall (defaults in
docs/design/analysis-interfaces.md section 5).
"""

from __future__ import annotations

import os
from dataclasses import asdict, dataclass, field

from fw.hdl.analysis.traces.vcd import Samples, sample

MIN_STALL_CYCLES = 100
MIN_STALL_EPISODES = 20


@dataclass
class HandshakeStats:
    instance: str
    side: str
    valid: str          # VCD names used
    ready: str
    data: list[str]
    cycles: int = 0
    unknown_cycles: int = 0
    valid_cycles: int = 0
    fire_cycles: int = 0
    stall_cycles: int = 0
    max_stall_run: int = 0
    stall_episodes: int = 0
    consumer_gaps: int = 0
    held_violations: int = 0
    data_held_under_stall_observed: bool | None = None
    observed: bool = False
    first_violation_time: int | None = None

    def to_dict(self) -> dict:
        return asdict(self)


def vcd_name(model_id: str, top: str, scope: str) -> str:
    """Map a model id (`handshake.p0.out_valid`) to a VCD name (`tb.dut.p0.out_valid`)."""
    if model_id == top:
        return scope
    if not model_id.startswith(top + "."):
        raise ValueError(f"{model_id} is not under model top {top}")
    rest = model_id[len(top) + 1:]
    return f"{scope}.{rest}" if scope else rest


def count(s: Samples, valid: str, ready: str, data: list[str]) -> dict:
    """Counts for one valid/ready/data triple already in `s` (VCD names)."""
    V, R = s.values[valid], s.values[ready]
    D = [s.values[d] for d in data]
    n = s.cycles
    c = dict(cycles=n, unknown_cycles=0, valid_cycles=0, fire_cycles=0, stall_cycles=0,
             max_stall_run=0, stall_episodes=0, consumer_gaps=0, held_violations=0,
             first_violation_time=None)
    checked = 0
    run = 0
    for i in range(n):
        v, r = V[i], R[i]
        if v not in ("0", "1") or r not in ("0", "1"):
            c["unknown_cycles"] += 1
            run = 0
            continue
        if v == "1":
            c["valid_cycles"] += 1
            if r == "1":
                c["fire_cycles"] += 1
                run = 0
            else:
                c["stall_cycles"] += 1
                if run == 0:
                    c["stall_episodes"] += 1
                run += 1
                c["max_stall_run"] = max(c["max_stall_run"], run)
                if i + 1 < n and V[i + 1] in ("0", "1"):
                    checked += 1
                    if V[i + 1] != "1" or any(d[i + 1] != d[i] for d in D):
                        c["held_violations"] += 1
                        if c["first_violation_time"] is None:
                            c["first_violation_time"] = s.edge_times[i + 1]
        else:
            run = 0
            if r == "0":
                c["consumer_gaps"] += 1
    c["data_held_under_stall_observed"] = None if checked == 0 else c["held_violations"] == 0
    return c


def handshake_stats(vcd: str | os.PathLike, handshakes, *, top: str, scope: str, clock: str,
                    min_stall_cycles: int = MIN_STALL_CYCLES,
                    min_stall_episodes: int = MIN_STALL_EPISODES,
                    start: int | None = None, end: int | None = None) -> list[HandshakeStats]:
    """Count every handshake in one pass over the VCD.

    top: model top name; scope: its VCD scope; clock: model id or VCD name of the clock.
    """
    names = []
    for h in handshakes:
        v = vcd_name(f"{h.instance}.{h.valid}", top, scope)
        r = vcd_name(f"{h.instance}.{h.ready}", top, scope)
        d = [vcd_name(f"{h.instance}.{x}", top, scope) for x in h.data]
        names.append((h, v, r, d))
    clk = vcd_name(clock, top, scope) if clock == top or clock.startswith(top + ".") else clock
    sigs = [x for _, v, r, d in names for x in (v, r, *d)]
    s = sample(vcd, clk, sigs, start=start, end=end)
    out = []
    for h, v, r, d in names:
        st = HandshakeStats(h.instance, h.side, v, r, d, **count(s, v, r, d))
        st.observed = bool(st.stall_cycles >= min_stall_cycles
                           and st.stall_episodes >= min_stall_episodes
                           and st.data_held_under_stall_observed)
        out.append(st)
    return out
