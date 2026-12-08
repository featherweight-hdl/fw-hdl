"""`fw-hdl-analyze` command-line entry point."""

from __future__ import annotations

import argparse
import sys

from fw.hdl.analysis import __version__


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="fw-hdl-analyze",
        description="Survey existing RTL for latency-insensitive (procs + channels) "
        "opportunities. Reads RTL, synthesis reports and traces; never edits the RTL.",
    )
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="cmd", metavar="<command>")
    sub.add_parser("schemas", help="list the interface JSON Schemas shipped with the tool")
    t = sub.add_parser("traces", help="per-handshake stall/throughput counts from a VCD")
    t.add_argument("rtl", nargs="*", help="RTL files (or use --filelist / --design)")
    t.add_argument("--filelist", "-f", help="RTL filelist")
    t.add_argument("--design", help="model JSON (Design.to_dict) instead of RTL")
    t.add_argument("--top", required=True, help="model top module")
    t.add_argument("--vcd", required=True, help="VCD file (.vcd or .vcd.gz)")
    t.add_argument("--scope", required=True, help="VCD scope of the model top, e.g. tb.dut")
    t.add_argument("--clock", default="clk", help="clock port of the top (or full VCD name)")
    t.add_argument("--start", type=int, help="first VCD time to count")
    t.add_argument("--end", type=int, help="last VCD time to count")
    t.add_argument("--min-stall-cycles", type=int, default=None,
                   help="'observed' needs at least this many stall cycles (default 100)")
    t.add_argument("--min-stall-episodes", type=int, default=None,
                   help="'observed' needs at least this many stall episodes (default 20)")
    t.add_argument("-o", "--output", help="write JSON here (default stdout)")
    q = sub.add_parser("patterns", help="structural pattern matches (JSON)")
    _design_args(q)
    q.add_argument("--pattern", "-p", action="append", help="only this pattern (repeatable)")
    q.add_argument("-o", "--output", help="write JSON here (default stdout)")
    m = sub.add_parser("model", help="the design model (Design.to_dict JSON)")
    _design_args(m)
    m.add_argument("-o", "--output", help="write JSON here (default stdout)")
    lb = sub.add_parser("labels", help="block boundaries with latency-tolerance labels (JSON)")
    _design_args(lb)
    _vcd_args(lb)
    lb.add_argument("-o", "--output", help="write JSON here (default stdout)")
    v = sub.add_parser("survey", help="ranked findings, boundaries and priors (report.json)")
    _design_args(v)
    v.add_argument("--sta-report", help="OpenSTA report_checks text (or ORFS log)")
    v.add_argument("--regs", help="flop instance -> RTL register map (needed to attribute paths)")
    v.add_argument("--area-report", help="yosys `stat -liberty` output (hierarchy kept)")
    _vcd_args(v)
    v.add_argument("--date", help="date to record in provenance (default none: reproducible)")
    v.add_argument("-o", "--output", required=True, help="output directory")
    c = sub.add_parser("confirm", help="record a designer's yes (fact) or no (negative) "
                       "in a boundary contract")
    c.add_argument("contract", help="contract YAML (rewritten in place)")
    c.add_argument("--boundary", required=True, help="boundary id, e.g. wb_dma_de->wb_dma_rf")
    a = c.add_mutually_exclusive_group(required=True)
    a.add_argument("--fact", help="the designer's statement (a yes)")
    a.add_argument("--negative", choices=["fixed-delay", "cycle-counted", "multi-writer"],
                   help="the designer's reason this boundary must stay as is (a no)")
    c.add_argument("--evidence", help="with --negative: the designer's words")
    c.add_argument("--by", required=True, help="who answered; must be 'designer'")
    c.add_argument("--date", help="date of the answer, YYYY-MM-DD (default today)")
    c.add_argument("--enable", help="held boundary: signal while which the bundle is stable")
    c.add_argument("--valid", help="channel boundary: the valid signal")
    c.add_argument("--ready", help="channel boundary: the ready signal")
    sc = sub.add_parser("scaffold", help="fw-hdl SV skeleton for the module of one finding")
    _design_args(sc)
    sc.add_argument("--report", required=True, help="report.json from survey")
    sc.add_argument("--finding", required=True,
                    help="match key or finding id, e.g. recurrence:wb_dma_top.u2.adr0_cnt")
    sc.add_argument("--contracts",
                    help="the survey's contracts/ directory: confirmed channels become bundles")
    sc.add_argument("-o", "--output", required=True, help="output directory")
    ds = sub.add_parser("dataset", help="aggregated survey records across IPs "
                        "(analysis/dataset/README.md)")
    dsub = ds.add_subparsers(dest="dataset_cmd", metavar="<action>", required=True)
    dr = dsub.add_parser("run", help="survey an IP's tops (ip.yaml) and write their records")
    dr.add_argument("ip", help="the IP's ip.yaml (<dataset>/ips/<ip>/ip.yaml)")
    dr.add_argument("--top", action="append", help="only this top (repeatable)")
    dr.add_argument("--variant", default="baseline", help="model variant (default baseline)")
    dr.add_argument("--src", help="source checkout (default $IVPM_PACKAGES/<source.package>)")
    dr.add_argument("--reports", help="directory the tops' report paths are relative to "
                    "(default: the ip.yaml directory)")
    dr.add_argument("--dataset", help="dataset directory (default: three levels above ip.yaml)")
    dsm = dsub.add_parser("summary", help="write summary.md over all records and triage")
    dsm.add_argument("--dataset", default="analysis/dataset",
                     help="dataset directory (default analysis/dataset)")
    return p


