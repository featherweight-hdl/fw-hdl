"""`recurrence` pattern (plan section 5 M3): positive and near-miss fixtures, wb_dma loosely."""
from pathlib import Path

import pytest

from fw.hdl.analysis.frontend.load import load
from fw.hdl.analysis.model import Design, build_design
from fw.hdl.analysis.patterns import PATTERNS, Match, match_all

from test_frontend_load import WB_DMA, WB_DMA_PARAMS

FIX = Path(__file__).parent.parent / "fixtures" / "sv" / "patterns"


def _by_sig(ms):
    return {m.signals[0]: m for m in ms if m.pattern == "recurrence"}


def test_registry():
    assert "recurrence" in PATTERNS


def test_positive():
    d = build_design(load([FIX / "recurrence_pos.sv"], top="rec_pos"))
    ms = _by_sig(match_all(d))
    assert sorted(ms) == ["rec_pos.a.acc", "rec_pos.c.count", "rec_pos.f.s"]
    acc = ms["rec_pos.a.acc"]
    assert acc.params == {"width": 16, "depth": 0, "op_width": 16, "ops": ["+"]}
    assert acc.instances == ["rec_pos.a"]
    cnt = ms["rec_pos.c.count"]
    assert (cnt.params["width"], cnt.params["depth"], cnt.params["op_width"]) == (16, 1, 16)
    assert len(cnt.blocks) == 2          # the seq block and the `nxt` adder
    fb = ms["rec_pos.f.s"]
    assert (fb.params["depth"], fb.params["op_width"]) == (2, 0)
    assert fb.confidence < acc.confidence
    assert all(e["kind"] == "structural" for m in ms.values() for e in m.evidence)


def test_negative():
    d = build_design(load([FIX / "recurrence_neg.sv"], top="rec_neg"))
    assert "rec_neg.hold" in d.cones["rec_neg.hold"].leaves   # self-loop, but trivial
    assert "rec_neg.cnt8" in d.cones["rec_neg.cnt8"].leaves   # 8-bit, one block
    assert _by_sig(match_all(d)) == {}


def test_control_loop_is_not_a_recurrence():
    d = build_design(load([FIX / "recurrence_ctl.sv"], top="rec_ctl"))
    flag = next(b for b in d.blocks if b.kind == "seq" and "flag" in b.reg_writes)
    assert "set_ok" in flag.reg_reads["flag"]            # the enable reads the loop
    assert "set_ok" not in flag.reg_data_reads["flag"]   # the written value does not
    assert "rd" not in flag.reg_data_reads["flag"]
    assert "rec_ctl.flg.flag" in d.cones["rec_ctl.flg.flag"].leaves   # a loop, via enables
    ms = _by_sig(match_all(d))
    assert sorted(ms) == ["rec_ctl.tg.tgl"]
    assert ms["rec_ctl.tg.tgl"].params["depth"] == 2


def test_match_round_trip_and_design_json():
    d = build_design(load([FIX / "recurrence_pos.sv"], top="rec_pos"))
    m = match_all(d)[0]
    assert Match.from_dict(m.to_dict()) == m
    d2 = Design.from_dict(d.to_dict())       # Block.arith survives JSON
    assert _by_sig(match_all(d2)).keys() == _by_sig(match_all(d)).keys()


@pytest.mark.skipif(not WB_DMA.is_dir(), reason="wb_dma not fetched (ivpm update)")
def test_wb_dma_engine_counters():
    files = sorted(str(p) for p in WB_DMA.glob("*.v") if p.name != "wb_dma_defines.v")
    d = build_design(load(files, incdirs=[WB_DMA], top="wb_dma_top", params=WB_DMA_PARAMS,
                          keyword_shim="1364-2001"))
    ms = _by_sig(match_all(d))
    # loose: the engine's address counter is a wide arithmetic recurrence
    m = ms["wb_dma_top.u2.adr0_cnt"]
    assert m.params["width"] == 30 and m.params["op_width"] > 8
