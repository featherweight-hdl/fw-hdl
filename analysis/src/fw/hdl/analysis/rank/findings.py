"""Report-coupled findings and shape priors (plan section 5 M4, spec section 6).

A finding is what neither the structure nor the reports say alone:

- `recurrence_on_critical_path`: a recurrence match on a critical path.
- `critical_path_at_boundary`: critical paths crossing a boundary between sibling instances;
  a stage at a channel is the cheapest fix once the boundary is `handshake-shaped` or better.
- `critical_path_in_glue`: critical paths through an arbiter, wide mux or width converter.
- `slack_histogram`: per positive candidate on critical paths, one bad endpoint (targeted fix)
  vs. many tight ones (lower II or lanes).
- `buffer_area_unused`: a FIFO whose traced occupancy never passes a fraction of its depth, in a
  module with a large area share. Needs `occupancy`; skipped without it.
- `wasted_margin`: a pipelined structure (2+ register stages) whose paths all keep a large
  positive slack, or are slack enough to be off the report.
- `unattributed_hot_path`: critical paths whose startpoint register no pattern matched, or
  that could not be mapped to RTL at all.

A path is critical when its slack is negative; in a group with no violation, when it is in the
worst `CRITICAL["frac"]` of the group's slack range. Thresholds live in `CRITICAL`.

Shape priors are the hand-RTL decision values seen in the matches: FIFO depth, register stages
on a boundary, arbitration kind.
"""
from __future__ import annotations

from collections import defaultdict

from .score import Scored

CRITICAL = {
    "frac": 0.1,             # no violation in a group: the worst 10% of its slack range
    "single_endpoints": 1,   # slack_histogram: at most this many failing endpoints = one bad path
    "margin_frac": 0.3,      # wasted_margin: slack >= 30% of the required time
    "pipe_stages": 2,        # wasted_margin: at least this many register stages
    "fifo_fill_frac": 0.5,   # buffer_area_unused: occupancy never above half the depth
    "fifo_area_share": 0.2,  # ... in a module holding at least this share of the area
}

GLUE = ("arbiter", "wide_mux", "width_conv", "glue")

KNOBS = {
    "recurrence_on_critical_path": "restructure the recurrence: retime, carry-save or "
                                   "lookahead form, or unroll and lower the issue rate",
    "critical_path_at_boundary": "add a register stage at the channel",
    "critical_path_at_boundary_unknown": "confirm the boundary tolerates latency (interview), "
                                         "then add a stage at it",
    "critical_path_in_glue": "replace the glue with a shaped proc (registered grant, "
                             "pipelined select)",
    "slack_histogram_one": "targeted fix on the one failing endpoint",
    "slack_histogram_tight": "open the II or lanes knob: everything on it is tight",
    "buffer_area_unused": "reduce the FIFO depth",
    "wasted_margin": "remove a pipeline stage",
    "unattributed_hot_path": "inspect the startpoint logic by hand; no known shape covers it",
}


def _base(sig: str | None) -> str | None:
    return sig.split("[", 1)[0] if sig else sig


def critical_paths(sta) -> set[str]:
    """Ids of the critical paths in `sta` (see module docstring)."""
    out: set[str] = set()
    groups: dict[str, list] = defaultdict(list)
    for p in sta.paths:
        groups[p.group].append(p)
    for ps in groups.values():
        bad = [p.id for p in ps if p.slack_ps < 0]
        if not bad:
            lo, hi = min(p.slack_ps for p in ps), max(p.slack_ps for p in ps)
            cut = lo + CRITICAL["frac"] * (hi - lo)
            # an all-equal group with positive slack is not critical
            bad = [p.id for p in ps if p.slack_ps <= cut] if hi > lo else []
        out.update(bad)
    return out


def _match_key(m) -> str:
    return f"{m.pattern}:{(m.signals or m.instances or m.blocks or [''])[0]}"


def _sibling_pair(a: str, b: str) -> tuple[str, str] | None:
    """The children of the common ancestor of instance paths a and b that hold each."""
    sa, sb = a.split("."), b.split(".")
    n = 0
    while n < min(len(sa), len(sb)) and sa[n] == sb[n]:
        n += 1
    if n == len(sa) and n == len(sb):
        return None
    pa = ".".join(sa[:n + 1])        # the common ancestor itself when a is above b
    pb = ".".join(sb[:n + 1])
    return pa, pb


def _finding(kind: str, **kw) -> dict:
    d = {"kind": kind, "instances": [], "signals": [], "path_ids": [], "matches": []}
    d.update(kw)
    return d


