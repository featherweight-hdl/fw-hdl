"""Poor-fit classifiers `mmio_regfile` and `glue` (plan section 5 M3): fixtures, wb_dma."""
from pathlib import Path

import pytest
import yaml

from fw.hdl.analysis.frontend.load import load
from fw.hdl.analysis.model import build_design
from fw.hdl.analysis.patterns import PATTERNS, Match, glue, match_all, mmio_regfile

from test_frontend_load import WB_DMA, WB_DMA_PARAMS

FIX = Path(__file__).parent.parent / "fixtures" / "sv" / "patterns"
EXPECTED = Path(__file__).parent.parent / "wb_dma" / "expected.yaml"


def test_registry():
    assert "mmio_regfile" in PATTERNS and "glue" in PATTERNS


def test_mmio_regfile_positive():
    d = build_design(load([FIX / "poor_fit_pos.sv"], top="pf_pos"))
    ms = match_all(d, ["mmio_regfile"])
    assert len(ms) == 1
    m = ms[0]
    assert m.instances == ["pf_pos.rf"]
    assert m.params["address"] == "pf_pos.rf.adr" and m.params["data"] == "pf_pos.rf.din"
    # decoded through a named enable (base_we) and inline (we && adr == ..)
    assert m.params["registers"] == ["pf_pos.rf.base", "pf_pos.rf.ctrl", "pf_pos.rf.len",
                                     "pf_pos.rf.mask"]
    assert m.params["read_mux"] and m.confidence == 0.8
    assert Match.from_dict(m.to_dict()) == m


def test_glue_positive():
    d = build_design(load([FIX / "poor_fit_pos.sv"], top="pf_pos"))
    ms = match_all(d, ["glue"])
    assert [(m.instances, m.params["module"], m.params["count"]) for m in ms] == \
        [(["pf_pos.pa", "pf_pos.pb"], "pf_par", 2)]            # siblings folded


def test_negative(monkeypatch):
    d = build_design(load([FIX / "poor_fit_neg.sv"], top="pf_neg"))
    assert match_all(d, ["mmio_regfile", "glue"]) == []
    # each near miss fails on one rule only
    monkeypatch.setattr(mmio_regfile, "MIN_REGS", 3)
    assert [m.instances for m in match_all(d, ["mmio_regfile"])] == [["pf_neg.ur"]]
    monkeypatch.setattr(mmio_regfile, "MIN_REGS", 4)
    monkeypatch.setattr(mmio_regfile, "MIN_ADDR", 1)
    assert [m.instances for m in match_all(d, ["mmio_regfile"])] == [["pf_neg.ul"]]
    monkeypatch.setattr(glue, "MAX_BITS", 65)
    assert [m.instances for m in match_all(d, ["glue"])] == [["pf_neg.uw"]]


@pytest.mark.skipif(not WB_DMA.is_dir(), reason="wb_dma not fetched (ivpm update)")
def test_wb_dma_mmio_regfile():
    files = sorted(str(p) for p in WB_DMA.glob("*.v") if p.name != "wb_dma_defines.v")
    d = build_design(load(files, incdirs=[WB_DMA], top="wb_dma_top", params=WB_DMA_PARAMS,
                          keyword_shim="1364-2001"))
    want = {f"wb_dma_top.{i}" for e in yaml.safe_load(EXPECTED.read_text())["poor_fit"]
            if e["classifier"] == "mmio_regfile" for i in e["instances"]}
    ms = match_all(d, ["mmio_regfile"])
    # disabled channels (CH_EN = 0, u0.u4-u30) have only dead decode paths
    assert {m.instances[0] for m in ms} == want
    by = {m.instances[0]: m for m in ms}
    assert by["wb_dma_top.u0"].params["read_mux"]               # wb_rf_dout case(wb_rf_adr)
    assert by["wb_dma_top.u0.u0"].params["count"] >= 8
    assert match_all(d, ["glue"]) == []