def _dataset(args) -> int:
    from fw.hdl.analysis import dataset as D

    try:
        if args.dataset_cmd == "run":
            for p in D.run(args.ip, dataset=args.dataset, tops=args.top, variant=args.variant,
                           src=args.src, reports=args.reports):
                print(p)
        else:
            print(D.write_summary(args.dataset))
    except D.DatasetError as e:
        print(f"fw-hdl-analyze dataset: {e}", file=sys.stderr)
        return 1
    return 0


def _design_args(q) -> None:
    q.add_argument("rtl", nargs="*", help="RTL files (or use --filelist / --design)")
    q.add_argument("--filelist", "-f", help="RTL filelist")
    q.add_argument("--design", help="model JSON (Design.to_dict) instead of RTL")
    q.add_argument("--top", help="top module (required with RTL)")
    q.add_argument("-I", "--incdir", action="append", default=[], help="include directory")
    q.add_argument("-G", "--param", action="append", default=[],
                   help="top parameter override NAME=VALUE")
    q.add_argument("--keyword-shim", help="old-Verilog keyword set, e.g. 1364-2001")
    q.add_argument("--variant", help="model variant for A/B runs (default: baseline): "
                   "composed-guards")


def _vcd_args(q) -> None:
    q.add_argument("--vcd", help="VCD trace for handshake labels (.vcd or .vcd.gz)")
    q.add_argument("--vcd-scope", help="VCD scope of the top, e.g. tb.dut")
    q.add_argument("--clock", default="clk", help="clock port of the top (with --vcd)")


def _vcd_stats(args, design):
    """HandshakeStats from --vcd, or None."""
    if not args.vcd:
        return None
    from fw.hdl.analysis.traces import handshakes as th

    if not args.vcd_scope:
        raise SystemExit("--vcd needs --vcd-scope")
    top = design.top[0]
    clock = args.clock if "." in args.clock else f"{top}.{args.clock}"
    return th.handshake_stats(args.vcd, design.handshakes, top=top,
                              scope=args.vcd_scope, clock=clock)


def _emit_json(obj, output) -> None:
    import json

    from fw.hdl.analysis.emit.report import _canon

    text = json.dumps(_canon(obj), indent=2)
    if output:
        with open(output, "w") as f:
            f.write(text + "\n")
    else:
        print(text)


def _load_design(args):
    import json

    if args.design:
        from fw.hdl.analysis.model import Design

        with open(args.design) as f:
            return Design.from_dict(json.load(f))
    from fw.hdl.analysis.frontend.load import load
    from fw.hdl.analysis.model import build_design

    params = dict(kv.split("=", 1) for kv in args.param)
    kw = {"keyword_shim": args.keyword_shim} if args.keyword_shim else {}
    return build_design(load(args.rtl, filelist=args.filelist, top=args.top,
                             incdirs=args.incdir, params=params or None, **kw),
                        variant=args.variant)


def _survey(args) -> int:
    from pathlib import Path

    import json

    from fw.hdl.analysis.emit.candidates import write_candidates
    from fw.hdl.analysis.emit.markdown import write_markdown
    from fw.hdl.analysis.emit.report import dumps, write_report

    design = _load_design(args)
    rep = _build_survey(args, design)
    out = write_report(rep, Path(args.output) / "report.json")
    canon = json.loads(dumps(rep))
    md = write_markdown(canon, Path(args.output) / "report.md", design)
    print(out)
    print(md)
    for p in write_candidates(canon, design, args.output):
        print(p)
    return 0


def _build_survey(args, design) -> dict:
    """report.json (dict) for parsed `survey` arguments and their loaded design."""
    from fw.hdl.analysis.emit.report import build_report, file_digest
    from fw.hdl.analysis import reports as rp

    inputs = [dict(role="rtl", **file_digest(f)) for f in args.rtl]
    if args.filelist:
        inputs.append(dict(role="filelist", **file_digest(args.filelist)))
    if args.design:
        inputs.append(dict(role="design", **file_digest(args.design)))
    sta = regs = area = stats = None
    if args.sta_report:
        sta = rp.load_sta(args.sta_report)
        inputs.append(dict(role="sta", **file_digest(args.sta_report)))
    if args.regs:
        regs = rp.load_regs(args.regs)
        inputs.append(dict(role="regs", **file_digest(args.regs)))
    if args.area_report:
        area = rp.load_yosys_stat(args.area_report)
        inputs.append(dict(role="area", **file_digest(args.area_report)))
    stats = _vcd_stats(args, design)
    if args.vcd:
        inputs.append(dict(role="vcd", **file_digest(args.vcd)))
    prov = {"top": ",".join(design.top), "inputs": inputs,
            "params": dict(kv.split("=", 1) for kv in args.param)}
    if args.date:
        prov["date"] = args.date
    if args.variant not in (None, "baseline"):
        prov["variant"] = args.variant
    return build_report(design, sta=sta, regs=regs, area=area, stats=stats, provenance=prov)


