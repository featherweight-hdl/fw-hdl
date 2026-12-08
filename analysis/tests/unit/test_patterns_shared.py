"""Shared patterns `replicated_logic`, `shared_state` (plan section 5 M3): fixtures, wb_dma."""
from pathlib import Path

import pytest

from fw.hdl.analysis.frontend.load import load
from fw.hdl.analysis.model import build_design
from fw.hdl.analysis.patterns import (PATTERNS, match_all, multi_writer, replicated_logic,
                                      shared_state)
from fw.hdl.analysis.reports.area import load_yosys_stat

from test_frontend_load import WB_DMA, WB_DMA_PARAMS

FIX = Path(__file__).parent.parent / "fixtures" / "sv" / "patterns"
REPORTS = Path(__file__).parent.parent / "fixtures" / "reports" / "wb_dma"
NAMES = {"replicated_logic", "shared_state"}


def test_registry():
    assert PATTERNS["replicated_logic"] is replicated_logic
    assert PATTERNS["shared_state"] is shared_state


def test_positive():
    d = build_design(load([FIX / "shared_pos.sv"], top="sp_top"))
    [r] = replicated_logic.match(d)
    assert r.instances == ["sp_top.urep.c0", "sp_top.urep.c1", "sp_top.urep.c2"]
    assert r.params == {"module": "sp_cell", "count": 3, "fraction": 0.75,
                        "measure": "bits", "size": 8}
    assert r.confidence == 0.6
    g, x = shared_state.match(d)
    assert g.instances == ["sp_top.ug"]
    assert g.params["form"] == "guarded" and g.params["state"] == ["sp_top.ug.st"]
    assert len(g.params["writers"]) == 2
    # ordered by a select: not the unordered negative
    assert multi_writer.match(d) == []
    assert x.instances == ["sp_top.urf"]
    assert x.params == {"form": "cross_module", "module": "sp_rf", "count": 1,
                        "state": ["r"], "agents": ["sp_top.ubus", "sp_top.ueng"]}


def test_negative():
    # one copy; small copies under a wide parent; unguarded writers; one agent
    d = build_design(load([FIX / "shared_neg.sv"], top="sn_top"))
    assert match_all(d, names=NAMES) == []
    [m] = multi_writer.match(d)
    assert m.instances == ["sn_top.umw"]


@pytest.fixture(scope="module")
def wb_dma_design():
    if not WB_DMA.is_dir():
        pytest.skip("wb_dma not fetched (ivpm update)")
    files = sorted(str(p) for p in WB_DMA.glob("*.v") if p.name != "wb_dma_defines.v")
    return build_design(load(files, incdirs=[WB_DMA], top="wb_dma_top", params=WB_DMA_PARAMS,
                             keyword_shim="1364-2001"))


CHANNELS = [f"wb_dma_top.u0.u{i}" for i in range(4)]


def test_wb_dma_replicated(wb_dma_design):
    area = replicated_logic.area_by_path(wb_dma_design,
                                         load_yosys_stat(REPORTS / "ref_area.txt"))
    [m] = replicated_logic.match(wb_dma_design, area=area)
    assert m.instances == CHANNELS
    assert m.params["module"] == "wb_dma_ch_rf" and m.params["measure"] == "area"


def test_wb_dma_shared(wb_dma_design):
    # the channel registers are written by the bus decode and by the engine's write-back
    [m] = shared_state.match(wb_dma_design)
    assert m.params["form"] == "cross_module"
    assert m.instances == CHANNELS
    assert "ch_csr_r" in m.params["state"]
