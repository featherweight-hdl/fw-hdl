"""expected.yaml (the hand-written wb_dma ground truth) names only things that exist in the model.

This checks names, not findings: it must stay true whatever the pattern library reports.
"""
import pathlib
import sys

import pytest
import yaml

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "unit"))
from test_frontend_load import WB_DMA, WB_DMA_PARAMS  # noqa: E402

from fw.hdl.analysis.frontend.load import load  # noqa: E402
from fw.hdl.analysis.model import build_design  # noqa: E402

EXPECTED = pathlib.Path(__file__).with_name("expected.yaml")
TOP = "wb_dma_top"


@pytest.fixture(scope="module")
def exp():
    return yaml.safe_load(EXPECTED.read_text())


@pytest.fixture(scope="module")
def design():
    if not WB_DMA.is_dir():
        pytest.skip("wb_dma not fetched (ivpm update)")
    files = sorted(str(p) for p in WB_DMA.glob("*.v") if p.name != "wb_dma_defines.v")
    return build_design(load(files, incdirs=[WB_DMA], top=TOP, params=WB_DMA_PARAMS,
                             keyword_shim="1364-2001"))


def _inst(rel):
    return TOP if rel == "" else f"{TOP}.{rel}"


def _has_port(d, ref):
    rel, _, port = ref.rpartition(".")
    inst = d.instances[_inst(rel)]
    return any(p.name == port for p in inst.ports)


def _has_reg(d, ref):
    rel, _, sig = ref.rpartition(".")
    body = d.body_of[_inst(rel)]
    return d.signals[body].get(sig) == "reg"


def test_shape(exp):
    for key in ("instances", "block_map", "top_findings", "poor_fit", "channels", "negatives",
                "shape_priors"):
        assert exp.get(key), key
    for f in exp["top_findings"]:
        assert f["source"] and f["pattern"] and f["rank_within"] in (5, 10)
    for c in exp["channels"]:
        assert c["source"] and (c.get("ports") or c.get("no_ref_counterpart")), c["id"]
    assert exp["params"] == WB_DMA_PARAMS


def test_instances_and_modules(exp, design):
    for rel, mod in exp["instances"].items():
        assert design.instances[_inst(rel)].module == mod, rel
    modules = {i.module for i in design.instances.values()}
    assert set(exp["block_map"]) <= modules
    for p in exp["poor_fit"]:
        for rel in p["instances"]:
            assert design.instances[_inst(rel)].module == p["region"], rel


def test_ports_exist(exp, design):
    refs = [p for c in exp["channels"] for p in c.get("ports", [])]
    refs += [p for n in exp["negatives"] for p in n["ports"]]
    refs += [p for f in exp["top_findings"] for p in f.get("bundle", [])]
    missing = [r for r in refs if not _has_port(design, r)]
    assert not missing


def test_registers_exist(exp, design):
    refs = [r for f in exp["top_findings"] for r in f.get("registers", [])]
    missing = [r for r in refs if not _has_reg(design, r)]
    assert not missing
