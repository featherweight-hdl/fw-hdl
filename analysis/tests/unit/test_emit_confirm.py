"""`confirm` writes designer facts and negatives into a boundary contract (plan section 5 M5, 5b)."""
from pathlib import Path

import pytest
import yaml

from fw.hdl.analysis.cli import main
from fw.hdl.analysis.emit.candidates import CONTRACT_HEADER
from fw.hdl.analysis.emit.confirm import ConfirmError, confirm_fact, confirm_negative
from fw.hdl.analysis.schemas import validate

from test_emit_report import _survey, wb

SMALL = """\
module: m
boundaries:
- id: p->m
  signals: [busy, cfg_a, cfg_b]
  label: unknown
  kind: held
  negative: null
  evidence: []
- id: q->m
  signals: [d, v, r]
  label: handshake-shaped
  kind: channel
  negative: null
"""


@pytest.fixture
def small(tmp_path) -> Path:
    p = tmp_path / "m.contract.yaml"
    p.write_text(CONTRACT_HEADER + SMALL)
    return p


def _b(path: Path, bid: str) -> dict:
    c = yaml.safe_load(path.read_text())
    validate("contract", c)
    return next(b for b in c["boundaries"] if b["id"] == bid)


def test_held_fact(small):
    assert confirm_fact(small, "p->m", "cfg stable while busy", "designer", "2026-12-08",
                        enable="busy")
    assert small.read_text().startswith(CONTRACT_HEADER)
    b = _b(small, "p->m")
    assert b["facts"] == [{"stmt": "cfg stable while busy", "by": "designer",
                           "date": "2026-12-08", "assertion": "busy |-> $stable({cfg_a, cfg_b})"}]
    assert b["label"] == "unknown"                  # the fact is the promotion, not the label
    before = small.read_bytes()
    assert not confirm_fact(small, "p->m", "cfg stable while busy", "designer", "2026-12-09",
                            enable="busy")
    assert small.read_bytes() == before             # identical fact: no-op


def test_channel_fact(small):
    confirm_fact(small, "q->m", "d held until taken", "designer", "2026-12-08",
                 valid="v", ready="r")
    assert _b(small, "q->m")["facts"][0]["assertion"] == "v && !r |=> $stable(d) && v"
    with pytest.raises(ConfirmError, match="--valid and --ready"):
        confirm_fact(small, "q->m", "x", "designer", "2026-12-08", valid="v")


def test_negative(small):
    assert confirm_negative(small, "p->m", "cycle-counted", "designer",
                            evidence="cfg_a is sampled exactly 2 cycles after busy rises")
    assert _b(small, "p->m")["negative"] == {
        "reason": "cycle-counted", "by": "designer",
        "evidence": "cfg_a is sampled exactly 2 cycles after busy rises"}
    assert not confirm_negative(small, "p->m", "cycle-counted", "designer",
                                evidence="cfg_a is sampled exactly 2 cycles after busy rises")
    with pytest.raises(ConfirmError, match="designer negative"):
        confirm_fact(small, "p->m", "s", "designer", "2026-12-08", enable="busy")


@pytest.mark.parametrize("kw, match", [
    (dict(by="tool"), "must be 'designer'"),
    (dict(boundary_id="nope"), "no boundary 'nope'"),
    (dict(enable=None), "needs --enable"),
    (dict(date="08/12/2026"), "not YYYY-MM-DD"),
])
def test_fact_errors(small, kw, match):
    args = dict(boundary_id="p->m", stmt="s", by="designer", date="2026-12-08", enable="busy")
    args.update(kw)
    before = small.read_bytes()
    with pytest.raises(ConfirmError, match=match):
        confirm_fact(small, **args)
    assert small.read_bytes() == before


def test_negative_after_fact(small):
    confirm_fact(small, "p->m", "s", "designer", "2026-12-08", enable="busy")
    with pytest.raises(ConfirmError, match="designer facts"):
        confirm_negative(small, "p->m", "fixed-delay", "designer")


def test_cli(small, capsys):
    argv = ["confirm", str(small), "--boundary", "p->m", "--fact", "s", "--by", "designer",
            "--date", "2026-12-08", "--enable", "busy"]
    assert main(argv) == 0
    assert "updated" in capsys.readouterr().out
    assert main(argv) == 0
    assert "unchanged" in capsys.readouterr().out
    assert main(["confirm", str(small), "--boundary", "q->m", "--fact", "s",
                 "--by", "tool"]) == 1
    assert "must be 'designer'" in capsys.readouterr().err
    with pytest.raises(SystemExit):                 # --fact and --negative are exclusive
        main(["confirm", str(small), "--boundary", "p->m", "--fact", "s",
              "--negative", "fixed-delay", "--by", "designer"])


@wb
def test_wb_dma_rf_draft(tmp_path):
    _survey(tmp_path)
    p = tmp_path / "contracts" / "wb_dma_rf.contract.yaml"
    assert main(["confirm", str(p), "--boundary", "wb_dma_de->wb_dma_rf",
                 "--fact", "descriptor writes only while dma_busy", "--by", "designer",
                 "--date", "2026-12-08", "--enable", "dma_busy"]) == 0
    f = _b(p, "wb_dma_de->wb_dma_rf")["facts"][0]
    assert f["assertion"].startswith("dma_busy |-> $stable({de_adr0, ")
    assert "dma_busy," not in f["assertion"]


def test_kit_fact(small):
    from fw.hdl.analysis.emit.confirm import kit_fact

    assert kit_fact(small, "q->m", "rv", "rv_hold")
    (f,) = _b(small, "q->m")["facts"]
    assert f["by"] == "protocol:rv#rv_hold" and f["kit_rev"] == "v1" and "date" not in f
    assert f["assertion"].endswith("#rv_hold")
    before = small.read_bytes()
    assert not kit_fact(small, "q->m", "rv", "rv_hold")
    assert small.read_bytes() == before
    assert kit_fact(small, "q->m", "axi4", "b_after_write", kit_rev="abc1234")
    assert _b(small, "q->m")["facts"][1]["kit_rev"] == "abc1234"
    with pytest.raises(ConfirmError, match="no fact 'nope'"):
        kit_fact(small, "q->m", "axi4", "nope")
    with pytest.raises(ConfirmError, match="already has kit facts"):
        confirm_negative(small, "q->m", "fixed-delay", "designer")


def test_kit_fact_after_negative(small):
    from fw.hdl.analysis.emit.confirm import kit_fact

    confirm_negative(small, "p->m", "fixed-delay", "designer")
    with pytest.raises(ConfirmError, match="designer negative"):
        kit_fact(small, "p->m", "rv", "rv_hold")


def test_kit_fact_schema():
    base = {"module": "m", "boundaries": [{"id": "a->m", "signals": ["v"], "label": "unknown",
                                           "kind": "channel"}]}
    ok = {"stmt": "s", "by": "protocol:axi4#b_match", "kit_rev": "0e681af"}
    base["boundaries"][0]["facts"] = [ok]
    validate("contract", base)
    for bad in ({**ok, "by": "protocol:AXI"}, {**ok, "date": "2026-12-08"},
                {"stmt": "s", "by": "protocol:rv"}, {**ok, "by": "designer"}):
        base["boundaries"][0]["facts"] = [bad]
        with pytest.raises(Exception):
            validate("contract", base)
