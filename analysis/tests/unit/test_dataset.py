"""Analysis dataset (analysis/dataset/README.md): records, triage, summary, variants."""
import gzip
import json
from pathlib import Path

import pytest
import yaml

from fw.hdl.analysis import dataset as D
from fw.hdl.analysis.cli import main
from fw.hdl.analysis.reports import load_regs, load_sta
from fw.hdl.analysis.schemas import validate

FIX = Path(__file__).parent.parent / "fixtures"
SV = FIX / "sv" / "patterns"
REPO_DATASET = Path(__file__).parents[2] / "dataset"


def _ip(tmp_path, tops=None, **rtl) -> Path:
    """A one-file IP (the two-process buffer fixtures) in a fresh dataset under tmp_path."""
    p = tmp_path / "ds" / "ips" / "bufs" / "ip.yaml"
    p.parent.mkdir(parents=True)
    p.write_text(yaml.safe_dump({
        "ip": "bufs",
        "source": {"repo": "https://example.invalid/bufs", "commit": "0" * 40, "license": "MIT"},
        "rtl": {"dir": ".", "files": ["buffers_twoproc.sv"], **rtl},
        "tops": tops or [{"top": "tp_top"}, {"top": "tp_neg_top"}]}))
    return p


def _triage(ip_path: Path, verdicts: list) -> None:
    (ip_path.parent / "triage.yaml").write_text(yaml.safe_dump({"verdicts": verdicts}))


def test_record(tmp_path):
    ip = _ip(tmp_path)
    [a, b] = D.run(ip, src=SV)
    assert a.name == "tp_top@baseline.json" and b.name == "tp_neg_top@baseline.json"
    rec = json.loads(a.read_text())
    validate("dataset-record", rec)
    assert (rec["ip"], rec["top"], rec["variant"]) == ("bufs", "tp_top", "baseline")
    assert rec["source"] == {"repo": "https://example.invalid/bufs", "commit": "0" * 40,
                             "license": "MIT"}
    assert rec["inputs"]["rtl_files"] == 1 and rec["inputs"]["reports"] == {}
    assert rec["timing"] is None
    assert rec["counts"] == {"findings": {}, "matches": {
        "poor_fit": {"pin_interface": 5},
        "positive": {"handshake_register": 5, "recurrence": 4, "skid_buffer": 1}}}
    hs = [m for m in rec["matches"] if m["pattern"] in ("handshake_register", "skid_buffer")]
    assert {m["module"] for m in hs} == {"tp_reset_last", "tp_next", "tp_simple", "tp_skid",
                                         "tp_two"}
    assert [m["rank"] for m in rec["matches"]] == sorted(m["rank"] for m in rec["matches"])
    assert str(tmp_path) not in a.read_text()          # no absolute paths


def test_deterministic_and_variant(tmp_path):
    ip = _ip(tmp_path, tops=[{"top": "tp_top"}])
    [p] = D.run(ip, src=SV)
    first = p.read_bytes()
    [p2] = D.run(ip, src=SV)
    assert p2 == p and p.read_bytes() == first
    [v] = D.run(ip, src=SV, variant="composed-guards")
    assert v.name == "tp_top@composed-guards.json"
    assert json.loads(v.read_text())["variant"] == "composed-guards"
    with pytest.raises(D.DatasetError, match="unknown variant"):
        D.run(ip, src=SV, variant="nope")


def test_triage_and_summary(tmp_path):
    ip = _ip(tmp_path)
    D.run(ip, src=SV)
    D.run(ip, src=SV, variant="composed-guards")
    _triage(ip, [
        {"key": "skid_buffer:tp_top.us.s_valid", "verdict": "tp", "by": "t"},
        {"match": "handshake_register:*", "verdict": "tp", "by": "t", "tops": ["tp_top"]},
        {"match": "recurrence:*", "verdict": "noise", "by": "t"},
        {"match": "no_such_pattern:*", "verdict": "fp", "by": "t"}])
    ents = D.load_triage(tmp_path / "ds")["bufs"]
    assert D.verdict(ents, "skid_buffer:tp_top.us.s_valid", "tp_top")["by"] == "t"
    assert D.verdict(ents, "handshake_register:tp_top.u2.a_valid", "tp_top")["verdict"] == "tp"
    assert D.verdict(ents, "handshake_register:tp_top.u2.a_valid", "other") is None
    md = D.summarize(tmp_path / "ds")
    assert "1 IPs, 2 tops (baseline), 4 records." in md
    assert "| positive | `handshake_register` | 5 | 1 | 5 | 5 | 0 | 0 | 0 | 100% |" in md
    assert "### bufs `tp_top`: composed-guards" in md
    assert "- bufs: `no_such_pattern:*`" in md          # stale
    assert main(["dataset", "summary", "--dataset", str(tmp_path / "ds")]) == 0
    assert (tmp_path / "ds" / "summary.md").read_text() == md


