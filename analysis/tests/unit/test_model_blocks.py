import json
from pathlib import Path

import pytest

from fw.hdl.analysis.frontend.load import load
from fw.hdl.analysis.model import Design, Reset, build_design

from test_frontend_load import WB_DMA, WB_DMA_PARAMS

FIX = Path(__file__).parent.parent / "fixtures" / "sv"


@pytest.fixture(scope="module")
def regs():
    return build_design(load([FIX / "regs.sv"], top="regs"))


def _blk(d, line):
    return next(b for b in d.blocks if b.src.line == line)


def test_register_inference(regs):
    assert regs.signals["regs"] == {"bad": "mixed", "c": "wire", "k": "reg", "l": "latch",
                                    "m": "wire", "q": "reg", "s": "reg", "w": "wire"}
    assert any("regs.bad written in both" in x for x in regs.diagnostics)


def test_block_kinds_and_accesses(regs):
    b = _blk(regs, 5)
    assert (b.proc, b.kind, b.clock, b.clock_edge) == ("always", "seq", "clk", "posedge")
    assert b.reg_writes == ["q"] and {a.signal for a in b.reads} == {"rst_n", "en", "d"}
    assert _blk(regs, 8).proc == "assign" and _blk(regs, 8).kind == "comb"
    assert _blk(regs, 10).kind == "comb"      # default assignment first
    assert _blk(regs, 12).kind == "latch" and _blk(regs, 12).latch_writes == ["l"]
    assert _blk(regs, 14).kind == "comb"      # case with default
    assert _blk(regs, 16).proc == "always_ff" and _blk(regs, 16).resets == []


def test_resets(regs):
    assert _blk(regs, 5).resets == [Reset("rst_n", "async", "low")]
    assert _blk(regs, 7).resets == [Reset("srst", "sync", "high")]
    cr = regs.clock_resets["regs"]
    assert cr.clocks == ["clk"] and len(cr.resets) == 2


def test_round_trip(regs):
    back = Design.from_dict(json.loads(json.dumps(regs.to_dict())))
    assert back == regs


@pytest.mark.skipif(not WB_DMA.is_dir(), reason="wb_dma not fetched (ivpm update)")
def test_wb_dma_blocks():
    files = sorted(str(p) for p in WB_DMA.glob("*.v") if p.name != "wb_dma_defines.v")
    ld = load(files, incdirs=[WB_DMA], top="wb_dma_top", params=WB_DMA_PARAMS,
              keyword_shim="1364-2001")
    d = build_design(ld)
    assert set(d.body_of) == set(d.instances) - {"wb_dma_top.u3", "wb_dma_top.u4"}
    assert not [x for x in d.diagnostics if x.startswith("error")]
    clocks = {c for cr in d.clock_resets.values() for c in cr.clocks}
    resets = {(r.signal, r.kind) for cr in d.clock_resets.values() for r in cr.resets}
    # source: 85 `always @(posedge clk)` (no sync reset) + 19 with `negedge rst`
    assert clocks == {"clk"} and resets == {("rst", "async")}
    assert all(r.active == "low" for cr in d.clock_resets.values() for r in cr.resets)
    assert len(d.blocks) == 2372                # 2367 + 5 net declaration initializers
    regs = {k: sum(1 for v in s.values() if v == "reg") for k, s in d.signals.items()}
    # enabled channels (ch0..3) have 26 registers, disabled slots 18
    assert regs["wb_dma_top.u0.u0"] == 26 and regs["wb_dma_top.u0.u4"] == 18
    assert regs["wb_dma_top.u2"] == 20 and sum(regs.values()) == 638  # per analyzed body, not per instance


def test_two_process():
    # functions are not blocks (they crashed the analysis), a net declaration initializer
    # is an assign block, and the clocked register's guards compose through `busy_next`
    d = build_design(load([FIX / "two_process.sv"], top="two_process"))
    assert {b.proc for b in d.blocks} == {"assign", "always"}
    idle = _blk(d, 9)
    assert (idle.proc, idle.kind, idle.expr) == ("assign", "comb", ["not", "busy_reg"])
    assert [a.signal for a in idle.writes] == ["idle"]
    comb = _blk(d, 12)
    assert comb.exprs["load"] == ["or", ["and", ["and", "idle", "go"], True],
                                  ["and", ["not", ["and", "idle", "go"]], False]]
    seq = _blk(d, 17)
    assert seq.resets == [Reset("rst", "sync", "high")]
    assert seq.guards["busy_reg"] == [["rst"], [["not", "rst"]]]
    assert seq.next_guards["busy_reg"] == [
        ["rst"], [["not", "rst"], ["and", "idle", "go"]],
        [["not", "rst"], ["not", ["and", "idle", "go"]], "stop"]]
    assert seq.hold_guards()["busy_reg"] == seq.next_guards["busy_reg"]
    assert seq.loads == {"busy_reg": "busy_next"}
    assert "d_reg" not in seq.next_guards and "d_reg" not in seq.loads
    # `idle` is a function of `busy_next` only through `busy_reg`: no register relation
    assert d.wire_exprs("two_process")["idle"] == ["not", "busy_reg"]


def test_reset_last():
    d = build_design(load([FIX / "two_process.sv"], top="reset_last"))
    [b] = [b for b in d.blocks if b.kind == "seq"]
    assert b.resets == [Reset("rst", "sync", "high")]
    assert b.loads == {"v": "en"}
