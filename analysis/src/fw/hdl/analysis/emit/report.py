"""`report.json`: the survey's one output document (plan section 5 M4 "Outputs").

`build_report` runs the pattern, score, finding and label passes on a design and its reports
and assembles them; `dumps` gives the canonical text (sorted keys, fixed float form), so two
runs on the same inputs are byte-identical. Only `provenance` may hold run-dependent values
(a date, absolute input paths); leave them out for reproducible output.

Top-level arrays (all sorted deterministically):
- `findings`: `rank.findings.build_findings`, ids `<kind>:<n>` (contracts cite
  `report.json#/findings/N`).
- `matches`: `rank.score.Scored.to_dict` best first, plus `key` (`<pattern>:<first signal>`,
  the name findings and shape priors use) and `rank`.
- `boundaries`: `rank.boundaries.Boundary.to_dict` with labels.
- `shape_priors`: `rank.findings.shape_priors`.
- `paths`: report-records path records with attribution (no cells, to keep it small).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

FORMAT = "fw-hdl-analysis/report"
VERSION = 1


def _key(m) -> str:
    from fw.hdl.analysis.rank.findings import _match_key
    return _match_key(m)


def file_digest(path: str | Path) -> dict:
    """Provenance entry for one input file: name and sha256 (no absolute path, no mtime)."""
    p = Path(path)
    return {"name": p.name, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}


def build_report(design, *, matches=None, sta=None, regs=None, area=None, stats=None,
                 facts=None, occupancy=None, provenance: dict | None = None) -> dict:
    """Assemble report.json for `design`.

    matches: `patterns.match_all(design)` when None. sta / regs: `reports.load_sta` /
    `load_regs` (attribution needs both). area: `AreaReport`. stats: `HandshakeStats` from a
    trace; facts: boundary id -> fact (contract) for `proven` labels.
    """
    from fw.hdl.analysis import __version__
    from fw.hdl.analysis.patterns import match_all
    from fw.hdl.analysis.rank.boundaries import boundaries
    from fw.hdl.analysis.rank.findings import build_findings, shape_priors
    from fw.hdl.analysis.rank.score import score_matches
    from fw.hdl.analysis.reports import apply_attributions, attribute_paths

    if matches is None:
        matches = match_all(design)
    attributions = attribute_paths(sta, design, regs) if sta is not None and regs is not None \
        else None
    bounds = boundaries(design, stats=stats, facts=facts)
    scored = score_matches(design, matches, attributions=attributions, sta=sta, area=area,
                           bounds=bounds)
    findings = build_findings(design, scored, sta=sta, attributions=attributions,
                              bounds=bounds, area=area, occupancy=occupancy)
    priors = shape_priors(scored, findings)

    ms = []
    for i, s in enumerate(scored):
        d = s.to_dict()
        d["key"] = _key(s.match)
        d["rank"] = i
        ms.append(d)

    summary: dict = {"wns_ps": None, "tns_ps": None, "area_um2": None, "ff_count": None}
    paths: list[dict] = []
    if sta is not None:
        summary.update(sta.summary())
        paths = [p.to_record() for p in sta.paths]
        for r in paths:
            r.pop("cells", None)
        if attributions is not None:
            apply_attributions(paths, attributions)
    if area is not None:
        summary.update(area.summary())
    counts: dict[str, int] = {}
    for f in findings:
        counts[f["kind"]] = counts.get(f["kind"], 0) + 1
    groups: dict[str, int] = {}
    for s in scored:
        groups[s.group] = groups.get(s.group, 0) + 1
    summary.update(top=list(design.top), findings=counts, matches=groups,
                   boundaries=len(bounds), paths=len(paths))

    prov = {"tool": "fw-hdl-analyze", "tool_version": __version__}
    prov.update(provenance or {})
    return {
        "format": FORMAT, "version": VERSION, "provenance": prov, "summary": summary,
        "findings": findings, "matches": ms,
        "boundaries": [b.to_dict() for b in bounds],
        "shape_priors": priors, "paths": paths,
    }


def _canon(x):
    """Plain JSON types; floats rounded to 6 places so text is stable across platforms."""
    if isinstance(x, dict):
        return {str(k): _canon(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_canon(v) for v in x]
    if isinstance(x, (set, frozenset)):
        return sorted(_canon(v) for v in x)
    if isinstance(x, float):
        r = round(x, 6)
        return int(r) if r.is_integer() and abs(r) < 2 ** 53 else r
    return x


def dumps(report: dict) -> str:
    return json.dumps(_canon(report), indent=2, sort_keys=True) + "\n"


def write_report(report: dict, path: str | Path, *, validate: bool = True) -> Path:
    if validate:
        from fw.hdl.analysis.schemas import validate as _v
        _v("report", _canon(report))
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(dumps(report))
    return p
