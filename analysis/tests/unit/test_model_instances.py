import json
from pathlib import Path

import pytest

from fw.hdl.analysis.frontend.load import load
from fw.hdl.analysis.model import Design, build_instances

from test_frontend_load import WB_DMA, WB_DMA_PARAMS

FIX = Path(__file__).parent.parent / "fixtures" / "sv"


@pytest.fixture(scope="module")
def hier():
    return build_instances(load([FIX / "hier_params.sv"], top="top"))


def test_tree_and_param_override(hier):
    i = hier.instances
    assert hier.top == ["top"]
    assert i["top"].children == ["top.u_mid", "top.u_bb"]
    assert i["top.u_mid"].children == ["top.u_mid.u_leaf", "top.u_mid.u_arr[0]",
                                        "top.u_mid.u_arr[1]", "top.u_mid.g.u_g"]
    assert i["top.u_mid"].params == {"W": "3"}
    leaf = i["top.u_mid.u_leaf"]
    assert leaf.module == "leaf" and leaf.params == {"W": "6"}
    assert [(p.name, p.dir, p.width) for p in leaf.ports] == [
        ("clk", "in", 1), ("a", "in", 6), ("q", "out", 6), ("io", "inout", 2)]
    assert i["top.u_mid.g.u_g"].ports[1].width == 3
    assert leaf.src.file.endswith("hier_params.sv") and leaf.src.line == 4
    assert leaf.module_src.line == 1


def test_black_box(hier):
    assert hier.instances["top.u_bb"].black_box
    assert not hier.instances["top.u_mid"].black_box
    d = build_instances(load([FIX / "hier_params.sv"], top="top"), black_box=["mid"])
    assert d.instances["top.u_mid"].black_box and d.instances["top.u_mid"].children == []
    assert len(d.instances) == 3


def test_json_round_trip(hier):
    d = json.loads(json.dumps(hier.to_dict()))
    back = Design.from_dict(d)
    assert back == hier
    assert back.to_dict() == hier.to_dict()


@pytest.mark.skipif(not WB_DMA.is_dir(), reason="wb_dma not fetched (ivpm update)")
def test_wb_dma_instances():
    files = sorted(str(p) for p in WB_DMA.glob("*.v") if p.name != "wb_dma_defines.v")
    ld = load(files, incdirs=[WB_DMA], top="wb_dma_top", params=WB_DMA_PARAMS,
              keyword_shim="1364-2001")
    d = build_instances(ld)
    # 83 real instances; root.visit() also reports an uninstantiated placeholder
    # for the unused module wb_dma_ch_rf_dummy (hence 84 in test_frontend_load).
    assert len(d.instances) == 83
    assert d.instances["wb_dma_top"].params["rf_addr"] == "4'b1011"
    assert not any(i.black_box for i in d.instances.values())
    assert d.modules() == {
        'wb_dma_ch_arb': 8, 'wb_dma_ch_pri_enc': 1, 'wb_dma_ch_rf': 31, 'wb_dma_ch_sel': 1,
        'wb_dma_de': 1, 'wb_dma_inc30r': 2, 'wb_dma_pri_enc_sub': 31, 'wb_dma_rf': 1,
        'wb_dma_top': 1, 'wb_dma_wb_if': 2, 'wb_dma_wb_mast': 2, 'wb_dma_wb_slv': 2}
