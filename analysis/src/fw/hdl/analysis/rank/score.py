"""Score pattern matches: fit x payoff x evidence (plan section 5 M4).

Each term is in [0, 1]; every weight lives in `WEIGHTS`.

- fit: from the pattern's group (positive / poor fit / negative), scaled by `Match.confidence`.
  Negatives score 0 and are listed apart by the report writer (`group == "negative"`).
- payoff: from the reports. The timing paths that touch the match (one of its blocks is on the
  path, a path endpoint is one of its signals, or, for `WEIGHTS["control_credit"]` patterns,
  the path starts at a register of the same instance in a match signal's fan-in cone: the
  control that gates it, such as the FSM that enables a counter; `control_path_ids`), how
  critical the worst of them is relative
  to the report's slack range, their share of the top paths, and the match's area share,
  above a floor (a structure off the reported paths still has some payoff). Without reports the payoff is `WEIGHTS["payoff_neutral"]`, recorded as `payoff_source:
  neutral`.
- evidence: the best label of the boundaries at the match's instances (`rank.boundaries`), or
  `internal` when it touches none, lowered when no report backs the payoff.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field

from ..patterns import Match

GROUPS = {
    "positive": ("recurrence", "held_read", "arbiter", "wide_mux", "fifo", "skid_buffer",
                 "handshake_register", "valid_pipeline", "credit_counter", "replicated_logic",
                 "shared_state", "width_conv", "cross_boundary_waste", "cdc_channel"),
    "poor_fit": ("mmio_regfile", "glue", "pin_interface"),
    "negative": ("cycle_counted", "fixed_delay", "multi_writer"),
}

WEIGHTS = {
    # fit by group, multiplied by the match's confidence
    "fit": {"positive": 1.0, "poor_fit": 0.1, "negative": 0.0, "other": 0.5},
    # payoff = weighted sum of its parts (the weights sum to 1)
    "payoff": {"critical": 0.5, "path_share": 0.25, "area_share": 0.25},
    "payoff_floor": 0.2,              # payoff = floor + (1 - floor) * sum: no path is not zero
    "payoff_neutral": 0.5,
    "top_paths": 100,                 # path share is over the worst N paths
    # evidence by the best boundary label at the match
    "evidence": {"proven": 1.0, "observed": 0.8, "handshake-shaped": 0.6, "internal": 0.5,
                 "unknown": 0.4},
    "evidence_no_reports": 0.8,       # multiplier when the payoff is neutral
    # patterns credited with paths that start at their same-instance control (the FSM that
    # gates a loop's update sets the loop's pace; a mux's select path is the FSM's own)
    "control_credit": ("recurrence",),
}

_LABEL_ORDER = ("proven", "observed", "handshake-shaped", "unknown")


def group_of(pattern: str) -> str:
    return next((g for g, names in GROUPS.items() if pattern in names), "other")


@dataclass
class Scored:
    match: Match
    group: str
    fit: float
    payoff: float
    evidence: float
    score: float
    detail: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["match"] = self.match.to_dict()
        return d


def _base_sig(s: str) -> str:
    return s.split("[", 1)[0]


def _control(design, m: Match) -> set:
    """Registers in a match signal's fan-in cone that live in the same instance as the signal."""
    out: set = set()
    if m.pattern not in WEIGHTS["control_credit"]:
        return out
    for s in {_base_sig(s) for s in m.signals}:
        cone = design.cones.get(s) if design is not None else None
        if cone is None:
            continue
        inst = s.rpartition(".")[0]
        out |= {lf for lf in cone.leaves if lf != s and lf.rpartition(".")[0] == inst}
    return out


def _touching(m: Match, attributions, control=frozenset()) -> tuple[list, list]:
    """Paths that touch the match, and the ids of those that only start at its control."""
    blocks, sigs = set(m.blocks), {_base_sig(s) for s in m.signals}
    out, ctl = [], []
    for a in attributions:
        ends = {a.start.signal, a.end.signal, *a.hier_nets}
        if blocks.intersection(a.always_block_ids) or sigs.intersection(ends):
            out.append(a)
        elif a.start.signal in control:
            out.append(a)
            ctl.append(a.path_id)
    return out, ctl


def _area_share(m: Match, area) -> float:
    if area is None or not area.area_um2:
        return 0.0
    rels = sorted({i.partition(".")[2] for i in m.instances})
    # drop paths nested in another listed one so a subtree is not counted twice
    rels = [r for r in rels if not any(o != r and (not o or r.startswith(o + ".")) for o in rels)]
    return min(1.0, sum(area.rollup(r) for r in rels) / area.area_um2)


def _payoff(m: Match, attributions, slack, area, control=frozenset()) -> tuple[float, dict]:
    w = WEIGHTS["payoff"]
    hit, ctl = _touching(m, attributions, control)
    hit.sort(key=lambda a: (slack[a.path_id], a.path_id))
    det: dict = {"payoff_source": "reports", "path_ids": [a.path_id for a in hit]}
    if ctl:
        det["control_path_ids"] = sorted(ctl, key=lambda p: (slack[p], p))
    crit = 0.0
    if hit and slack:
        lo, hi = min(slack.values()), max(slack.values())
        worst = slack[hit[0].path_id]
        det["worst_slack_ps"] = worst
        crit = 1.0 if hi == lo else (hi - worst) / (hi - lo)
    top = sorted(slack, key=lambda p: (slack[p], p))[:WEIGHTS["top_paths"]]
    share = len(set(top) & set(det["path_ids"])) / len(top) if top else 0.0
    ash = _area_share(m, area)
    det.update(critical=round(crit, 4), path_share=round(share, 4), area_share=round(ash, 4))
    raw = w["critical"] * crit + w["path_share"] * share + w["area_share"] * ash
    fl = WEIGHTS["payoff_floor"]
    return fl + (1.0 - fl) * raw, det


def _label(m: Match, bounds) -> str:
    insts = set(m.instances)
    # kit port channels sit at the design's edge, not between the match's instances
    labels = {b.label for b in bounds if b.kit is None
              and (b.producer in insts or b.consumer in insts)}
    return next((lb for lb in _LABEL_ORDER if lb in labels), "internal")


def score_matches(design, matches: list[Match], *, attributions=None, sta=None, area=None,
                  bounds=None) -> list[Scored]:
    """Score and sort matches, best first.

    attributions: `reports.attribute_paths(...)` for `sta` (both needed for the timing parts).
    area: an `AreaReport`. bounds: `rank.boundaries.boundaries(design)` (computed if None).
    """
    if bounds is None:
        from .boundaries import boundaries
        bounds = boundaries(design)
    have_reports = bool(attributions and sta) or area is not None
    slack = {p.id: p.slack_ps for p in sta.paths} if sta else {}
    out = []
    for m in matches:
        g = group_of(m.pattern)
        fit = WEIGHTS["fit"][g] * m.confidence
        if have_reports:
            payoff, det = _payoff(m, attributions or [], slack, area, _control(design, m))
        else:
            payoff, det = WEIGHTS["payoff_neutral"], {"payoff_source": "neutral"}
        label = _label(m, bounds)
        ev = WEIGHTS["evidence"][label] * (1.0 if have_reports else WEIGHTS["evidence_no_reports"])
        det["label"] = label
        fit, payoff, ev = round(fit, 4), round(payoff, 4), round(ev, 4)
        out.append(Scored(m, g, fit, payoff, ev, round(fit * payoff * ev, 6), det))
    out.sort(key=lambda s: (-s.score, s.match.pattern, s.match.signals, s.match.blocks))
    return out
