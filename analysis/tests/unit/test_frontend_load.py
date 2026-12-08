import os
from pathlib import Path

import pytest

from fw.hdl.analysis.frontend.load import LoadError, load, read_filelist

FIX = Path(__file__).parent.parent / "fixtures" / "sv"
REPO = Path(__file__).resolve().parents[3]
WB_DMA = REPO / "packages" / "wb_dma" / "rtl" / "verilog"
WB_DMA_PARAMS = {"rf_addr": "4'hb", "pri_sel": "2'd1", "ch_count": 4,
                 **{f"ch{i}_conf": "4'hf" for i in range(4)}}


def _param(inst, name):
    return next(str(p.value) for p in inst.body.parameters if p.name == name)


def test_keyword_shim_needed_for_int_port():
    with pytest.raises(LoadError):
        load([FIX / "old_keywords.v"], top="old_kw")
    ld = load([FIX / "old_keywords.v"], top="old_kw", keyword_shim="1364-2001")
    assert [t.name for t in ld.top_instances()] == ["old_kw"]


def test_locations_map_to_original_file_through_symlink(tmp_path):
    link = tmp_path / "linked.v"
    link.symlink_to(FIX / "old_keywords.v")
    ld = load([str(link)], top="old_kw", keyword_shim="1364-2001")
    inst = ld.top_instances()[0]
    loc = inst.body.definition.location
    assert ld.file_of(loc) == str(link)
    assert ld.line_of(loc) == 2


def test_param_override_changes_width():
    ld = load([FIX / "old_keywords.v"], top="old_kw", keyword_shim="1364-2001", params={"W": 9})
    inst = ld.top_instances()[0]
    assert _param(inst, "W") == "9"
    q = inst.body.find("q")
    assert q.type.bitWidth == 9


def test_error_is_hard_failure_with_diagnostics():
    with pytest.raises(LoadError) as ei:
        load([FIX / "broken.v"], top="broken")
    assert "no_such_signal" in ei.value.diagnostics


def test_filelist(tmp_path):
    (tmp_path / "inc").mkdir()
    f = tmp_path / "a.f"
    f.write_text(f"// comment\n+incdir+inc\n+define+FOO=1+BAR\n{FIX / 'old_keywords.v'}\n")
    fl = read_filelist(f)
    assert fl.incdirs == [str(tmp_path / "inc")]
    assert fl.defines == {"FOO": "1", "BAR": None}
    ld = load(filelist=f, top="old_kw", keyword_shim="1364-2001")
    assert ld.top_instances()[0].name == "old_kw"


@pytest.mark.skipif(not WB_DMA.is_dir(), reason="wb_dma not fetched (ivpm update)")
def test_wb_dma_measured_config():
    files = sorted(str(p) for p in WB_DMA.glob("*.v") if p.name != "wb_dma_defines.v")
    ld = load(files, incdirs=[WB_DMA], top="wb_dma_top", params=WB_DMA_PARAMS,
              keyword_shim="1364-2001")
    top = ld.top_instances()[0]
    assert _param(top, "rf_addr") == "4'b1011"
    assert _param(top, "ch3_conf") == "4'b1111"
    n = 0

    def cb(s):
        nonlocal n
        if s.kind.name == "Instance":
            n += 1
    ld.root.visit(cb)
    assert n == 84  # 83 real + uninstantiated wb_dma_ch_rf_dummy placeholder
    u0 = top.body.find("u0")
    assert ld.file_of(u0.body.definition.location) == str(WB_DMA / "wb_dma_rf.v")
