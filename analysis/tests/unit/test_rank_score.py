"""Match scores: fit x payoff x evidence (plan section 5 M4)."""
from pathlib import Path

import pytest

from fw.hdl.analysis.frontend.load import load
from fw.hdl.analysis.model import build_design
from fw.hdl.analysis.patterns import Match, match_all
from fw.hdl.analysis.rank.score import GROUPS, WEIGHTS, group_of, score_matches
from fw.hdl.analysis.reports import attribute_paths, load_regs, load_sta
from fw.hdl.analysis.reports.area import load_yosys_stat

from test_frontend_load import WB_DMA, WB_DMA_PARAMS

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "reports" / "wb_dma"


def test_groups_cover_registry():
    from fw.hdl.analysis.patterns import PATTERNS
    assert {group_of(n) for n in PATTERNS} <= set(GROUPS)
    assert sum(WEIGHTS["payoff"].values()) == pytest.approx(1.0)


wb = pytest.mark.skipif(not WB_DMA.is_dir(), reason="wb_dma not fetched (ivpm update)")


@pytest.fixture(scope="module")
def design():
    files = sorted(str(p) for p in WB_DMA.glob("*.v") if p.name != "wb_dma_defines.v")
    return build_design(load(files, incdirs=[WB_DMA], top="wb_dma_top", params=WB_DMA_PARAMS,
                             keyword_shim="1364-2001"))


@pytest.fixture(scope="module")
def scored(design):
    sta = load_sta(FIX / "ref_sta.txt")
    at = attribute_paths(sta, design, load_regs(FIX / "ref_regs.txt"))
    return score_matches(design, match_all(design), attributions=at, sta=sta,
                         area=load_yosys_stat(FIX / "ref_area.txt"))


def _find(scored, pattern, sig):
    return next(s for s in scored if s.match.pattern == pattern and sig in s.match.signals)


@wb
def test_terms_in_range_and_sorted(scored):
    for s in scored:
        assert 0 <= s.fit <= 1 and 0 <= s.payoff <= 1 and 0 <= s.evidence <= 1
        assert s.score == pytest.approx(s.fit * s.payoff * s.evidence, abs=1e-5)
        assert s.detail["payoff_source"] == "reports"
    assert [s.score for s in scored] == sorted((s.score for s in scored), reverse=True)
    assert {s.score for s in scored if s.group == "negative"} == {0.0}


@wb
def test_wb_dma_ranking(scored):
    rank = {id(s): i for i, s in enumerate(scored)}
    held = _find(scored, "held_read", "wb_dma_top.u2.adr0")
    arb = _find(scored, "arbiter", "wb_dma_top.u1.u1.state")
    rec = _find(scored, "recurrence", "wb_dma_top.u2.adr0_cnt")
    noise = _find(scored, "recurrence", "wb_dma_top.u0.u1.ch_dis")    # ch_rf flag feedback
    worst_poor = min(rank[id(s)] for s in scored if s.group == "poor_fit")
    # the held config read lies on the worst path (u2.state -> ch_rf), so it leads
    assert held.detail["worst_slack_ps"] == -10809.0 and rank[id(held)] < 3
    for s in (held, arb, rec):
        assert rank[id(s)] < rank[id(noise)] and rank[id(s)] < worst_poor
    # every poor-fit match ranks below every positive one
    assert max(rank[id(s)] for s in scored if s.group == "positive") < worst_poor


@wb
def test_control_credit(scored):
    # the engine counter is credited with paths from u2's FSM that gates it, not other patterns
    rec = _find(scored, "recurrence", "wb_dma_top.u2.adr0_cnt")
    ctl = rec.detail["control_path_ids"]
    assert ctl and set(ctl) <= set(rec.detail["path_ids"])
    assert not any("control_path_ids" in s.detail for s in scored
                   if s.match.pattern != "recurrence")


@wb
def test_no_reports_is_neutral(design):
    m = Match("recurrence", instances=["wb_dma_top.u2"], signals=["wb_dma_top.u2.tsz_cnt"],
              confidence=1.0)
    (s,) = score_matches(design, [m])
    assert s.detail["payoff_source"] == "neutral"
    assert s.payoff == WEIGHTS["payoff_neutral"]
    assert s.detail["label"] == "unknown"        # u2's boundaries are unlabelled in wb_dma
    assert s.evidence == pytest.approx(WEIGHTS["evidence"]["unknown"]
                                       * WEIGHTS["evidence_no_reports"])
