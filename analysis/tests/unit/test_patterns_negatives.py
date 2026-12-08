"""Negative markers `cycle_counted`, `pin_interface`, `fixed_delay`, `multi_writer` (plan
section 5 M3): fixtures, wb_dma."""
from pathlib import Path

import pytest
import yaml

from fw.hdl.analysis.frontend.load import load
from fw.hdl.analysis.model import build_design
from fw.hdl.analysis.patterns import (PATTERNS, cycle_counted, fixed_delay, match_all,
                                      multi_writer, pin_interface)

from test_frontend_load import WB_DMA, WB_DMA_PARAMS

FIX = Path(__file__).parent.parent / "fixtures" / "sv" / "patterns"
EXPECTED = Path(__file__).parent.parent / "wb_dma" / "expected.yaml"


def test_registry():
    assert PATTERNS["cycle_counted"] is cycle_counted
    assert PATTERNS["pin_interface"] is pin_interface
    assert PATTERNS["fixed_delay"] is fixed_delay
    assert PATTERNS["multi_writer"] is multi_writer


def test_positive():
    d = build_design(load([FIX / "negatives_pos.sv"], top="np_top"))
    [cc] = cycle_counted.match(d)
    assert cc.instances == ["np_top.uh"]
    assert set(cc.params["ports"]) == {".dma_req_i", ".dma_nd_i", ".dma_ack_o"}
    assert ["dma_ack_o", "dma_req_i"] in cc.params["pairs"]
    [pi] = pin_interface.match(d)
    assert pi.instances == ["np_top.us"]
    assert set(pi.params["ports"]) == {".bus_cyc_i", ".bus_stb_i", ".bus_we_i", ".bus_adr_i",
                                       ".bus_dat_i", ".bus_dat_o", ".bus_ack_o"}
    assert ["bus_ack_o", "bus_stb_i"] in pi.params["pairs"]


def test_negative():
    d = build_design(load([FIX / "negatives_neg.sv"], top="nn_top"))
    assert match_all(d, names={"cycle_counted", "pin_interface"}) == []


def test_positive_delay_and_writers():
    d = build_design(load([FIX / "negatives2_pos.sv"], top="fp_top"))
    [fd] = fixed_delay.match(d)
    assert fd.params["head"] == "fp_top.ud.start"
    assert fd.params["stages"] == ["fp_top.ud.s1", "fp_top.ud.s2", "fp_top.ud.s3"]
    assert fd.params["N"] == 3
    got = {m.params["state"]: m for m in multi_writer.match(d)}
    assert set(got) == {"fp_top.um.st", "fp_top.um.mem"}
    assert all(len(m.blocks) == 2 for m in got.values())


def test_negative_delay_and_writers():
    # valid pipeline (taps), edge detector, synchronizer; if/else owner, select-ordered memory
    d = build_design(load([FIX / "negatives2_neg.sv"], top="fn_top"))
    assert match_all(d, names={"fixed_delay", "multi_writer"}) == []


@pytest.fixture(scope="module")
def wb_dma_design():
    if not WB_DMA.is_dir():
        pytest.skip("wb_dma not fetched (ivpm update)")
    files = sorted(str(p) for p in WB_DMA.glob("*.v") if p.name != "wb_dma_defines.v")
    return build_design(load(files, incdirs=[WB_DMA], top="wb_dma_top", params=WB_DMA_PARAMS,
                             keyword_shim="1364-2001"))


def test_wb_dma_delay_and_writers(wb_dma_design):
    # expected.yaml `completion_events` (u2.*) accepts fixed_delay; any emitted chain must lie
    # in u2. multi_writer: no expected region, so it must be quiet (per-bit ack_o[i] blocks in
    # u1 are disjoint owners).
    want = yaml.safe_load(EXPECTED.read_text())["negatives"]
    ce = next(e for e in want if e["id"] == "completion_events")
    assert "fixed_delay" in ce["accept_kinds"]
    owners = {"wb_dma_top." + p.split(".")[0] for p in ce["ports"]}
    for m in fixed_delay.match(wb_dma_design):
        assert set(m.instances) <= owners, m.params
    assert multi_writer.match(wb_dma_design) == []


def test_wb_dma_pin_groups(wb_dma_design):
    d = wb_dma_design
    want = yaml.safe_load(EXPECTED.read_text())["negatives"]
    got = match_all(d, names={"cycle_counted", "pin_interface"})
    hit = set()
    for m in got:
        ports = set(m.params["ports"])
        best = max((e for e in want if m.pattern in e.get("accept_kinds", [e["kind"]])),
                   key=lambda e: len(ports & set(e["ports"])))
        # Each emitted group lies (mostly) in one expected group of its kind. Not a strict
        # subset: the RTL wires wb<n>s_data_* to the master and wb<n>m_data_* to the slave
        # (wb_dma_wb_if.v:171-172), where expected.yaml groups them by name.
        assert len(ports & set(best["ports"])) >= 0.75 * len(ports), (m.params, best["id"])
        hit.add(best["id"])
    assert hit == {"wb0_slave_pins", "wb0_master_pins", "wb1_slave_pins", "wb1_master_pins",
                   "dma_handshake_pins"}
