from fw.hdl.analysis.cli import main


def test_help_runs(capsys):
    assert main([]) == 0
    assert "fw-hdl-analyze" in capsys.readouterr().out


def test_schemas_lists_all(capsys):
    assert main(["schemas"]) == 0
    assert len(capsys.readouterr().out.split()) == 7   # four interfaces, report, dataset-record, kit


def test_patterns_cli(tmp_path):
    import json
    from pathlib import Path

    fix = Path(__file__).parent.parent / "fixtures" / "sv" / "patterns" / "recurrence_pos.sv"
    out = tmp_path / "p.json"
    assert main(["patterns", str(fix), "--top", "rec_pos", "-p", "recurrence",
                 "-o", str(out)]) == 0
    ms = json.loads(out.read_text())["matches"]
    assert sorted(m["signals"][0] for m in ms) == ["rec_pos.a.acc", "rec_pos.c.count",
                                                    "rec_pos.f.s"]


def test_model_and_labels_cli(tmp_path):
    import json
    from pathlib import Path

    fix = Path(__file__).parent.parent / "fixtures" / "sv" / "patterns" / "arbiter_pos.sv"
    mj = tmp_path / "m.json"
    assert main(["model", str(fix), "--top", "arb_pos", "-o", str(mj)]) == 0
    m = json.loads(mj.read_text())
    assert m["top"] == ["arb_pos"] and m["blocks"]
    lj = tmp_path / "l.json"
    # labels from the saved model give the same answer as from RTL
    assert main(["labels", "--design", str(mj), "-o", str(lj)]) == 0
    assert main(["labels", str(fix), "--top", "arb_pos", "-o", str(tmp_path / "r.json")]) == 0
    lab = json.loads(lj.read_text())
    assert lab == json.loads((tmp_path / "r.json").read_text())
    assert lab["top"] == ["arb_pos"]
    assert all("label" in b for b in lab["boundaries"])
