"""Timing paths attributed to RTL registers, instances and always blocks (outline 2d)."""
from __future__ import annotations

import json
from pathlib import Path

import jsonschema
import pytest

from fw.hdl.analysis.frontend.load import load
from fw.hdl.analysis.model import build_design
from fw.hdl.analysis.reports import (Attributor, StaPath, attribute_paths, build_document,
                                     load_regs, load_sta, parse_regs)

from test_frontend_load import WB_DMA, WB_DMA_PARAMS

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "reports" / "wb_dma"
SCHEMA = (Path(__file__).resolve().parents[2] / "src" / "fw" / "hdl" / "analysis" / "schemas"
          / "report-records.schema.json")

pytestmark = pytest.mark.skipif(not WB_DMA.is_dir(), reason="wb_dma not fetched (ivpm update)")


@pytest.fixture(scope="module")
def design():
    files = sorted(str(p) for p in WB_DMA.glob("*.v") if p.name != "wb_dma_defines.v")
    return build_design(load(files, incdirs=[WB_DMA], top="wb_dma_top", params=WB_DMA_PARAMS,
                             keyword_shim="1364-2001"))


@pytest.fixture(scope="module")
def regs():
    return load_regs(FIX / "ref_regs.txt")


@pytest.fixture(scope="module")
def sta():
    return load_sta(FIX / "ref_sta.txt")


def test_all_wb_dma_paths_attributed(design, regs, sta):
    at = attribute_paths(sta, design, regs)
    assert len(at) == 140
    assert [a.path_id for a in at if a.attributed is None] == []
    kinds = {(a.start.kind, a.end.kind) for a in at}
    assert kinds == {("reg", "reg"), ("port", "reg"), ("port", "port")}


def test_worst_path(design, regs, sta):
    a = {x.path_id: x for x in attribute_paths(sta, design, regs)}["core_clock:0"]
    assert (a.start.signal, a.start.bit) == ("wb_dma_top.u2.state", 6)
    assert (a.end.signal, a.end.bit) == ("wb_dma_top.u0.u3.pointer_r", 0)
    # u2's state machine to channel 3's register file: the common scope is the top
    assert a.attributed == {"module_inst": "wb_dma_top",
                            "always_block_ids": ["wb_dma_top.u2:464", "wb_dma_top.u0.u3:287"],
                            "structure_ids": []}
    assert a.hier_nets == ["wb_dma_top.u2.state"]


def test_port_paths(design, regs, sta):
    at = {x.path_id: x for x in attribute_paths(sta, design, regs)}
    a = at["asynchronous:0"]
    assert (a.start.kind, a.start.signal) == ("port", "wb_dma_top.rst_i")
    assert a.end.signal == "wb_dma_top.u2.state"
    b = at["vclk_core_clock:0"]
    assert (b.start.signal, b.start.bit) == ("wb_dma_top.wb0_addr_i", 30)
    assert b.attributed["always_block_ids"] == []


def test_latch_and_nested_scope(design, regs):
    A = Attributor(design, regs)
    e = A.endpoint("_12380_")              # u1.pointer[0]: ch_sel latch (no full_case)
    assert (e.kind, e.signal, e.scope, e.bit) == ("latch", "wb_dma_top.u1.pointer",
                                                  "wb_dma_top.u1", 0)
    p = StaPath("t:0", "t", "_10842_/Q", "_12380_/D", "_10842_", "_12380_")
    a = A.attribute(p)                     # u1.u3.state -> u1.pointer
    assert a.module_inst == "wb_dma_top.u1"
    # u1.u3 shares its analyzed body with u1.u1, so its block ids name u1.u1's blocks
    assert design.body_of["wb_dma_top.u1.u3"] == "wb_dma_top.u1.u1"
    assert a.always_block_ids[0].startswith("wb_dma_top.u1.u1:")


def test_mangled_names_unattributed(design, regs):
    extra = parse_regs("_99001_ sky130_fd_sc_hd__dfxtp_1 _99001_/Q u0.u3.pointer_r_dup[2]\n")
    A = Attributor(design, {**regs, **extra})
    # hierarchical yosys name that kept its register
    assert A.endpoint("\\u0.u3.pointer_r_reg[4]").signal == "wb_dma_top.u0.u3.pointer_r"
    cases = {
        "$abc$123$auto_dup": "no RTL name",
        "u0.u3.pointer_r_reg_dup": "no RTL register in wb_dma_top.u0.u3",
        "_99001_": "no RTL register in wb_dma_top.u0.u3",
        "_77777_": "no RTL name",
    }
    for name, why in cases.items():
        p = StaPath("m:0", "m", "_10881_/Q", f"{name}/D", "_10881_", name,
                    nets=["u2.state[6]", "$abc$9$n1", "_02064_"])
        a = A.attribute(p)
        assert a.attributed is None and a.reason == f"endpoint {name}: {why}", name


def test_scope_hint_and_structures(design, regs):
    A = Attributor(design, regs, structures={"s1": ["wb_dma_top.u0.u3.pointer_r"],
                                             "s2": ["wb_dma_top.u5.x"]})
    p = StaPath("s:0", "s", "_10881_/Q", "_11804_/DE", "_10881_", "_11804_")
    assert A.attribute(p).structure_ids == ["s1"]


def test_document_with_attribution(design, regs, sta):
    prov = {"tool": "OpenSTA", "tool_version": "3.2.0", "corner": "tt_025C_1v80",
            "clock_period_ps": 10000, "flatten": True}
    at = attribute_paths(sta, design, regs)
    at[1].module_inst, at[1].reason = None, "endpoint x: no RTL name"
    doc = build_document(prov, sta=sta, attributions=at)
    jsonschema.validate(doc, json.loads(SCHEMA.read_text()))
    p0, p1 = doc["paths"][0], doc["paths"][1]
    assert p0["attributed"]["module_inst"] == "wb_dma_top" and "unattributed_reason" not in p0
    assert p1["attributed"] is None and p1["unattributed_reason"] == "endpoint x: no RTL name"
