"""wb_conmax, the second design (plan section 5 "M8"): the survey runs and its report is valid."""
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from fw.hdl.analysis.schemas import validate

REPO = Path(__file__).resolve().parents[3]
WB_CONMAX = REPO / "packages" / "wb_conmax" / "rtl" / "verilog"


@pytest.mark.skipif(not WB_CONMAX.is_dir(), reason="wb_conmax not fetched (ivpm update)")
@pytest.mark.skipif(not shutil.which("fw-hdl-analyze"), reason="fw-hdl-analyze not on PATH")
def test_survey_wb_conmax(tmp_path):
    srcs = sorted(str(p) for p in WB_CONMAX.glob("*.v") if "defines" not in p.name)
    out = tmp_path / "out"
    r = subprocess.run(["fw-hdl-analyze", "survey", *srcs, "--top", "wb_conmax_top",
                        "-I", str(WB_CONMAX), "--keyword-shim", "1364-2001", "-o", str(out)],
                       cwd=REPO, env=os.environ, capture_output=True, text=True)
    assert r.returncode == 0, (r.stdout + r.stderr)[-2000:]
    rep = json.loads((out / "report.json").read_text())
    validate("report", rep)
    assert rep["summary"]["top"] == ["wb_conmax_top"]
    assert rep["matches"] and rep["boundaries"]
    assert (out / "report.md").is_file()
