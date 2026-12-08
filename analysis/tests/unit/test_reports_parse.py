"""Report parsers (outline 2b, plan section 5 M2a) against the wb_dma fixtures."""
from __future__ import annotations

import json
from pathlib import Path

import jsonschema
import pytest

from fw.hdl.analysis.reports import (build_document, load_orfs_qor, load_regs, load_sta,
                                     load_yosys_stat, parse_sta_text)

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "reports" / "wb_dma"
SCHEMA = (Path(__file__).resolve().parents[2] / "src" / "fw" / "hdl" / "analysis" / "schemas"
          / "report-records.schema.json")


@pytest.fixture(scope="module")
def sta_txt():
    return load_sta(FIX / "ref_sta.txt")


@pytest.fixture(scope="module")
def sta_json():
    return load_sta(FIX / "ref_sta.json")


@pytest.fixture(scope="module")
def area():
    return load_yosys_stat(FIX / "ref_area.txt")


def test_sta_text_summary(sta_txt):
    assert len(sta_txt.group("core_clock")) == 100
    assert len(sta_txt.group("asynchronous")) == 20
    assert sta_txt.wns_ps == -10809.0
    assert sta_txt.tns_ps == -3411446.0
    assert sta_txt.min_period_ps["core_clock"] == 20810.0


def test_sta_text_worst_path(sta_txt):
    w = sta_txt.worst("core_clock")
    assert w.slack_ps == -10809.0 and w.arrival_ps == 20419.0 and w.required_ps == 9610.0
    assert (w.startpoint, w.endpoint) == ("_10881_/Q", "_11804_/DE")
    assert (w.start_inst, w.end_inst) == ("_10881_", "_11804_")
    assert w.start_clock == w.end_clock == "core_clock"
    assert w.cells[0].inst == "_10881_" and w.cells[0].delay_ps == 403.0
    assert w.logic_depth == 7
    big = max(w.cells, key=lambda c: c.fanout)
    assert (big.inst, big.fanout, big.delay_ps) == ("_10373_", 210, 10233.0)
    assert w.nets[0] == "u2.state[6]"     # RTL register net survives synthesis
    # cell delays add up to the arrival (ideal clock, zero wire delay)
    assert sum(c.delay_ps for c in w.cells) == pytest.approx(w.arrival_ps, abs=2)


def test_sta_input_port_path(sta_txt):
    p = sta_txt.group("asynchronous")[0]
    assert p.startpoint == "rst_i" and p.endpoint == "_10877_/SET_B"
    assert p.start_clock == "vclk_core_clock" and p.end_clock == "core_clock"
    assert p.slack_ps == 8101.0 and p.logic_depth == 1


def test_sta_text_and_json_agree(sta_txt, sta_json):
    assert len(sta_txt.paths) == len(sta_json.paths) == 140
    for a, b in zip(sta_txt.paths, sta_json.paths):
        assert (a.group, a.startpoint, a.endpoint) == (b.group, b.startpoint, b.endpoint)
        assert [c.inst for c in a.cells] == [c.inst for c in b.cells]
        # JSON carries 3 significant digits
        assert a.slack_ps == pytest.approx(b.slack_ps, abs=60)
    assert sta_json.worst("core_clock").endpoint == "_11804_/DE"


def test_orfs_report_log():
    o = parse_sta_text((FIX / "orfs_ref" / "1_report.log").read_text())
    assert o.wns_ps == -6272.7 and o.tns_ps == -2341760.7
    assert o.min_period_ps["core_clock"] == 5320.0
    p = o.paths[0]
    assert (p.startpoint, p.endpoint, p.slack_ps) == ("rst_i", "_13166_/RESET_B", -6273.0)
    assert [(c.inst, c.fanout) for c in p.cells] == [("_08743_", 523)]


def test_orfs_qor():
    q = load_orfs_qor(FIX / "orfs_ref" / "qor.json")
    assert q["summary"] == {"wns_ps": -6272.7, "tns_ps": -2341760.7, "area_um2": 90689.0,
                            "ff_count": 1987}


def test_yosys_hier_area(area):
    assert area.top == "wb_dma_top"
    ch_sel = area.by_path("u1")
    assert ch_sel.module == "wb_dma_ch_sel" and ch_sel.area_um2 == pytest.approx(43536.7552)
    assert ch_sel.seq_area_um2 == pytest.approx(1566.5024)
    assert ch_sel.latch_count > 0
    assert area.by_path("").area_um2 == pytest.approx(3.7536)
    assert area.by_path("u1.u0.u26").area_um2 == 0.0          # empty pri_enc_sub
    assert area.rollup("") == pytest.approx(area.hier_total_um2, abs=0.01)
    assert area.hier_total_um2 == pytest.approx(142621.7856)
    rf = area.by_path("u0.u0")
    assert rf.module == "wb_dma_ch_rf" and rf.ff_count > 0


def test_yosys_flat_area():
    f = load_yosys_stat(FIX / "ref_flat_stat.txt")
    assert f.summary() == {"area_um2": pytest.approx(84961.4848), "ff_count": 1780}
    assert f.latch_count == 204


def test_regs_map():
    r = load_regs(FIX / "ref_regs.txt")
    assert len(r) == 1984       # 1780 flops + 204 latches
    b = r["_10729_"]
    assert (b.register, b.bit, b.scope) == ("u0.int_maska_r", 0, "u0")
    assert r["_10886_"].bit is None and r["_10886_"].scope == "u0.u0"


def test_document_validates(sta_txt, area):
    prov = {"tool": "OpenSTA", "tool_version": "3.2.0", "corner": "tt_025C_1v80",
            "clock_period_ps": 10000, "flatten": True}
    doc = build_document(prov, sta=sta_txt, area=area,
                         area_source=dict(prov, tool="yosys", flatten=False),
                         flat_area=load_yosys_stat(FIX / "ref_flat_stat.txt"))
    jsonschema.validate(doc, json.loads(SCHEMA.read_text()))
    assert doc["summary"]["wns_ps"] == -10809.0 and doc["summary"]["ff_count"] == 1780
    assert len(doc["paths"]) == 140 and len(doc["hier"]) == len(area.sections)