def _patterns(args) -> int:
    from fw.hdl.analysis.patterns import match_all

    design = _load_design(args)
    _emit_json({"matches": [m.to_dict() for m in match_all(design, args.pattern)]},
               args.output)
    return 0


def _model(args) -> int:
    _emit_json(_load_design(args).to_dict(), args.output)
    return 0


def _labels(args) -> int:
    from fw.hdl.analysis.rank.boundaries import boundaries

    design = _load_design(args)
    bs = boundaries(design, stats=_vcd_stats(args, design))
    _emit_json({"top": list(design.top), "boundaries": [b.to_dict() for b in bs]},
               args.output)
    return 0


def _traces(args) -> int:
    import json

    from fw.hdl.analysis.traces import handshakes as th

    if args.design:
        from fw.hdl.analysis.model import Design

        with open(args.design) as f:
            design = Design.from_dict(json.load(f))
    else:
        from fw.hdl.analysis.frontend.load import load
        from fw.hdl.analysis.model import build_design

        design = build_design(load(args.rtl, filelist=args.filelist, top=args.top))
    clock = args.clock if "." in args.clock else f"{args.top}.{args.clock}"
    stats = th.handshake_stats(
        args.vcd, design.handshakes, top=args.top, scope=args.scope, clock=clock,
        min_stall_cycles=th.MIN_STALL_CYCLES if args.min_stall_cycles is None
        else args.min_stall_cycles,
        min_stall_episodes=th.MIN_STALL_EPISODES if args.min_stall_episodes is None
        else args.min_stall_episodes,
        start=args.start, end=args.end)
    text = json.dumps({"vcd": args.vcd, "scope": args.scope, "clock": clock,
                       "handshakes": [s.to_dict() for s in stats]}, indent=2)
    if args.output:
        with open(args.output, "w") as f:
            f.write(text + "\n")
    else:
        print(text)
    return 0


def _confirm(args) -> int:
    import datetime

    from fw.hdl.analysis.emit.confirm import ConfirmError, confirm_fact, confirm_negative

    try:
        if args.fact is not None:
            date = args.date or datetime.date.today().isoformat()
            changed = confirm_fact(args.contract, args.boundary, args.fact, args.by, date,
                                   enable=args.enable, valid=args.valid, ready=args.ready)
        else:
            changed = confirm_negative(args.contract, args.boundary, args.negative, args.by,
                                       evidence=args.evidence)
    except ConfirmError as e:
        print(f"fw-hdl-analyze confirm: {e}", file=sys.stderr)
        return 1
    print(f"{args.contract}: {args.boundary} " + ("updated" if changed else "unchanged"))
    return 0


def _scaffold(args) -> int:
    import json

    from fw.hdl.analysis.emit.scaffold import ScaffoldError, write_scaffold
    from fw.hdl.analysis.frontend.load import load
    from fw.hdl.analysis.model import build_design

    if args.design or not (args.rtl or args.filelist):
        print("fw-hdl-analyze scaffold: needs the RTL (it quotes the original logic)",
              file=sys.stderr)
        return 1
    params = dict(kv.split("=", 1) for kv in args.param)
    kw = {"keyword_shim": args.keyword_shim} if args.keyword_shim else {}
    loaded = load(args.rtl, filelist=args.filelist, top=args.top, incdirs=args.incdir,
                  params=params or None, **kw)
    with open(args.report) as f:
        report = json.load(f)
    try:
        paths = write_scaffold(loaded, build_design(loaded), report, args.finding, args.output,
                               args.contracts)
    except ScaffoldError as e:
        print(f"fw-hdl-analyze scaffold: {e}", file=sys.stderr)
        return 1
    for p in paths:
        print(p)
    return 0


def main(argv: list[str] | None = None) -> int:
    p = build_parser()
    args = p.parse_args(argv)
    if args.cmd is None:
        p.print_help()
        return 0
    if args.cmd == "schemas":
        from fw.hdl.analysis.schemas import list_schemas

        for name in list_schemas():
            print(name)
        return 0
    if args.cmd == "traces":
        return _traces(args)
    if args.cmd == "patterns":
        return _patterns(args)
    if args.cmd == "survey":
        return _survey(args)
    if args.cmd == "model":
        return _model(args)
    if args.cmd == "labels":
        return _labels(args)
    if args.cmd == "confirm":
        return _confirm(args)
    if args.cmd == "scaffold":
        return _scaffold(args)
    if args.cmd == "dataset":
        return _dataset(args)
    p.error(f"unknown command {args.cmd}")
    return 2


if __name__ == "__main__":
    sys.exit(main())
