"""`held_read` pattern (plan section 5 M3): positive and near-miss fixtures, wb_dma loosely."""
from pathlib import Path

import pytest

from fw.hdl.analysis.frontend.load import load
from fw.hdl.analysis.model import build_design
from fw.hdl.analysis.patterns import PATTERNS, Match, held_read, match_all

from test_frontend_load import WB_DMA, WB_DMA_PARAMS

FIX = Path(__file__).parent.parent / "fixtures" / "sv" / "patterns"


def _held(d):
    return {m.instances[-1]: m for m in match_all(d, ["held_read"])}


def test_registry():
    assert "held_read" in PATTERNS


def test_positive():
    d = build_design(load([FIX / "held_read_pos.sv"], top="hr_pos"))
    ms = _held(d)
    assert list(ms) == ["hr_pos.eng"]
    m = ms["hr_pos.eng"]
    assert m.instances == ["hr_pos.regs", "hr_pos.eng"]
    assert m.signals == ["hr_pos.eng.base", "hr_pos.eng.len"]
    assert m.params["width"] == 48
    assert m.params["registers"] == ["hr_pos.regs.base", "hr_pos.regs.len"]
    assert m.params["shared"] == []
    assert m.confidence == 0.7                      # busy hint, no write-back
    assert Match.from_dict(m.to_dict()) == m


def test_negative(monkeypatch):
    d = build_design(load([FIX / "held_read_neg.sv"], top="hr_neg"))
    assert _held(d) == {}
    # The narrow case fails on width only; the gated case fails on gating.
    monkeypatch.setattr(held_read, "MIN_WIDTH", 16)
    assert list(_held(d)) == ["hr_neg.eb"]


@pytest.mark.skipif(not WB_DMA.is_dir(), reason="wb_dma not fetched (ivpm update)")
def test_wb_dma_held_config():
    files = sorted(str(p) for p in WB_DMA.glob("*.v") if p.name != "wb_dma_defines.v")
    d = build_design(load(files, incdirs=[WB_DMA], top="wb_dma_top", params=WB_DMA_PARAMS,
                          keyword_shim="1364-2001"))
    ms = _held(d)
    # loose (expected.yaml held_config): the engine u2 reads the rf's channel config live
    m = ms["wb_dma_top.u2"]
    assert "wb_dma_top.u0" in m.instances
    for p in ("csr", "pointer", "txsz", "adr0", "adr1", "am0", "am1"):
        assert f"wb_dma_top.u2.{p}" in m.signals
    assert m.params["width"] >= 171
    assert m.params["shared"]                       # the engine writes back csr/adr/txsz
    assert m.confidence == max(x.confidence for x in ms.values())
    # only the outermost reader is reported (no u1.uN arbiters, no u0.uN channels)
    assert all(k.count(".") == 1 for k in ms)
