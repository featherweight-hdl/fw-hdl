"""The rtl-* skills (plan section 5 M5) only name commands and flags the CLI has, and their
worked examples run."""
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from fw.hdl.analysis.cli import build_parser

from test_frontend_load import WB_DMA

REPO = Path(__file__).resolve().parents[3]
SKILLS = REPO / "skills"


def _skill(name: str) -> tuple[dict, str]:
    text = (SKILLS / name / "SKILL.md").read_text()
    _, front, body = text.split("---\n", 2)
    return yaml.safe_load(front), body


def _subparsers() -> dict:
    p = build_parser()
    act = next(a for a in p._actions if a.choices and isinstance(a.choices, dict))
    return act.choices


def _example(body: str) -> str:
    sec = body.split("## Worked example", 1)[1]
    return re.search(r"```sh\n(.*?)```", sec, re.S).group(1)


@pytest.mark.parametrize("name", ["rtl-survey", "rtl-confirm", "rtl-scaffold"])
def test_skill_front_matter_and_commands(name):
    front, body = _skill(name)
    assert front["name"] == name and len(front["description"]) > 50
    subs = _subparsers()
    used = set(re.findall(r"fw-hdl-analyze (\w+)", body))
    assert used and used <= set(subs), used - set(subs)
    flags = {o for u in used for a in subs[u]._actions for o in a.option_strings}
    named = set(re.findall(r"`(--[a-z][a-z-]*)", body)) | set(re.findall(r" (--[a-z][a-z-]*)", body))
    assert named <= flags, named - flags


@pytest.mark.skipif(not WB_DMA.is_dir(), reason="wb_dma not fetched (ivpm update)")
@pytest.mark.skipif(not shutil.which("fw-hdl-analyze"), reason="fw-hdl-analyze not on PATH")
def test_survey_worked_example(tmp_path):
    _, body = _skill("rtl-survey")
    cmd = _example(body).replace("out/wb_dma", str(tmp_path / "out")).replace(
        "logs/survey.log", str(tmp_path / "survey.log"))
    r = subprocess.run(["bash", "-ec", cmd], cwd=REPO, env=os.environ)
    assert r.returncode == 0, (tmp_path / "survey.log").read_text()[-2000:]
    rep = json.loads((tmp_path / "out" / "report.json").read_text())
    f0 = rep["findings"][0]                         # the numbers the example quotes
    assert f0["id"] == "critical_path_at_boundary:0" and f0["worst_slack_ps"] == -10809
    assert f0["instances"] == ["wb_dma_top.u2", "wb_dma_top.u0"]
    assert sorted(p.name for p in (tmp_path / "out" / "contracts").iterdir()) == [
        "wb_dma_ch_sel.contract.yaml", "wb_dma_rf.contract.yaml"]


@pytest.mark.skipif(not WB_DMA.is_dir(), reason="wb_dma not fetched (ivpm update)")
@pytest.mark.skipif(not shutil.which("fw-hdl-analyze"), reason="fw-hdl-analyze not on PATH")
def test_confirm_worked_example(tmp_path):
    _, body = _skill("rtl-confirm")
    cmd = _example(body).replace("out/wb_dma", str(tmp_path / "out")).replace(
        "logs/survey.log", str(tmp_path / "survey.log"))
    r = subprocess.run(["bash", "-ec", cmd], cwd=REPO, env=os.environ,
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr + (tmp_path / "survey.log").read_text()[-2000:]
    assert r.stdout.strip().endswith("updated")
    c = yaml.safe_load((tmp_path / "out" / "contracts" / "wb_dma_rf.contract.yaml").read_text())
    (b,) = c["boundaries"]                          # the claims the example makes
    assert b["id"] == "wb_dma_de->wb_dma_rf" and b["kind"] == "held" and b["label"] == "unknown"
    assert b["facts"][0]["assertion"].startswith("dma_busy |-> $stable({de_adr0, de_adr0_we, ")


@pytest.mark.skipif(not WB_DMA.is_dir(), reason="wb_dma not fetched (ivpm update)")
@pytest.mark.skipif(not shutil.which("fw-hdl-analyze"), reason="fw-hdl-analyze not on PATH")
def test_scaffold_worked_example(tmp_path):
    from fw.hdl.fe.sv.scan import scan

    _, body = _skill("rtl-scaffold")
    cmd = _example(body).replace("out/wb_dma", str(tmp_path / "out")).replace(
        "logs/survey.log", str(tmp_path / "survey.log"))
    r = subprocess.run(["bash", "-ec", cmd], cwd=REPO, env=os.environ,
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr + (tmp_path / "survey.log").read_text()[-2000:]
    out = tmp_path / "out" / "scaffold"
    assert r.stdout.split() == [str(out / n) for n in (
        "wb_dma_de_fw_pkg.sv", "wb_dma_de_fw.svh", "fw_hdl_annotations.yaml")]
    svh = (out / "wb_dma_de_fw.svh").read_text()      # the claims the example makes
    assert "fw_signal #(bit [29:0]) adr0_cnt;" in svh and "fw_bundle" not in svh
    assert "// Child u0 (wb_dma_inc30r): TODO model or wrap (fw_extern_if)" in svh
    assert "label unknown" in svh
    s = scan([str(out / "wb_dma_de_fw_pkg.sv")], incdirs=[str(out)])
    assert s.ok and s.classes == ["wb_dma_de_fw"]
    patch = yaml.safe_load(body.split("The patch is:", 1)[1].split("```yaml\n", 1)[1]
                           .split("```", 1)[0])
    assert yaml.safe_load((out / "fw_hdl_annotations.yaml").read_text()) == patch