def _scope(sig: str) -> str:
    return sig.rpartition(".")[0]


def build_findings(design, scored: list[Scored], *, sta=None, attributions=None, bounds=None,
                   area=None, occupancy: dict[str, int] | None = None) -> list[dict]:
    """Findings, sorted by kind order then worst slack; each has a stable `id`.

    scored: `rank.score.score_matches(...)` with the same reports. occupancy: max traced fill
    level per FIFO memory id (`Match.params["memory"]`), for `buffer_area_unused`.
    """
    if bounds is None:
        from .boundaries import boundaries
        bounds = boundaries(design)
    paths = {p.id: p for p in sta.paths} if sta else {}
    slack = {k: p.slack_ps for k, p in paths.items()}
    crit = critical_paths(sta) if sta else set()
    attr = {a.path_id: a for a in attributions or []}
    out: list[dict] = []

    def hot(s: Scored) -> list[str]:
        # a path that only starts at the match's control (score `control_path_ids`) credits
        # its payoff but does not put the match itself on the path
        ctl = set(s.detail.get("control_path_ids", []))
        return sorted((p for p in s.detail.get("path_ids", []) if p in crit and p not in ctl),
                      key=lambda p: (slack[p], p))

    for s in scored:
        m, hp = s.match, hot(s)
        if not hp:
            continue
        common = dict(instances=sorted(m.instances), signals=list(m.signals), path_ids=hp,
                      worst_slack_ps=slack[hp[0]], matches=[_match_key(m)])
        if m.pattern == "recurrence":
            out.append(_finding("recurrence_on_critical_path", knob=KNOBS[
                "recurrence_on_critical_path"], **common))
        if m.pattern in GLUE:
            out.append(_finding("critical_path_in_glue", knob=KNOBS["critical_path_in_glue"],
                                **common))
        if s.group == "positive":
            fail = sorted({_base(attr[p].end.signal) or paths[p].end_inst
                           for p in hp if p in attr})
            one = len(fail) <= CRITICAL["single_endpoints"]
            out.append(_finding(
                "slack_histogram", knob=KNOBS["slack_histogram_one" if one else
                                              "slack_histogram_tight"],
                shape="one_path" if one else "tight", endpoints=fail,
                histogram=_histogram([slack[p] for p in hp]), **common))

    # critical paths crossing sibling boundaries
    by_id = {(b.producer, b.consumer): b for b in bounds}
    cross: dict[str, list[str]] = defaultdict(list)
    for pid in sorted(crit):
        a = attr.get(pid)
        if a is None or a.reason is not None:
            continue
        chain = [a.start.scope] + [_scope(n) for n in a.hier_nets] + [a.end.scope]
        seen = set()
        for x, y in zip(chain, chain[1:]):
            pair = _sibling_pair(x, y) if x and y and x != y else None
            b = by_id.get(pair) if pair else None
            if b is not None and b.id not in seen:
                seen.add(b.id)
                cross[b.id].append(pid)
    bmap = {b.id: b for b in bounds}
    for bid, pids in cross.items():
        b = bmap[bid]
        pids.sort(key=lambda p: (slack[p], p))
        known = b.label != "unknown"
        out.append(_finding(
            "critical_path_at_boundary", boundary=bid, label=b.label,
            instances=[b.producer, b.consumer], path_ids=pids, worst_slack_ps=slack[pids[0]],
            knob=KNOBS["critical_path_at_boundary" if known else
                       "critical_path_at_boundary_unknown"]))

    # unattributed hot paths, grouped by startpoint
    covered_sigs = {_base(x) for s in scored for x in s.match.signals}
    groups: dict[str, list[str]] = defaultdict(list)
    reasons: dict[str, str] = {}
    regs: set[str] = set()
    for pid in sorted(crit):
        a = attr.get(pid)
        if a is None or a.reason is not None:
            key = paths[pid].startpoint
            reasons[key] = a.reason if a else "path not attributed"
            groups[key].append(pid)
            continue
        sig = _base(a.start.signal)
        if a.start.kind not in ("reg", "latch") or sig in covered_sigs:
            continue
        reasons.setdefault(sig, "startpoint register matched by no pattern")
        regs.add(sig)
        groups[sig].append(pid)
    for key, pids in groups.items():
        pids.sort(key=lambda p: (slack[p], p))
        out.append(_finding(
            "unattributed_hot_path", startpoint=key, reason=reasons[key],
            signals=[key] if key in regs else [], instances=[_scope(key)] if key in regs else [],
            path_ids=pids, worst_slack_ps=slack[pids[0]],
            knob=KNOBS["unattributed_hot_path"]))

    out += _wasted_margin(scored, paths, slack)
    if occupancy:
        out += _buffer_unused(scored, occupancy, area)

    order = {k: i for i, k in enumerate((
        "recurrence_on_critical_path", "critical_path_at_boundary", "critical_path_in_glue",
        "unattributed_hot_path", "slack_histogram", "buffer_area_unused", "wasted_margin"))}
    out.sort(key=lambda f: (order[f["kind"]], f.get("worst_slack_ps", float("inf")),
                            f["matches"], f.get("boundary", ""), f.get("startpoint", "")))
    n: dict[str, int] = defaultdict(int)
    for f in out:
        f["id"] = f"{f['kind']}:{n[f['kind']]}"
        n[f["kind"]] += 1
    return out


