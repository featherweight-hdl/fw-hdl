"""The wb_dma report fixtures (plan section 6) are present and have the expected shape."""
import json
import os
import re
import shutil
import subprocess

import pytest

FIX = os.path.join(os.path.dirname(__file__), "..", "fixtures", "reports", "wb_dma")
FLOW = os.path.join(os.path.dirname(__file__), "..", "..", "flows", "wb_dma")


def _read(name):
    with open(os.path.join(FIX, name)) as f:
        return f.read()


def test_sta_text_groups_and_summary():
    txt = _read("ref_sta.txt")
    groups = re.findall(r"(?m)^Path Group: (\S+)", txt)
    assert groups.count("core_clock") == 100
    assert re.search(r"(?m)^wns max -10\.809$", txt)
    assert re.search(r"(?m)^core_clock period_min = 20\.81", txt)


def test_sta_json_matches_text():
    doc = json.loads(_read("ref_sta.json"))
    core = [c for c in doc["checks"] if c["path_group"] == "core_clock"]
    assert len(core) == 100
    ends = re.findall(r"(?m)^Endpoint: (\S+)", _read("ref_sta.txt"))
    assert core[0]["endpoint"].split("/")[0] in ends


def test_register_map():
    rows = [line.split() for line in _read("ref_regs.txt").splitlines()]
    assert len(rows) == 1984
    assert sum("isolatch" in r[1] for r in rows) == 204
    csr0 = next(r for r in rows if r[3] == "u0.csr_r[0]")
    assert csr0[1] == "sky130_fd_sc_hd__dfrtp_1" and csr0[2] == csr0[0] + "/Q"


def test_area_and_orfs():
    area = _read("ref_area.txt")
    assert "=== wb_dma_ch_sel$wb_dma_top.u1 ===" in area
    qor = json.loads(_read("orfs_ref/qor.json"))
    assert qor["design"] == "wb_dma_syn_ref" and qor["cell_area_um2"] > 0


@pytest.mark.eda
def test_flow_reproduces_top_endpoints(tmp_path):
    pk = os.environ.get("IVPM_PACKAGES")
    if not pk or not os.path.exists(os.path.join(pk, "yosys", "bin", "yosys")):
        pytest.skip("IVPM_PACKAGES with yosys not available")
    if not os.environ.get("FW_HDL_ANALYSIS_EDA"):
        pytest.skip("set FW_HDL_ANALYSIS_EDA=1 to re-run the flow (~40 s)")
    script = os.path.join(FLOW, "ref_reports.sh")
    for stage in ("synth", "sta"):
        subprocess.run([shutil.which("bash"), script, stage, str(tmp_path)], check=True)
    top = lambda t: sorted(re.findall(r"(?m)^Endpoint: (\S+)", t)[:10])  # noqa: E731
    assert top((tmp_path / "ref_sta.txt").read_text()) == top(_read("ref_sta.txt"))
