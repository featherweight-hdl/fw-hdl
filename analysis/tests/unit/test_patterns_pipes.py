"""Pipe patterns `valid_pipeline`, `credit_counter` (plan section 5 M3): fixtures, wb_dma."""
from pathlib import Path

import pytest

from fw.hdl.analysis.frontend.load import load
from fw.hdl.analysis.model import build_design
from fw.hdl.analysis.patterns import (PATTERNS, credit_counter, fixed_delay, match_all,
                                      valid_pipeline)

from test_frontend_load import WB_DMA, WB_DMA_PARAMS

FIX = Path(__file__).parent.parent / "fixtures" / "sv" / "patterns"
NAMES = {"valid_pipeline", "credit_counter"}


def test_registry():
    assert PATTERNS["valid_pipeline"] is valid_pipeline
    assert PATTERNS["credit_counter"] is credit_counter


def test_reg_reads_per_register():
    # one always block writes v1..v3: each register's sources are its own
    d = build_design(load([FIX / "pipes_pos.sv"], top="pp_top"))
    [b] = [b for b in d.blocks_of("pp_top.uv") if "v2" in b.reg_writes]
    assert b.reg_reads["v2"] == ["rst", "v1"]
    assert b.reg_reads["v1"] == ["i_valid", "rst"]


def test_positive():
    d = build_design(load([FIX / "pipes_pos.sv"], top="pp_top"))
    vc, vp = valid_pipeline.match(d)
    assert vp.instances == ["pp_top.uv"]
    assert vp.params == {"head": "pp_top.i_valid",
                         "valids": ["pp_top.uv.v1", "pp_top.uv.v2", "pp_top.uv.v3"],
                         "lanes": [["pp_top.uv.d1"], ["pp_top.uv.d2"], ["pp_top.uv.d3"]],
                         "N": 3, "width": 16}
    assert vc.instances == ["pp_top.uc"]
    assert vc.params["N"] == 2 and vc.params["width"] == 8
    assert vc.params["lanes"] == [["pp_top.uc.d1"], ["pp_top.uc.out_d"]]
    # the ungated data lane d1 -> out_d is read by pp_top.last, but a valid travels with it
    assert fixed_delay.match(d) == []
    [c] = credit_counter.match(d)
    assert c.instances == ["pp_top.ucr"]
    assert c.params["counter"] == "pp_top.ucr.credits" and c.params["width"] == 4
    assert c.params["events"] == ["pp_top.ucr.credit_ret", "pp_top.ucr.send"]
    assert c.confidence == 0.6


def test_negative():
    # stalled pipeline, valid-less delay line, FIFO occupancy count, up-only counter
    d = build_design(load([FIX / "pipes_neg.sv"], top="pn_top"))
    assert match_all(d, names=NAMES) == []
    # 1-stage valid pipeline (below MIN_STAGES)
    d = build_design(load([FIX / "buffers_neg.sv"], top="bn_top"))
    assert match_all(d, names=NAMES | {"fixed_delay"}) == []


@pytest.fixture(scope="module")
def wb_dma_design():
    if not WB_DMA.is_dir():
        pytest.skip("wb_dma not fetched (ivpm update)")
    files = sorted(str(p) for p in WB_DMA.glob("*.v") if p.name != "wb_dma_defines.v")
    return build_design(load(files, incdirs=[WB_DMA], top="wb_dma_top", params=WB_DMA_PARAMS,
                             keyword_shim="1364-2001"))


def test_wb_dma_quiet(wb_dma_design):
    # no expected.yaml region names a valid pipeline or a credit counter
    assert match_all(wb_dma_design, names=NAMES) == []
