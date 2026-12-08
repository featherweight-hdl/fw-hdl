"""Boundary enumeration and labels (plan section 5 M4, spec section 5)."""
from pathlib import Path
from types import SimpleNamespace

import pytest

from fw.hdl.analysis.frontend.load import load
from fw.hdl.analysis.model import build_design
from fw.hdl.analysis.rank.boundaries import boundaries, enumerate_boundaries, label_boundaries

from test_frontend_load import WB_DMA, WB_DMA_PARAMS

FIX = Path(__file__).parent.parent / "fixtures" / "sv"


def _hs(black_box=()):
    return build_design(load([FIX / "handshake.sv"], top="handshake"), black_box=black_box)


def _by_id(bs):
    return {b.id: b for b in bs}


def test_enumerate_handshake_fixture():
    bs = _by_id(boundaries(_hs()))
    # the ready-only groups c0->p0 / c1->p1 fold into their forward boundaries
    assert sorted(bs) == [".->p0", ".->p1", "c0->.", "c1->.", "p0->c0", "p1->c1"]
    b = bs["p0->c0"]
    assert b.ports == [["out_data", "in_data"], ["out_valid", "in_valid"]]
    assert b.width == 9
    assert b.kind == "channel"
    assert b.handshake["ready_ports"] == ["in_ready", "out_ready"]
    assert [p for p in bs[".->p0"].ports] == [["din", "din"], ["go", "go"]]   # clk, rst_n dropped


def test_labels_structural():
    bs = _by_id(boundaries(_hs()))
    assert bs["p0->c0"].label == "handshake-shaped"
    assert bs["p0->c0"].evidence == [{"kind": "structural",
                                      "ref": "handshake:handshake.p0:out_valid/out_ready"}]
    assert bs["p1->c1"].label == "unknown"        # prod_bad drops data under stall
    assert bs[".->p0"].label == "unknown"         # no handshake
    assert "proven" not in {b.label for b in bs.values()}


def test_label_observed_and_proven():
    st = SimpleNamespace(instance="handshake.p0", side="producer", valid="tb.dut.p0.out_valid",
                         observed=True, data_held_under_stall_observed=True)
    bs = _by_id(boundaries(_hs(), stats=[st], facts={"p1->c1": [{"stmt": "x"}]}))
    assert bs["p0->c0"].label == "observed"
    assert bs["p1->c1"].label == "proven"
    # too few stalls: falls back to the structural label
    st.observed = False
    assert _by_id(boundaries(_hs(), stats=[st]))["p0->c0"].label == "handshake-shaped"


def test_black_box_is_unknown_even_with_facts():
    bs = _by_id(boundaries(_hs(black_box=["cons"]), facts={"p0->c0": [{"stmt": "x"}]}))
    assert bs["p0->c0"].black_box
    assert bs["p0->c0"].label == "unknown"


@pytest.fixture(scope="module")
def wb_dma_design():
    if not WB_DMA.is_dir():
        pytest.skip("wb_dma not fetched (ivpm update)")
    files = sorted(str(p) for p in WB_DMA.glob("*.v") if p.name != "wb_dma_defines.v")
    return build_design(load(files, incdirs=[WB_DMA], top="wb_dma_top", params=WB_DMA_PARAMS,
                             keyword_shim="1364-2001"))


def test_wb_dma(wb_dma_design):
    bs = boundaries(wb_dma_design)
    ids = [b.id for b in bs]
    # dma_req_i reaches u1 through `assign dma_req[ch_count-1:0] = dma_req_i;` in the top
    for i in (".->u1", "u1->.", "u0->u1", "u1->u2", "u2->u0", "u3->u4"):
        assert i in ids
    assert len(ids) == 22
    # no valid/ready pair in wb_dma holds data under stall: nothing above unknown
    assert {b.label for b in bs} == {"unknown"}
    assert [b.to_dict() for b in bs] == \
        [b.to_dict() for b in label_boundaries(enumerate_boundaries(wb_dma_design))]
