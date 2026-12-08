"""Pattern `cross_boundary_waste` (plan section 5 M3): copy, stage_stage, fifo_fifo; wb_dma."""
from pathlib import Path

import pytest

from fw.hdl.analysis.frontend.load import load
from fw.hdl.analysis.model import build_design
from fw.hdl.analysis.patterns import PATTERNS, cross_boundary_waste

from test_frontend_load import WB_DMA, WB_DMA_PARAMS

FIX = Path(__file__).parent.parent / "fixtures" / "sv" / "patterns"


def test_registry():
    assert PATTERNS["cross_boundary_waste"] is cross_boundary_waste


def test_positive():
    d = build_design(load([FIX / "waste_pos.sv"], top="wsp_top"))
    ms = {m.params["form"]: m for m in cross_boundary_waste.match(d)}
    assert sorted(ms) == ["copy", "fifo_fifo", "stage_stage"]
    assert ms["copy"].params["pairs"] == [["wsp_top.us.q_r", "wsp_top.ud.r"]]
    assert ms["copy"].params["hops"] == 2          # out of us, into ud
    assert ms["copy"].confidence == 0.5
    assert ms["stage_stage"].params["stages"] == ["wsp_top.s1", "wsp_top.s2"]
    assert ms["stage_stage"].params["width"] == 32
    assert ms["fifo_fifo"].params["fifos"] == ["wsp_top.f1", "wsp_top.f2"]
    assert ms["fifo_fifo"].params["ports"] == ["din"]


def test_negative():
    # copy through an add in the parent, an enabled copy, a copy inside one instance,
    # a single handshake stage
    d = build_design(load([FIX / "waste_neg.sv"], top="wsn_top"))
    assert cross_boundary_waste.match(d) == []


@pytest.fixture(scope="module")
def wb_dma_design():
    if not WB_DMA.is_dir():
        pytest.skip("wb_dma not fetched (ivpm update)")
    files = sorted(str(p) for p in WB_DMA.glob("*.v") if p.name != "wb_dma_defines.v")
    return build_design(load(files, incdirs=[WB_DMA], top="wb_dma_top", params=WB_DMA_PARAMS,
                             keyword_shim="1364-2001"))


def test_wb_dma_quiet(wb_dma_design):
    # wb_dma has no back-to-back handshake stages or FIFOs. The two near copies are logic:
    # de `chunk_0 <= (txsz[24:16] == 0)` reads a slice of ch_sel's txsz, and inc30r
    # `out_r <= in[..] + 1` slices and adds; both are rejected as not plain copies.
    assert cross_boundary_waste.match(wb_dma_design) == []
