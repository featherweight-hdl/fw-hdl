"""report.json from `survey` (plan section 5 M4 "Outputs"): schema-valid and byte-identical."""
import json
from pathlib import Path

import pytest
import yaml

from fw.hdl.analysis.cli import main
from fw.hdl.analysis.emit.candidates import build_annotations, build_contracts, write_candidates
from fw.hdl.analysis.emit.markdown import render_markdown
from fw.hdl.analysis.emit.report import build_report, dumps, write_report
from fw.hdl.analysis.frontend.load import load
from fw.hdl.analysis.model import build_design
from fw.hdl.analysis.schemas import validate

from test_frontend_load import WB_DMA, WB_DMA_PARAMS

PAT = Path(__file__).parent.parent / "fixtures" / "sv" / "patterns"
FIX = Path(__file__).resolve().parents[1] / "fixtures" / "reports" / "wb_dma"
wb = pytest.mark.skipif(not WB_DMA.is_dir(), reason="wb_dma not fetched (ivpm update)")


def test_no_reports(tmp_path):
    d = build_design(load([PAT / "arbiter_pos.sv"], top="arb_pos"))
    rep = build_report(d)
    validate("report", json.loads(dumps(rep)))
    assert rep["paths"] == [] and rep["findings"] == []
    assert [p["value"] for p in rep["shape_priors"] if p["kind"] == "arbitration"]
    assert all(m["detail"]["payoff_source"] == "neutral" for m in rep["matches"])
    assert [m["rank"] for m in rep["matches"]] == list(range(len(rep["matches"])))
    a = write_report(rep, tmp_path / "a.json").read_bytes()
    b = write_report(build_report(d), tmp_path / "b.json").read_bytes()
    assert a == b
    md = render_markdown(json.loads(a), d)
    assert md == render_markdown(json.loads(b), d)
    assert "## Top findings (0 of 0)" in md and "## Shape priors" in md
    assert "arbiter_pos.sv:" in md                  # Block ids shown as file:line


def _survey(out: Path) -> bytes:
    files = sorted(str(p) for p in WB_DMA.glob("*.v") if p.name != "wb_dma_defines.v")
    argv = ["survey", *files, "--top", "wb_dma_top", "-I", str(WB_DMA),
            "--keyword-shim", "1364-2001",
            *[a for k, v in WB_DMA_PARAMS.items() for a in ("-G", f"{k}={v}")],
            "--sta-report", str(FIX / "ref_sta.txt"), "--regs", str(FIX / "ref_regs.txt"),
            "--area-report", str(FIX / "ref_area.txt"), "-o", str(out)]
    assert main(argv) == 0
    return (out / "report.json").read_bytes() + b"\0" + (out / "report.md").read_bytes()


def _candidates(out: Path) -> bytes:
    files = [out / "fw_hdl_annotations.yaml", *sorted((out / "contracts").glob("*.yaml"))]
    return b"\0".join(f.name.encode() + b"\n" + f.read_bytes() for f in files)


@wb
def test_wb_dma_survey_deterministic(tmp_path):
    a, b = _survey(tmp_path / "a"), _survey(tmp_path / "b")
    assert a == b                                   # report.json and report.md
    assert _candidates(tmp_path / "a") == _candidates(tmp_path / "b")
    a, md = a.split(b"\0")
    md = md.decode()
    rep = json.loads(a)
    validate("report", rep)
    assert str(tmp_path) not in a.decode()          # no absolute paths in provenance
    kinds = rep["summary"]["findings"]
    assert kinds["unattributed_hot_path"] == 1 and "recurrence_on_critical_path" not in kinds
    assert rep["summary"]["paths"] == 140 and rep["summary"]["boundaries"] == 22
    # findings cite matches by key; every cited key exists
    keys = {m["key"] for m in rep["matches"]}
    assert all(k in keys for f in rep["findings"] for k in f["matches"])
    assert all(p["match"] in keys for p in rep["shape_priors"])
    assert rep["matches"][0]["match"]["pattern"] == "held_read"
    for h in ("## Summary", "## Top findings (3 of 3)", "## Top positive matches (10 of 21)",
              "## Negative markers", "## Poor fit", "## Unattributed hot paths",
              "## Shape priors", "## Boundaries"):
        assert h in md, h
    assert "### critical_path_at_boundary:0" in md and "`core_clock:90`" in md
    assert "`wb_dma_ch_rf.v:306`" in md             # match cited at file:line
    assert "`cycle_counted:.dma_ack_o`" in md
    assert "- unknown: 22" in md


@wb
def test_wb_dma_candidates(tmp_path):
    _survey(tmp_path)
    rep = json.loads((tmp_path / "report.json").read_text())
    ann = yaml.safe_load((tmp_path / "fw_hdl_annotations.yaml").read_text())
    validate("annotation", ann)
    assert ann["wb_dma_ch_rf"]["region"] == "shared_state:wb_dma_top.u0.u0.ch_adr0_r"
    assert ann["wb_dma_de"]["region"] == "recurrence:wb_dma_top.u2.adr0_cnt"
    assert all(a["role"] == "candidate" for a in ann.values())
    assert "wb_dma_top" not in ann
    names = sorted(p.name for p in (tmp_path / "contracts").iterdir())
    assert names == ["wb_dma_ch_sel.contract.yaml", "wb_dma_rf.contract.yaml"]
    for n, (mod, bid) in {"wb_dma_rf": ("wb_dma_rf", "u2->u0"),
                          "wb_dma_ch_sel": ("wb_dma_ch_sel", "u2->u1")}.items():
        c = yaml.safe_load((tmp_path / "contracts" / f"{n}.contract.yaml").read_text())
        validate("contract", c)
        assert ann[mod]["contract"] == f"contracts/{n}.contract.yaml"
        (b,) = c["boundaries"]
        assert b["id"] == f"wb_dma_de->{mod}" and b["label"] == "unknown"
        assert "facts" not in b and b["negative"] is None
        # evidence cites the report boundary and the finding that names it
        refs = [e["ref"] for e in b["evidence"]]
        bi = int(refs[0].rsplit("/", 1)[1])
        assert rep["boundaries"][bi]["id"] == bid
        fi = int([r for r in refs if "/findings/" in r][0].rsplit("/", 1)[1])
        assert rep["findings"][fi]["boundary"] == bid
    assert "dma_busy" in c["boundaries"][0]["signals"]


def test_candidates_no_reports(tmp_path):
    d = build_design(load([PAT / "arbiter_pos.sv"], top="arb_pos"))
    rep = json.loads(dumps(build_report(d)))
    assert build_contracts(rep, d) == {}
    ann = build_annotations(rep, d)
    validate("annotation", ann)
    assert ann == {"rr_arb": {"role": "candidate", "region": "arbiter:arb_pos.ua.gnt"}}
    assert all("contract" not in a for a in ann.values())
    paths = write_candidates(rep, d, tmp_path)
    assert [p.name for p in paths] == ["fw_hdl_annotations.yaml"]
    assert yaml.safe_load(paths[0].read_text()) == ann
    assert paths[0].read_bytes() == write_candidates(rep, d, tmp_path / "b")[0].read_bytes()
