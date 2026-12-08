import gzip
import json

import pytest

from fw.hdl.analysis.cli import main
from fw.hdl.analysis.frontend.load import load
from fw.hdl.analysis.model import build_design
from fw.hdl.analysis.model.handshakes import Handshake
from fw.hdl.analysis.traces.handshakes import handshake_stats, vcd_name
from fw.hdl.analysis.traces.vcd import VcdError, read_header, sample

from test_model_handshakes import FIX

TRACES = FIX.parent / "traces"

# Hand-written: v/r/d change in the same timestamp as the clock edge (zero delay),
# so each edge must see the pre-edge values. Cycle values (edge at 10, 20, ...):
#   edge:  10 20 30 40 50 60 70 90
#   v:     1  1  1  1  1  0  1  0
#   r:     0  0  0  1  0  0  1  0
#   d:     5  5  5  5  9  9  3  4    (stall at 50 is followed by valid low -> violation)
VCD = """$timescale 1ns $end
$scope module top $end
$var wire 1 ! clk $end
$var wire 1 " v $end
$var wire 1 # r $end
$var wire 4 $ d [3:0] $end
$upscope $end
$enddefinitions $end
#0
$dumpvars
0!
x"
0#
bx $
$end
#5
1"
b101 $
#10
1!
#15
0!
#20
1!
#25
0!
#30
1!
#35
0!
1#
#40
1!
0#
b1001 $
#45
0!
#50
1!
0"
#55
0!
#60
1!
1"
1#
b11 $
#65
0!
#70
1!
0#
b100 $
#80
0!
#85
0"
#90
1!
#95
0!
"""

HS = Handshake(instance="m", side="producer", valid="v", ready="r", data=["d"])


@pytest.fixture
def vcd(tmp_path):
    p = tmp_path / "t.vcd"
    p.write_text(VCD)
    return p


def test_header(vcd):
    h = read_header(vcd)
    assert h.timescale == "1ns"
    assert h.vars["top.d"].width == 4
    assert "top" in h.scopes()


def test_sample_pre_edge(vcd):
    s = sample(vcd, "top.clk", ["top.v", "top.r", "top.d"])
    assert s.edge_times == [10, 20, 30, 40, 50, 60, 70, 90]
    assert s.values["top.v"] == ["1", "1", "1", "1", "1", "0", "1", "0"]
    assert s.values["top.r"] == ["0", "0", "0", "1", "0", "0", "1", "0"]
    assert s.values["top.d"] == ["0101", "0101", "0101", "0101", "1001", "1001", "0011", "0100"]


def test_sample_window_and_missing(vcd):
    s = sample(vcd, "top.clk", ["top.v"], start=30, end=60)
    assert s.edge_times == [30, 40, 50, 60]
    with pytest.raises(VcdError, match="top.nope"):
        sample(vcd, "top.clk", ["top.nope"])


def test_counts(vcd):
    (st,) = handshake_stats(vcd, [HS], top="m", scope="top", clock="top.clk",
                            min_stall_cycles=1, min_stall_episodes=1)
    # cycles: stall, stall, stall, fire, stall, gap, fire, gap
    assert (st.cycles, st.valid_cycles, st.fire_cycles, st.stall_cycles) == (8, 6, 2, 4)
    assert (st.max_stall_run, st.stall_episodes, st.consumer_gaps) == (3, 2, 2)
    # stall at cycle 5 (t=50) is followed by valid low at t=60 -> violation
    assert st.held_violations == 1 and st.first_violation_time == 60
    assert st.data_held_under_stall_observed is False and st.observed is False


def test_x_and_gz(tmp_path):
    p = tmp_path / "t.vcd.gz"
    with gzip.open(p, "wt") as f:
        # valid x until t=50; valid stays high at the last edge (a stall nobody can check)
        f.write(VCD.replace("#5\n1\"", "#5\nx\"").replace("#85\n0\"\n", "#85\n"))
    (st,) = handshake_stats(p, [HS], top="m", scope="top", clock="top.clk")
    assert st.unknown_cycles == 5 and st.stall_cycles == 1 and st.max_stall_run == 1
    assert st.data_held_under_stall_observed is None  # last-cycle stall is not checked


