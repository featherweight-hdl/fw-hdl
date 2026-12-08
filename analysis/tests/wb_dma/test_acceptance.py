"""wb_dma acceptance: the survey report against the hand-written ground truth (expected.yaml).

Plan docs/design/rtl-analysis-plan.md section 8. Each criterion is its own test, so a failure
names it. A known mismatch is a strict xfail with its reason (fixed in the patterns, never by
editing expected.yaml). Unexpected top-10 matches don't fail: they are written to triage.md
(generated) for hand triage into docs/analysis/wb_dma-case-study.md.
"""
import json
import pathlib
import sys

import pytest
import yaml

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "unit"))
from test_frontend_load import WB_DMA  # noqa: E402
from test_emit_report import _survey  # noqa: E402

HERE = pathlib.Path(__file__).parent
TOP = "wb_dma_top"
NEGATIVE_KINDS = ("pin_interface", "cycle_counted", "fixed_delay", "no_reorder")
ELASTIC_LABELS = ("observed", "handshake-shaped")


@pytest.fixture(scope="module")
def exp():
    return yaml.safe_load((HERE / "expected.yaml").read_text())


@pytest.fixture(scope="module")
def rep(tmp_path_factory):
    if not WB_DMA.is_dir():
        pytest.skip("wb_dma not fetched (ivpm update)")
    out = tmp_path_factory.mktemp("survey")
    _survey(out)
    return json.loads((out / "report.json").read_text())


def _abs(rel):
    return TOP if rel == "" else f"{TOP}.{rel}"


def _rel(path):
    return "" if path == TOP else path.removeprefix(TOP + ".")


def _positives(rep):
    """Positive matches in rank order, with their 0-based position among positives."""
    pos = sorted((m for m in rep["matches"] if m["group"] == "positive"), key=lambda m: m["rank"])
    return list(enumerate(pos))


def _under(inst, rel):
    a = _abs(rel)
    return inst == a or inst.startswith(a + ".")


def _owner(sig):
    """Instance part of a signal path (`wb_dma_top.u2.adr0` -> `wb_dma_top.u2`)."""
    return sig.rpartition(".")[0]


def _matches_finding(m, f):
    """Does positive match `m` stand for expected top finding `f`?"""
    mm = m["match"]
    if mm["pattern"] != f["pattern"]:
        return False
    region = f["region"]
    if f["pattern"] == "held_read":
        readers = {_owner(s) for s in mm["signals"]}
        owners = mm["params"].get("owners", [])
        bundle = {_abs(p) for p in f["bundle"]}
        return (_abs(region["reader"]) in readers
                and any(_under(o, r) for o in owners for r in region["owner"])
                and bool(bundle & set(mm["signals"])))
    hit = any(_under(i, region["instance"]) for i in mm["instances"])
    if f.get("registers") and f["pattern"] == "recurrence":
        hit = hit and bool({_abs(r) for r in f["registers"]} & set(mm["signals"]))
    return hit


def _best_rank(rep, f):
    ranks = [i for i, m in _positives(rep) if _matches_finding(m, f)]
    return min(ranks) if ranks else None


def _finding(exp, fid):
    return next(f for f in exp["top_findings"] if f["id"] == fid)


def test_top_held_config(exp, rep):
    f = _finding(exp, "held_config")
    r = _best_rank(rep, f)
    assert r is not None and r < f["rank_within"], f"held_config at positive rank {r}"


def test_top_engine(exp, rep):
    f = _finding(exp, "engine")
    r = _best_rank(rep, f)
    assert r is not None and r < f["rank_within"], f"engine at positive rank {r}"


def test_engine_on_critical_path(exp, rep):
    f = _finding(exp, "engine")
    u2 = _abs(f["region"]["instance"])
    crit = [p for p in rep["paths"] if p["slack_ps"] < 0
            and (_under(p["attributed"]["module_inst"], _rel(u2))
                 or any(_under(h, _rel(u2)) for h in p["hier_pins"]))]
    assert crit, "no violating path starts, ends or passes in the engine"


def test_top_arbiter(exp, rep):
    f = _finding(exp, "arbiter")
    r = _best_rank(rep, f)
    assert r is not None and r < f["rank_within"], f"arbiter at positive rank {r}"


def test_poor_fit(exp, rep):
    got = {(i, m["match"]["pattern"]) for m in rep["matches"] if m["group"] == "poor_fit"
           for i in m["match"]["instances"]}
    missing = [(rel, p["classifier"]) for p in exp["poor_fit"] for rel in p["instances"]
               if (_abs(rel), p["classifier"]) not in got]
    assert not missing


