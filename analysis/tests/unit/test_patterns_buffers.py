"""Buffer patterns `fifo`, `skid_buffer`, `handshake_register` (plan section 5 M3):
fixtures, wb_dma."""
from pathlib import Path

import pytest

from fw.hdl.analysis.frontend.load import load
from fw.hdl.analysis.model import build_design
from fw.hdl.analysis.patterns import PATTERNS, fifo, handshake_register, match_all, skid_buffer

from test_frontend_load import WB_DMA, WB_DMA_PARAMS

FIX = Path(__file__).parent.parent / "fixtures" / "sv" / "patterns"
NAMES = {"fifo", "skid_buffer", "handshake_register"}


def test_registry():
    assert PATTERNS["fifo"] is fifo
    assert PATTERNS["skid_buffer"] is skid_buffer
    assert PATTERNS["handshake_register"] is handshake_register


def test_positive():
    d = build_design(load([FIX / "buffers_pos.sv"], top="bp_top"))
    [f] = fifo.match(d)
    assert f.instances == ["bp_top.uf"]
    assert f.params == {"memory": "bp_top.uf.mem", "depth": 4, "width": 8,
                        "wptr": "bp_top.uf.wp", "rptr": "bp_top.uf.rp"}
    [s] = skid_buffer.match(d)
    assert s.instances == ["bp_top.us"]
    assert s.params["skid"] == "bp_top.us.skid_d"
    assert (s.params["v_in"], s.params["r_in"], s.params["v_out"], s.params["r_out"]) == \
        ("in_valid", "in_ready", "out_valid", "out_ready")
    assert s.params["ready"] == "registered" and s.params["width"] == 16
    [h] = handshake_register.match(d)
    assert h.instances == ["bp_top.up"]
    assert (h.params["v_in"], h.params["r_in"], h.params["d_in"]) == \
        ("s_valid", "s_ready", "s_data")
    assert (h.params["v_out"], h.params["r_out"], h.params["d_out"]) == \
        ("m_valid", "m_ready", "m_data")
    assert h.params["ready"] == "comb" and h.params["width"] == 32


def test_negative():
    # ring buffer (one enable moves both pointers), valid pipeline (no ready), comb data path
    d = build_design(load([FIX / "buffers_neg.sv"], top="bn_top"))
    assert match_all(d, names=NAMES) == []


@pytest.fixture(scope="module")
def wb_dma_design():
    if not WB_DMA.is_dir():
        pytest.skip("wb_dma not fetched (ivpm update)")
    files = sorted(str(p) for p in WB_DMA.glob("*.v") if p.name != "wb_dma_defines.v")
    return build_design(load(files, incdirs=[WB_DMA], top="wb_dma_top", params=WB_DMA_PARAMS,
                             keyword_shim="1364-2001"))


def test_wb_dma_quiet(wb_dma_design):
    # expected.yaml shape_priors BUF_DEPTH: none, and no region expects a buffer kind. The
    # register-file write ports (wb_rf_we -> ch_adr0 ...) fail the stall check: a write
    # enable loads them whatever the downstream ready.
    assert match_all(wb_dma_design, names=NAMES) == []


def test_two_process_style():
    # verilog-axi idioms: reset written last, hold in a `_next` comb block, half-rate
    # "simple buffer" (ready_reg == !valid_reg), skid with a temp register, two channels
    d = build_design(load([FIX / "buffers_twoproc.sv"], top="tp_top"))
    got = {(m.pattern, m.instances[0], m.params["v_in"], m.params["r_in"], m.params["v_out"],
            m.params["r_out"], m.params["ready"], m.params["width"])
           for m in match_all(d, names=NAMES)}
    assert got == {
        ("handshake_register", "tp_top.ul", "s_valid", "s_ready", "m_valid", "m_ready", "comb", 32),
        ("handshake_register", "tp_top.un", "s_valid", "s_ready", "m_valid", "m_ready", "comb", 32),
        ("handshake_register", "tp_top.ub", "s_valid", "s_ready", "m_valid", "m_ready",
         "registered", 16),
        ("skid_buffer", "tp_top.us", "s_valid", "s_ready", "m_valid", "m_ready", "registered", 16),
        ("handshake_register", "tp_top.u2", "a_valid", "a_ready", "x_valid", "x_ready",
         "registered", 16),
        ("handshake_register", "tp_top.u2", "b_valid", "b_ready", "y_valid", "y_ready",
         "registered", 8)}
    [s] = skid_buffer.match(d)
    assert s.params["skid"] == "tp_top.us.t_data_reg"


def test_two_process_negative():
    # loads every cycle (no hold); a last-statement clear on `clr` is not a reset; a 1-bit
    # payload loaded on the input handshake is not a valid (names contradict the roles)
    d = build_design(load([FIX / "buffers_twoproc.sv"], top="tp_neg_top"))
    assert match_all(d, names=NAMES) == []