def test_vcd_name():
    assert vcd_name("handshake.p0.out_valid", "handshake", "tb.dut") == "tb.dut.p0.out_valid"
    with pytest.raises(ValueError):
        vcd_name("other.x", "handshake", "tb.dut")


@pytest.fixture(scope="module")
def sim_stats():
    d = build_design(load([FIX / "handshake.sv"], top="handshake"))
    st = handshake_stats(TRACES / "handshake.vcd", d.handshakes, top="handshake",
                         scope="tb.dut", clock="handshake.clk",
                         min_stall_cycles=10, min_stall_episodes=10)
    return {(s.instance, s.side): s for s in st}


def test_sim_good_producer_held(sim_stats):
    p0 = sim_stats[("handshake.p0", "producer")]
    assert (p0.cycles, p0.fire_cycles, p0.stall_cycles, p0.stall_episodes) == (41, 19, 16, 16)
    assert p0.data_held_under_stall_observed is True and p0.observed is True
    c0 = sim_stats[("handshake.c0", "consumer")]
    assert c0.stall_cycles == p0.stall_cycles and c0.observed


def test_sim_bad_producer_not_held(sim_stats):
    p1 = sim_stats[("handshake.p1", "producer")]
    assert p1.stall_cycles == 14 and p1.held_violations == 13
    assert p1.data_held_under_stall_observed is False and p1.observed is False


def test_default_threshold_not_met(sim_stats):
    d = build_design(load([FIX / "handshake.sv"], top="handshake"))
    st = handshake_stats(TRACES / "handshake.vcd", d.handshakes, top="handshake",
                         scope="tb.dut", clock="handshake.clk")
    assert not any(s.observed for s in st)  # 16 stalls < 100


def test_cli(tmp_path):
    out = tmp_path / "t.json"
    rc = main(["traces", str(FIX / "handshake.sv"), "--top", "handshake",
               "--vcd", str(TRACES / "handshake.vcd"), "--scope", "tb.dut",
               "--min-stall-cycles", "10", "--min-stall-episodes", "10", "-o", str(out)])
    assert rc == 0
    doc = json.loads(out.read_text())
    got = {(h["instance"], h["side"]): h["observed"] for h in doc["handshakes"]}
    assert got[("handshake.p0", "producer")] is True
    assert got[("handshake.p1", "producer")] is False


WB_DMA_VCD = TRACES / "wb_dma_ref_smoke.vcd.gz"


def test_wb_dma_ref_trace():
    from test_frontend_load import WB_DMA, WB_DMA_PARAMS
    if not WB_DMA.is_dir():
        pytest.skip("wb_dma not fetched (ivpm update)")
    files = sorted(str(p) for p in WB_DMA.glob("*.v") if p.name != "wb_dma_defines.v")
    d = build_design(load(files, incdirs=[WB_DMA], top="wb_dma_top", params=WB_DMA_PARAMS,
                          keyword_shim="1364-2001"))
    h = read_header(WB_DMA_VCD)
    assert h.timescale == "10ps"
    assert "wb_dma_ref_tb.u0.clk_i" in h.vars and "wb_dma_ref_tb.u0.wb0_stb_i" in h.vars
    st = handshake_stats(WB_DMA_VCD, d.handshakes, top="wb_dma_top", scope="wb_dma_ref_tb.u0",
                         clock="wb_dma_top.clk_i")
    assert [s.instance for s in st] == ["wb_dma_top.u0"] + [f"wb_dma_top.u0.u{i}" for i in range(4)]
    for s in st:
        assert s.cycles == 75384 and s.unknown_cycles == 0
        assert s.valid_cycles == 0 and s.observed is False