def _boundary_ports(b):
    pre = "" if b["producer"] == TOP else _rel(b["producer"])
    con = "" if b["consumer"] == TOP else _rel(b["consumer"])
    return {f"{pre}.{a}" for a, _ in b["ports"]} | {f"{con}.{c}" for _, c in b["ports"]}


def test_channels(exp, rep):
    allowed = {p for c in exp["channels"] for p in c.get("ports", [])}
    bad = [b["id"] for b in rep["boundaries"] if b["label"] in ELASTIC_LABELS
           and not (_boundary_ports(b) & allowed)]
    assert not bad, f"elastic-labelled boundaries outside the expected channels: {bad}"


def test_negatives(exp, rep):
    allowed: dict[str, set] = {}
    for n in exp["negatives"]:
        for k in n.get("accept_kinds", [n["kind"]]):
            allowed.setdefault(k, set()).update(n["ports"])
    bad = []
    for m in rep["matches"]:
        k = m["match"]["pattern"]
        if k not in NEGATIVE_KINDS:
            continue
        ports = set(m["match"]["params"].get("ports", []))
        if not ports or not ports <= allowed.get(k, set()):
            bad.append((m["key"], sorted(ports - allowed.get(k, set()))))
    assert not bad, f"negative markers outside the expected set: {bad}"


def _arbitration(text):
    return {w.strip().replace(" ", "_") for w in text.split("+")}


def test_shape_prior_arbitration(exp, rep):
    got = {p["value"] for p in rep["shape_priors"] if p["kind"] == "arbitration"}
    assert got == _arbitration(exp["shape_priors"]["arbitration"])


def test_shape_prior_no_buffer(exp, rep):
    assert exp["shape_priors"]["BUF_DEPTH"] == "none"
    assert not [p for p in rep["shape_priors"] if p["kind"] == "fifo_depth"]


def _triage(exp, rep):
    lines = ["# wb_dma triage (generated by tests/wb_dma/test_acceptance.py; do not edit)", "",
             "Triage each entry by hand into docs/analysis/wb_dma-case-study.md as",
             "`false-positive (pattern fixed: ...)` or `overlooked opportunity (recorded)`.", "",
             "## Unexpected top-10 positive matches", ""]
    for i, m in _positives(rep)[:10]:
        if not any(_matches_finding(m, f) for f in exp["top_findings"]):
            mm = m["match"]
            lines.append(f"- {i}: `{m['key']}` ({mm['pattern']}, score {m['score']}) "
                         f"in {', '.join(_rel(x) for x in mm['instances'][:4])}")
    lines += ["", "## Expected top findings: positive rank", ""]
    for f in exp["top_findings"]:
        lines.append(f"- {f['id']} ({f['pattern']}, within {f['rank_within']}): "
                     f"{_best_rank(rep, f)}")
    emitted = {p for m in rep["matches"] if m["match"]["pattern"] in NEGATIVE_KINDS
               for p in m["match"]["params"].get("ports", [])}
    lines += ["", "## Expected negatives not emitted (not a failure)", ""]
    for n in exp["negatives"]:
        miss = [p for p in n["ports"] if p not in emitted]
        if miss:
            lines.append(f"- {n['id']}: {len(miss)} of {len(n['ports'])} ports not marked")
    labels = sorted({b["label"] for b in rep["boundaries"]})
    lines += ["", "## Boundary labels", "", f"- labels emitted: {', '.join(labels)}"]
    kinds = sorted({p["kind"] for p in rep["shape_priors"]})
    lines += ["", "## Shape priors", "", f"- kinds emitted: {', '.join(kinds) or 'none'}",
              f"- expected (ref row): {', '.join(k for k in exp['shape_priors'] if k != 'source')}"]
    return "\n".join(lines) + "\n"


def test_triage_written(exp, rep):
    text = _triage(exp, rep)
    (HERE / "triage.md").write_text(text)
    assert text == _triage(exp, rep)


def test_case_study_triages_every_entry(exp, rep):
    """Each unexpected top-10 key and each missing negative is named in the case study."""
    study = (HERE.parents[2] / "docs" / "analysis" / "wb_dma-case-study.md").read_text()
    keys = [m["key"] for _, m in _positives(rep)[:10]
            if not any(_matches_finding(m, f) for f in exp["top_findings"])]
    emitted = {p for m in rep["matches"] if m["match"]["pattern"] in NEGATIVE_KINDS
               for p in m["match"]["params"].get("ports", [])}
    keys += [n["id"] for n in exp["negatives"] if set(n["ports"]) - emitted]
    assert keys and [k for k in keys if k not in study] == []