def test_triage_errors(tmp_path):
    ip = _ip(tmp_path)
    _triage(ip, [{"key": "a", "match": "b", "verdict": "tp"}])
    with pytest.raises(D.DatasetError, match="exactly one of"):
        D.load_triage(tmp_path / "ds")
    _triage(ip, [{"key": "a", "verdict": "maybe"}])
    with pytest.raises(D.DatasetError, match="verdict must be"):
        D.load_triage(tmp_path / "ds")


def test_named_entries(tmp_path):
    """One top in several entries (e.g. at several parameter settings): each entry's `name`
    names its record, its summary row and its variant comparison; verdicts may use either."""
    ip = _ip(tmp_path, tops=[{"top": "tp_top"}, {"top": "tp_top", "name": "tp_top_b"}])
    [a, b] = D.run(ip, src=SV)
    assert (a.name, b.name) == ("tp_top@baseline.json", "tp_top_b@baseline.json")
    ra, rb = json.loads(a.read_text()), json.loads(b.read_text())
    validate("dataset-record", rb)
    assert "name" not in ra and (rb["top"], rb["name"]) == ("tp_top", "tp_top_b")
    [v] = D.run(ip, src=SV, tops=["tp_top_b"], variant="composed-guards")
    assert v.name == "tp_top_b@composed-guards.json"
    _triage(ip, [{"match": "skid_buffer:*", "verdict": "tp", "by": "t", "tops": ["tp_top_b"]},
                 {"match": "handshake_register:*", "verdict": "tp", "by": "t",
                  "tops": ["tp_top"]}])
    md = D.summarize(ip.parent.parent.parent)
    assert "| bufs | `tp_top` |" in md and "| bufs | `tp_top_b` |" in md
    assert "### bufs `tp_top_b`: composed-guards" in md
    assert "| positive | `skid_buffer` | 2 | 2 | " in md       # two entries, one module
    assert "## Stale verdicts" in md and md.rstrip().endswith("None.")
    ip2 = _ip(tmp_path / "b", tops=[{"top": "tp_top"}, {"top": "tp_top"}])
    with pytest.raises(D.DatasetError, match="share a name: tp_top"):
        D.run(ip2, src=SV)


@pytest.mark.parametrize("top", ["axi_register", "axil_register"])
def test_repo_register_slices(top):
    """verilog-axi register slices at *_REG_TYPE 0 (bypass), 1 (register), 2 (skid buffer):
    the checked-in records find no buffer, only handshake registers, only skid buffers."""
    recs = {D.entry_name(r): r for r in D.load_records(REPO_DATASET)
            if r["ip"] == "verilog-axi" and r["top"] == top and r["variant"] == "baseline"}
    pats = {t: {m["pattern"] for m in recs[f"{top}_t{t}"]["matches"]} for t in (0, 1, 2)}
    assert pats[0] == set() and recs[f"{top}_t0"]["design"]["handshakes"] == 0
    assert pats[1] - {"recurrence"} == {"handshake_register"}
    assert pats[2] == {"skid_buffer"}


def test_run_errors(tmp_path, capsys):
    ip = _ip(tmp_path)
    with pytest.raises(D.DatasetError, match="no such top"):
        D.run(ip, src=SV, tops=["missing"])
    with pytest.raises(D.DatasetError, match="pass --src"):
        D.run(ip)
    ip2 = _ip(tmp_path / "b", tops=[{"top": "tp_top", "reports": {"sta": "nope.txt"}}])
    with pytest.raises(D.DatasetError, match="sta report"):
        D.run(ip2, src=SV)
    assert main(["dataset", "run", str(ip), "--src", str(SV), "--top", "missing"]) == 1
    assert "no such top" in capsys.readouterr().err


def test_gzip_reports(tmp_path):
    src = FIX / "reports" / "wb_dma"
    for f in ("ref_sta.txt", "ref_regs.txt"):
        with gzip.open(tmp_path / (f + ".gz"), "wb") as g:
            g.write((src / f).read_bytes())
    a, b = load_sta(src / "ref_sta.txt"), load_sta(tmp_path / "ref_sta.txt.gz")
    assert len(a.paths) == len(b.paths) and a.wns_ps == b.wns_ps
    assert load_regs(src / "ref_regs.txt") == load_regs(tmp_path / "ref_regs.txt.gz")


def test_repo_dataset():
    """The checked-in dataset: every record valid, every triage file well formed, the
    summary up to date with them."""
    recs = sorted(REPO_DATASET.glob("ips/*/records/*.json"))
    assert recs
    for p in recs:
        rec = json.loads(p.read_text())
        validate("dataset-record", rec)
        assert p.name == f"{D.entry_name(rec)}@{rec['variant']}.json"
        assert p.parent.parent.name == rec["ip"]
        assert p.read_text() == D.dumps(rec)
    for p in sorted(REPO_DATASET.glob("ips/*/ip.yaml")):
        D.load_ip(p)
    D.load_triage(REPO_DATASET)
    assert (REPO_DATASET / "summary.md").read_text() == D.summarize(REPO_DATASET), \
        "analysis/dataset/summary.md is stale: run `fw-hdl-analyze dataset summary`"
