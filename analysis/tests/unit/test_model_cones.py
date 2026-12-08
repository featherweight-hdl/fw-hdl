import json
from pathlib import Path

import pytest

from fw.hdl.analysis.frontend.load import load
from fw.hdl.analysis.model import Design, build_design

from test_frontend_load import WB_DMA, WB_DMA_PARAMS

FIX = Path(__file__).parent.parent / "fixtures" / "sv"


@pytest.fixture(scope="module")
def cones():
    return build_design(load([FIX / "cones.sv"], top="cones"))


def test_port_connections(cones):
    u = cones.instances["cones.u"]
    assert u.conns == {"clk": ["clk"], "a": ["q0"], "b": ["q1", "i0"], "y": ["cy"],
                       "z": ["cz"]}
    assert cones.instances["cones"].conns == {}


def test_cone_through_child(cones):
    c = cones.cones["cones.q2"]
    # m <- (cy <- u.y <- u.t <- u.a,u.b) | (cz <- u.z <- u.r)
    assert c.leaves == ["cones.i0", "cones.q0", "cones.q1", "cones.u.r"]
    assert c.depth == 3                       # assigns m, u.y, u.t
    assert cones.cones["cones.u.r"].leaves == ["cones.q0"]
    assert cones.cones["cones.u.r"].depth == 0
    # q0 and q1 share one always block: block granularity merges their fan-in.
    assert cones.cones["cones.q0"].leaves == ["cones.i0", "cones.i1"]
    assert not [x for x in cones.diagnostics if "loop" in x]


def test_round_trip(cones):
    d2 = Design.from_dict(json.loads(json.dumps(cones.to_dict())))
    assert d2.cones == cones.cones
    assert d2.instances["cones.u"].conns == cones.instances["cones.u"].conns


@pytest.mark.skipif(not WB_DMA.is_dir(), reason="wb_dma not fetched (ivpm update)")
def test_wb_dma_cones():
    files = sorted(str(p) for p in WB_DMA.glob("*.v") if p.name != "wb_dma_defines.v")
    ld = load(files, incdirs=[WB_DMA], top="wb_dma_top", params=WB_DMA_PARAMS,
              keyword_shim="1364-2001")
    d = build_design(ld)
    c = d.cones
    assert len(c) == 656                      # registers, per instance (flattened)
    assert max(v.depth for v in c.values()) == 5
    assert not [x for x in d.diagnostics if "loop" in x]
    csr = c["wb_dma_top.u0.u0.ch_csr_r"]      # channel 0 CSR, written by the DMA engine
    assert csr.depth == 5
    assert "wb_dma_top.u1.csr" in csr.leaves  # fan-in crosses into wb_dma_de
