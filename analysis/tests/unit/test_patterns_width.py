"""Width pattern `width_conv` (plan section 5 M3): model `Block.reshape`, fixtures, wb_dma."""
from pathlib import Path

import pytest

from fw.hdl.analysis.frontend.load import load
from fw.hdl.analysis.model import Design, build_design
from fw.hdl.analysis.patterns import PATTERNS, width_conv

from test_frontend_load import WB_DMA, WB_DMA_PARAMS

FIX = Path(__file__).parent.parent / "fixtures" / "sv" / "patterns"


def test_registry():
    assert PATTERNS["width_conv"] is width_conv


def test_reshape_model():
    d = build_design(load([FIX / "width_pos.sv"], top="wp_top"))
    [b] = [b for b in d.blocks_of("wp_top.ub") if b.reshape]
    assert b.reshape == [{"kind": "fanout", "width": 32, "src": "be", "bits": [0, 1, 2, 3]}]
    d2 = Design.from_dict(d.to_dict())       # Block.reshape survives JSON
    assert [b.reshape for b in d2.blocks_of("wp_top.us") if b.reshape] == \
        [[{"kind": "shift", "op": "<<", "width": 32, "reads": ["d"], "amount": ["sh"]}]]


def test_positive():
    d = build_design(load([FIX / "width_pos.sv"], top="wp_top"))
    ms = {m.instances[0]: m for m in width_conv.match(d)}
    assert sorted(ms) == ["wp_top.ub", "wp_top.up", "wp_top.us"]
    assert ms["wp_top.us"].params["kinds"] == ["shift"]
    assert ms["wp_top.up"].params["kinds"] == ["pack"]
    assert ms["wp_top.up"].params["ops"][0]["parts"] == [16, 8]
    assert ms["wp_top.ub"].params["kinds"] == ["fanout"]
    assert all(m.confidence == 0.5 for m in ms.values())


def test_negative():
    # constant shift, whole-signal concat, equal-width byte swap, sign extension
    d = build_design(load([FIX / "width_neg.sv"], top="wn_top"))
    assert width_conv.match(d) == []


@pytest.fixture(scope="module")
def wb_dma_design():
    if not WB_DMA.is_dir():
        pytest.skip("wb_dma not fetched (ivpm update)")
    files = sorted(str(p) for p in WB_DMA.glob("*.v") if p.name != "wb_dma_defines.v")
    return build_design(load(files, incdirs=[WB_DMA], top="wb_dma_top", params=WB_DMA_PARAMS,
                             keyword_shim="1364-2001"))


def test_wb_dma_quiet(wb_dma_design):
    # wb_dma has no shifter or byte-lane logic; its concatenations are register field
    # splits ({ch_chk_sz_r, ch_tot_sz_r} from wb_rf_din), CSR readback and address padding
    assert width_conv.match(wb_dma_design) == []