def _histogram(slacks: list[float], bins: int = 5) -> list[dict]:
    lo, hi = min(slacks), max(slacks)
    if hi == lo:
        return [{"lo_ps": lo, "hi_ps": hi, "count": len(slacks)}]
    w = (hi - lo) / bins
    counts = [0] * bins
    for x in slacks:
        counts[min(bins - 1, int((x - lo) / w))] += 1
    return [{"lo_ps": round(lo + i * w, 1), "hi_ps": round(lo + (i + 1) * w, 1), "count": c}
            for i, c in enumerate(counts)]


def _stages(m) -> int:
    if m.pattern == "valid_pipeline":
        return int(m.params.get("N", 0))
    if m.pattern == "cross_boundary_waste" and m.params.get("form") == "stage_stage":
        return 2
    return 0


def _wasted_margin(scored, paths, slack) -> list[dict]:
    if not paths:
        return []
    req = max((p.required_ps for p in paths.values() if p.required_ps), default=None)
    best = max(slack.values())
    out = []
    for s in scored:
        n = _stages(s.match)
        if n < CRITICAL["pipe_stages"] or not req:
            continue
        pids = s.detail.get("path_ids", [])
        # off the report: its slack is at least the best reported one
        worst = min(slack[p] for p in pids) if pids else best
        if worst < CRITICAL["margin_frac"] * req:
            continue
        out.append(_finding(
            "wasted_margin", instances=sorted(s.match.instances), signals=list(s.match.signals),
            path_ids=sorted(pids), worst_slack_ps=worst, slack_lower_bound=not pids, stages=n,
            matches=[_match_key(s.match)], knob=KNOBS["wasted_margin"]))
    return out


def _buffer_unused(scored, occupancy, area) -> list[dict]:
    out = []
    for s in scored:
        m = s.match
        if m.pattern != "fifo":
            continue
        mem, depth = m.params.get("memory"), m.params.get("depth")
        if mem not in occupancy or not depth:
            continue
        if occupancy[mem] > CRITICAL["fifo_fill_frac"] * depth:
            continue
        share = s.detail.get("area_share")
        if area is not None and (share or 0.0) < CRITICAL["fifo_area_share"]:
            continue
        out.append(_finding(
            "buffer_area_unused", instances=sorted(m.instances), signals=list(m.signals),
            matches=[_match_key(m)], depth=depth, max_occupancy=occupancy[mem],
            area_share=share, knob=KNOBS["buffer_area_unused"]))
    return out


def shape_priors(scored: list[Scored], findings: list[dict] | None = None) -> list[dict]:
    """Hand-RTL decision values from the matches, each linked to the findings that cite it."""
    cites: dict[str, list[str]] = defaultdict(list)
    for f in findings or []:
        for k in f["matches"]:
            cites[k].append(f["id"])
    out = []
    for s in scored:
        m, p = s.match, s.match.params
        vals = []
        if m.pattern == "fifo" and p.get("depth"):
            vals.append(("fifo_depth", p["depth"]))
        if m.pattern == "arbiter" and p.get("kind"):
            vals.append(("arbitration", p["kind"]))
        if (n := _stages(m)) or m.pattern in ("handshake_register", "skid_buffer"):
            vals.append(("boundary_stages", n or 1))
        for kind, v in vals:
            k = _match_key(m)
            out.append({"kind": kind, "value": v, "match": k, "pattern": m.pattern,
                        "instances": sorted(m.instances), "findings": sorted(cites.get(k, []))})
    out.sort(key=lambda d: (d["kind"], d["match"]))
    return out
