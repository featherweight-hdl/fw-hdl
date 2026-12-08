"""fw.hdl.analysis.reports (see docs/design/rtl-analysis-plan.md section 2, section 5 M2a).

Parsers for synthesis and timing reports into the records of
`schemas/report-records.schema.json`:

- `sta`: OpenSTA `report_checks` text (also ORFS logs) and `-format json` -> `StaReport`.
- `area`: yosys `stat -liberty` -> `AreaReport`; ORFS `qor.json` summary.
- `regs`: flop instance -> RTL register net map (`ref_regs.txt`).
- `attribute`: paths -> RTL instance, storage and always blocks (`attribute_paths`).

`build_document` assembles one `{provenance, summary, paths[], hier[]}` document.
"""
from __future__ import annotations

from .attribute import Attribution, Attributor, Endpoint, attribute_paths
from .attribute import apply as apply_attributions
from .area import AreaReport, AreaSection, load_orfs_qor, load_yosys_stat, parse_yosys_stat
from .regs import RegBit, load_regs, parse_regs
from .sta import PathCell, StaPath, StaReport, load_sta, parse_sta_json, parse_sta_text


def build_document(provenance: dict, sta: StaReport | None = None,
                   area: AreaReport | None = None, area_source: dict | None = None,
                   flat_area: AreaReport | None = None, attributions=None) -> dict:
    """One report-records document. `area` gives `hier[]` (with `source=area_source` when it
    came from a different run than the paths); `flat_area` (or `area`) gives the summary area.
    `attributions` (from `attribute.attribute_paths`) fill each path's `attributed`."""
    summary: dict = {"wns_ps": None, "tns_ps": None, "area_um2": None, "ff_count": None}
    doc: dict = {"provenance": provenance}
    if sta is not None:
        summary.update(sta.summary())
        doc["paths"] = [p.to_record() for p in sta.paths]
        if attributions is not None:
            apply_attributions(doc["paths"], attributions)
    summ_area = flat_area or area
    if summ_area is not None:
        summary.update(summ_area.summary())
    if area is not None:
        hier = []
        for s in area.sections:
            r = s.to_record()
            if area_source is not None:
                r["source"] = area_source
            hier.append(r)
        doc["hier"] = hier
    doc["summary"] = summary
    return doc


__all__ = [
    "AreaReport", "AreaSection", "Attribution", "Attributor", "Endpoint",
    "apply_attributions", "attribute_paths", "PathCell", "RegBit", "StaPath", "StaReport",
    "build_document", "load_orfs_qor", "load_regs", "load_sta", "load_yosys_stat",
    "parse_regs", "parse_sta_json", "parse_sta_text", "parse_yosys_stat",
]
