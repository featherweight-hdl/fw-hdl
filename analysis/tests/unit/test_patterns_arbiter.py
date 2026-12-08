"""`arbiter` and `wide_mux` patterns (plan section 5 M3): fixtures, wb_dma loosely."""
from pathlib import Path

import pytest

from fw.hdl.analysis.frontend.load import load
from fw.hdl.analysis.model import build_design
from fw.hdl.analysis.patterns import PATTERNS, Match, arbiter, match_all, wide_mux

from test_frontend_load import WB_DMA, WB_DMA_PARAMS

FIX = Path(__file__).parent.parent / "fixtures" / "sv" / "patterns"


def test_registry():
    assert "arbiter" in PATTERNS and "wide_mux" in PATTERNS


def test_cond_reads():
    d = build_design(load([FIX / "arbiter_pos.sv"], top="arb_pos"))
    nb = [b for b in d.blocks_of("arb_pos.ua") if b.kind == "comb" and "nxt" in
          {a.signal for a in b.writes}][0]
    assert nb.cond_reads == {"advance": [], "gnt": [], "req": [0, 1, 2, 3]}


def test_arbiter_positive():
    d = build_design(load([FIX / "arbiter_pos.sv"], top="arb_pos"))
    ms = match_all(d, ["arbiter"])
    assert len(ms) == 1
    m = ms[0]
    assert m.instances == ["arb_pos.ua", "arb_pos.ub"]          # siblings folded
    assert m.signals == ["arb_pos.ua.gnt", "arb_pos.ub.gnt"]
    assert m.params["requests"] == 4 and m.params["width"] == 2
    assert m.params["kind"] == "round_robin" and m.params["count"] == 2
    assert m.confidence == 0.9
    assert Match.from_dict(m.to_dict()) == m


def test_wide_mux_positive():
    d = build_design(load([FIX / "arbiter_pos.sv"], top="arb_pos"))
    ms = match_all(d, ["wide_mux"])
    assert len(ms) == 1
    m = ms[0]
    assert m.instances == ["arb_pos"] and m.signals == ["arb_pos.q"]
    assert m.params["inputs"] == 4 and m.params["width"] == 32
    assert m.params["select_registers"] == ["arb_pos.ua.gnt"]
    assert m.params["from_arbiter"] and m.confidence == 0.8     # no name hint on `ga`


def test_negative(monkeypatch):
    d = build_design(load([FIX / "arbiter_neg.sv"], top="arb_neg"))
    assert match_all(d, ["arbiter", "wide_mux"]) == []
    # each near miss fails on one rule only
    monkeypatch.setattr(wide_mux, "MIN_INPUTS", 3)
    assert [m.signals for m in match_all(d, ["wide_mux"])] == [["arb_neg.qb"]]
    monkeypatch.setattr(wide_mux, "MIN_INPUTS", 4)
    monkeypatch.setattr(wide_mux, "MIN_WIDTH", 8)
    assert [m.signals for m in match_all(d, ["wide_mux"])] == [["arb_neg.qc"]]


def test_registered_encoder():
    d = build_design(load([FIX / "arbiter_enc.sv"], top="arb_enc"))
    (m,) = match_all(d, ["arbiter"])
    assert m.signals == ["arb_enc.top"]
    assert (m.params["kind"], m.params["requests"], m.params["width"]) == ("priority", 3, 2)
    assert m.params["request_vector"] == "arb_enc.req"


@pytest.mark.skipif(not WB_DMA.is_dir(), reason="wb_dma not fetched (ivpm update)")
def test_wb_dma_arbiter():
    files = sorted(str(p) for p in WB_DMA.glob("*.v") if p.name != "wb_dma_defines.v")
    d = build_design(load(files, incdirs=[WB_DMA], top="wb_dma_top", params=WB_DMA_PARAMS,
                          keyword_shim="1364-2001"))
    # loose (expected.yaml top_findings `arbiter`, region u1): the per-priority
    # wb_dma_ch_arb round-robins, folded into one match, and the registered priority encoder
    # (wb_dma_ch_pri_enc) that picks the highest requesting priority level
    m, enc = sorted(match_all(d, ["arbiter"]), key=lambda x: x.params["kind"], reverse=True)
    assert enc.signals == ["wb_dma_top.u1.u0.pri_out2"]
    assert (enc.params["kind"], enc.params["requests"], enc.params["width"]) == ("priority", 7, 3)
    assert all(p.startswith("wb_dma_top.u1.") for p in m.instances)
    assert m.params["module"] == "wb_dma_ch_arb" and m.params["kind"] == "round_robin"
    assert m.params["requests"] == 31
    # the channel-config mux in u1 is steered (through ch_sel) by the arbiter grants
    mux = {x.instances[0]: x for x in match_all(d, ["wide_mux"])}
    u1 = mux["wb_dma_top.u1"]
    assert u1.params["from_arbiter"]
    assert "wb_dma_top.u1.ch_sel_r" in u1.params["select_registers"]
    assert {"csr", "pointer", "adr0", "adr1"} <= set(u1.params["outputs"])
    assert u1.confidence == max(x.confidence for x in mux.values())
