import json
from pathlib import Path

import pytest

from fw.hdl.analysis.frontend.load import load
from fw.hdl.analysis.model import Design, build_design

from test_frontend_load import WB_DMA, WB_DMA_PARAMS

FIX = Path(__file__).parent.parent / "fixtures" / "sv"


@pytest.fixture(scope="module")
def hs():
    return build_design(load([FIX / "handshake.sv"], top="handshake"))


def _get(d, inst, side):
    m = [h for h in d.handshakes if h.instance == inst and h.side == side]
    assert len(m) == 1, m
    return m[0]


def test_pairs_found(hs):
    got = sorted((h.instance, h.side, h.valid, h.ready) for h in hs.handshakes)
    assert got == [("handshake.c0", "consumer", "in_valid", "in_ready"),
                   ("handshake.c1", "consumer", "in_valid", "in_ready"),
                   ("handshake.p0", "producer", "out_valid", "out_ready"),
                   ("handshake.p1", "producer", "out_valid", "out_ready")]
    assert all(h.name_hint for h in hs.handshakes)


def test_skid_like_producer_holds(hs):
    h = _get(hs, "handshake.p0", "producer")
    assert h.data == ["out_data"] and h.enabled_regs == ["out_data", "out_valid"]
    assert h.data_held_under_stall is True and h.valid_depends_on_ready_comb is False


def test_producer_overwrites_data(hs):
    h = _get(hs, "handshake.p1", "producer")
    assert h.data_held_under_stall is False and h.enabled_regs == ["out_valid"]


def test_ready_depends_on_valid(hs):
    h = _get(hs, "handshake.c0", "consumer")
    assert h.ready_depends_on_valid_comb is True and h.enabled_regs == ["q"]
    assert h.data_held_under_stall is None


def test_guards_recorded(hs):
    b = next(b for b in hs.blocks if b.id == "handshake.p1:12")
    assert b.guards == {"out_data": [[]], "out_valid": [["out_ready"]]}
    b = next(b for b in hs.blocks if b.id == "handshake.c0:24")
    assert b.expr == ["and", "in_valid", "in_ready"]


def test_round_trip(hs):
    d2 = Design.from_dict(json.loads(json.dumps(hs.to_dict())))
    assert d2.handshakes == hs.handshakes
    assert d2.blocks == hs.blocks


@pytest.mark.skipif(not WB_DMA.is_dir(), reason="wb_dma not fetched (ivpm update)")
def test_wb_dma_handshakes():
    files = sorted(str(p) for p in WB_DMA.glob("*.v") if p.name != "wb_dma_defines.v")
    ld = load(files, incdirs=[WB_DMA], top="wb_dma_top", params=WB_DMA_PARAMS,
              keyword_shim="1364-2001")
    d = build_design(ld)
    # wb_dma has no registered valid/ready stage; the structural rule only finds
    # register-file write enables (none name-hinted). Golden, to catch regressions.
    got = sorted((h.instance, h.side, h.valid, h.ready) for h in d.handshakes)
    assert got == [("wb_dma_top.u0", "producer", "pause_req", "wb_rf_we")] + [
        (f"wb_dma_top.u0.u{i}", "producer", "int", "wb_rf_we") for i in range(4)]
    assert not any(h.name_hint for h in d.handshakes)
