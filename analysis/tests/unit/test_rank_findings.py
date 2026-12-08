"""Report-coupled findings and shape priors (plan section 5 M4, spec section 6)."""
import pytest

from fw.hdl.analysis.patterns import Match
from fw.hdl.analysis.rank.findings import (CRITICAL, KNOBS, build_findings, critical_paths,
                                           shape_priors)
from fw.hdl.analysis.rank.score import Scored
from fw.hdl.analysis.reports.sta import StaPath, StaReport

from test_rank_score import design, scored, wb  # noqa: F401  (fixtures)


@pytest.fixture(scope="module")
def wb_findings(design, scored):  # noqa: F811
    from test_rank_score import FIX
    from fw.hdl.analysis.reports import attribute_paths, load_regs, load_sta
    sta = load_sta(FIX / "ref_sta.txt")
    at = attribute_paths(sta, design, load_regs(FIX / "ref_regs.txt"))
    return build_findings(design, scored, sta=sta, attributions=at), sta


def _of(findings, kind):
    return [f for f in findings if f["kind"] == kind]


@wb
def test_wb_dma_findings(wb_findings):
    fs, sta = wb_findings
    core = {p.id for p in sta.group("core_clock")}
    assert critical_paths(sta) == core                 # all 100 violate; async/vclk do not
    # every core_clock path starts at u2.state, which no pattern matched
    (un,) = _of(fs, "unattributed_hot_path")
    assert un["startpoint"] == "wb_dma_top.u2.state" and set(un["path_ids"]) == core
    assert un["worst_slack_ps"] == -10809.0
    # ch_rf status flags (ch_csr_r) are not recurrences; the engine counters are only gated
    # from u2.state (score control paths), which does not put the loop on the path
    assert not _of(fs, "recurrence_on_critical_path")
    bnd = {f["boundary"]: f for f in _of(fs, "critical_path_at_boundary")}
    assert len(bnd["u2->u0"]["path_ids"]) > 90
    assert bnd["u2->u0"]["label"] == "unknown"
    assert bnd["u2->u0"]["knob"] == KNOBS["critical_path_at_boundary_unknown"]
    hist = {f["matches"][0]: f for f in _of(fs, "slack_histogram")}
    held = hist["held_read:wb_dma_top.u2.adr0"]
    assert held["worst_slack_ps"] == -10809.0 and held["shape"] == "tight"
    assert sum(b["count"] for b in held["histogram"]) == len(held["path_ids"])
    assert not _of(fs, "wasted_margin") and not _of(fs, "buffer_area_unused")
    # ids are unique and stable in order
    assert len({f["id"] for f in fs}) == len(fs)
    assert fs[0]["id"] == "critical_path_at_boundary:0"


@wb
def test_wb_dma_priors(design, scored, wb_findings):  # noqa: F811
    pri = shape_priors(scored, wb_findings[0])
    arb = [p for p in pri if p["kind"] == "arbitration"]
    assert [p["value"] for p in arb] == ["priority", "round_robin"]   # pri_enc + ch_arb
    assert not [p for p in pri if p["kind"] == "fifo_depth"]     # no FIFO in wb_dma


def _path(pid, slack, group="clk", req=10000.0):
    return StaPath(id=pid, group=group, startpoint="a", endpoint="b", start_inst="a",
                   end_inst="b", slack_ps=slack, required_ps=req)


def _scored(m, path_ids=(), area_share=0.0):
    return Scored(m, "positive", 1.0, 0.5, 0.5, 0.25,
                  {"path_ids": list(path_ids), "area_share": area_share})


def test_critical_without_violation():
    sta = StaReport(paths=[_path("p0", 100.0), _path("p1", 150.0), _path("p2", 1100.0),
                           _path("q0", 500.0, group="io"), _path("q1", 500.0, group="io")])
    # worst 10% of the clk range; an all-equal positive group is not critical
    assert critical_paths(sta) == {"p0", "p1"}


def test_wasted_margin_and_buffer_unused():
    pipe = Match("valid_pipeline", instances=["t.p"], signals=["t.p.v0"], params={"N": 3})
    short = Match("valid_pipeline", instances=["t.q"], signals=["t.q.v0"], params={"N": 1})
    tight = Match("valid_pipeline", instances=["t.r"], signals=["t.r.v0"], params={"N": 3})
    fifo = Match("fifo", instances=["t.f"], signals=["t.f.mem"],
                 params={"memory": "t.f.mem", "depth": 16})
    sta = StaReport(paths=[_path("p0", 500.0), _path("p1", 6000.0)])
    sc = [_scored(pipe), _scored(short), _scored(tight, ["p0"]), _scored(fifo, area_share=0.5)]
    fs = build_findings(None, sc, sta=sta, bounds=[], occupancy={"t.f.mem": 3})
    (wm,) = _of(fs, "wasted_margin")
    assert wm["instances"] == ["t.p"] and wm["slack_lower_bound"] and wm["stages"] == 3
    assert wm["worst_slack_ps"] >= CRITICAL["margin_frac"] * 10000.0
    (bu,) = _of(fs, "buffer_area_unused")
    assert bu["depth"] == 16 and bu["max_occupancy"] == 3
    # filled past half the depth: no finding
    fs = build_findings(None, sc, sta=sta, bounds=[], occupancy={"t.f.mem": 12})
    assert not _of(fs, "buffer_area_unused")
    pri = shape_priors(sc, fs)
    assert {(p["kind"], p["value"]) for p in pri} == {
        ("boundary_stages", 3), ("boundary_stages", 1), ("fifo_depth", 16)}
