"""`scaffold` (plan section 5 "M7"): an fw-hdl SV skeleton that fw.hdl.fe.sv.scan accepts."""
import json
from pathlib import Path

import pytest
import yaml

from fw.hdl.analysis.cli import main
from fw.hdl.analysis.emit.report import build_report, dumps
from fw.hdl.analysis.emit.scaffold import ScaffoldError, render, write_scaffold
from fw.hdl.analysis.frontend.load import load
from fw.hdl.analysis.model import build_design

from test_emit_report import FIX, PAT, WB_DMA, WB_DMA_PARAMS, wb

SV = Path(__file__).parent.parent / "fixtures" / "sv"

scan = pytest.importorskip("fw.hdl.fe.sv.scan").scan


def _scan_ok(out: Path, pkg: str) -> list[str]:
    r = scan([str(out / pkg)], incdirs=[str(out)])
    assert r.ok, [str(d) for d in r.diags]
    return r.classes


def test_scaffold_fixture(tmp_path):
    ld = load([PAT / "recurrence_ctl.sv"], top="rec_ctl")
    d = build_design(ld)
    rep = json.loads(dumps(build_report(d)))
    m = next(m for m in rep["matches"] if m["key"].startswith("recurrence:"))
    key = m["key"]
    paths = write_scaffold(ld, d, rep, key, tmp_path)
    mod = d.instances[m["match"]["instances"][0]].module
    assert [p.name for p in paths] == [f"{mod}_fw_pkg.sv", f"{mod}_fw.svh",
                                       "fw_hdl_annotations.yaml"]
    assert _scan_ok(tmp_path, f"{mod}_fw_pkg.sv") == [f"{mod}_fw"]
    svh = (tmp_path / f"{mod}_fw.svh").read_text()
    assert "fw_input #(bit) clk" not in svh and "fw_input #(bit) rst" not in svh   # domains
    assert "implements fw_reset_state_if, fw_step_if, fw_comb_if" in svh
    assert "// |   always @(posedge clk)" in svh and "// | assign t = tgl & rd;" in svh
    assert render(ld, d, rep, key) == render(ld, d, rep, key)    # reproducible
    with pytest.raises(ScaffoldError):
        render(ld, d, rep, "recurrence:no.such")


@wb
def test_scaffold_wb_dma_engine(tmp_path):
    files = sorted(str(p) for p in WB_DMA.glob("*.v") if p.name != "wb_dma_defines.v")
    rtl = [*files, "--top", "wb_dma_top", "-I", str(WB_DMA), "--keyword-shim", "1364-2001",
           *[a for k, v in WB_DMA_PARAMS.items() for a in ("-G", f"{k}={v}")]]
    assert main(["survey", *rtl, "--sta-report", str(FIX / "ref_sta.txt"),
                 "--regs", str(FIX / "ref_regs.txt"), "--area-report", str(FIX / "ref_area.txt"),
                 "-o", str(tmp_path / "s")]) == 0
    rep = str(tmp_path / "s" / "report.json")
    finding = "recurrence:wb_dma_top.u2.adr0_cnt"
    assert main(["scaffold", *rtl, "--report", rep, "--finding", finding,
                 "-o", str(tmp_path / "f")]) == 0
    assert _scan_ok(tmp_path / "f", "wb_dma_de_fw_pkg.sv") == ["wb_dma_de_fw"]
    svh = (tmp_path / "f" / "wb_dma_de_fw.svh").read_text()
    assert "fw_signal #(bit [29:0]) adr0_cnt;" in svh            # the finding's register
    assert "fw_output #(bit [31:0]) mast0_adr;" in svh and "mast0_adr_r" not in svh
    assert "// Boundary u1->u2 (in from wb_dma_top.u1, label unknown)" in svh
    assert "// Child u0 (wb_dma_inc30r)" in svh
    assert main(["scaffold", *rtl, "--report", rep, "--finding", "nope",
                 "-o", str(tmp_path / "g")]) == 1


def _hs():
    ld = load([SV / "handshake.sv"], top="handshake")
    d = build_design(ld)
    return ld, d, json.loads(dumps(build_report(d)))


def test_scaffold_channels(tmp_path):
    """A handshake boundary is one fw_rv_if bundle: mirror on the consumer, bundle on the
    producer; the RTL module gets a reference annotation."""
    from fw.hdl.analysis.schemas import validate
    ld, d, rep = _hs()
    write_scaffold(ld, d, rep, "recurrence:handshake.c0.busy", tmp_path / "c")
    assert _scan_ok(tmp_path / "c", "cons_fw_pkg.sv")[0] == "cons_fw"
    svh = (tmp_path / "c" / "cons_fw.svh").read_text()
    assert "fw_mirror #(fw_rv_if #(bit [7:0])) in;" in svh
    assert 'in = fw_mirror #(fw_rv_if #(bit [7:0]))::create("in", this);' in svh
    assert "in_valid" not in svh.split("class ")[1].split("build()")[0]   # no loose ports
    assert "fw_output #(bit [7:0]) q;" in svh
    ann = yaml.safe_load((tmp_path / "c" / "fw_hdl_annotations.yaml").read_text())
    assert ann == {"cons": {"role": "reference", "src": "cons_fw_pkg.sv::cons_fw"}}
    validate("annotation", ann)
    # producer side: a match naming p0
    rep["matches"].append({"key": "x:p0", "match": {"instances": ["handshake.p0"]}})
    write_scaffold(ld, d, rep, "x:p0", tmp_path / "p")
    assert _scan_ok(tmp_path / "p", "prod_fw_pkg.sv")[0] == "prod_fw"
    svh = (tmp_path / "p" / "prod_fw.svh").read_text()
    assert "fw_bundle #(fw_rv_if #(bit [7:0])) out;" in svh
    assert "fw_input #(bit [7:0]) din;" in svh and "out_ready" not in svh.split("build()")[0] \
        .split("class ")[1]


def test_scaffold_confirmed_contract(tmp_path):
    """Without a found handshake, a designer-confirmed channel contract makes the bundle."""
    ld, d, rep = _hs()
    for b in rep["boundaries"]:
        b["handshake"], b["kind"] = None, None
    key = "recurrence:handshake.c0.busy"
    assert "fw_mirror" not in render(ld, d, rep, key)["cons_fw.svh"]
    cdir = tmp_path / "contracts"
    cdir.mkdir()
    fact = {"stmt": "data held under stall", "by": "designer", "date": "2026-12-08",
            "assertion": "in_valid && !in_ready |=> $stable({in_data}) && in_valid"}
    contract = {"module": "cons", "boundaries": [
        {"id": "prod->cons", "signals": ["in_data", "in_valid"], "label": "unknown",
         "kind": "channel", "facts": [fact], "negative": None, "evidence": []}]}
    (cdir / "cons.contract.yaml").write_text(yaml.safe_dump(contract))
    out = render(ld, d, rep, key, cdir)
    assert "fw_mirror #(fw_rv_if #(bit [7:0])) in;" in out["cons_fw.svh"]
    assert "designer-confirmed contract" in out["cons_fw.svh"]
    assert yaml.safe_load(out["fw_hdl_annotations.yaml"])["cons"]["contract"] \
        == "contracts/cons.contract.yaml"
    contract["boundaries"][0]["facts"] = []                  # unconfirmed: ports stay
    (cdir / "cons.contract.yaml").write_text(yaml.safe_dump(contract))
    assert "fw_mirror" not in render(ld, d, rep, key, cdir)["cons_fw.svh"]
