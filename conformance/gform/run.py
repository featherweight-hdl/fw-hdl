#!/usr/bin/env python3
"""G-form conformance suite runner (docs/lrm/04-gform.md, conformance/gform/README.md).

Each case in cases/ is one .sv file whose header carries `// fwc:` keys:
    id        case id (G-<area>-<nn>)
    rule      the LRM rule(s) it exercises (G.5.2, ...)
    expect    accept | reject
    by        for reject: tool (some required tool must reject it) | rule (legal, synthesizable SV that
              the G-form rules reject; only an fw-hdl checker can reject it)
    top       top module (default conf_top)
    desc      one line
    defines   extra defines, space separated (NAME or NAME=VAL)
    files     extra files from lib/, space separated (rv_if.sv is always first)
    fails     for reject/tool: `<check> [regex]`: that check must fail, and its log must match regex
    xfail     `<check> [reason]`: a known tool gap; the LRM accepts the case but this required check fails
    depth     BMC depth (default 12)
    note      free text, shown in the report

Checks (all tools come from PATH):
    elab   yosys read_slang + hierarchy -check                       required
    lint   verilator --lint-only (+define+SYNTHESIS)                 required
    synth  yosys read_slang; synth -flatten; check -assert           required
    bmc    sby bmc (read_slang -DFORMAL -DRV_IF_POISON; smtbmc)      required
    sv2v   sv2v | yosys read_verilog -sv; synth; check -assert       informational

Verdict: accept cases PASS when every required check passes. reject/tool cases PASS when at least one
required check fails (and `fails` matches, if given). accept cases with `xfail` whose only failing
required check is the named one are XFAIL. reject/rule cases report the tools' view and are marked RULE (no checker yet).

Usage: run.py [-o OUTDIR] [-k SUBSTR] [--report FILE] [--checks elab,lint,synth,bmc,sv2v] [-j N]
"""
import argparse, concurrent.futures as cf, os, re, shutil, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIB = HERE / "lib"
REQUIRED = ["elab", "lint", "synth", "bmc"]
ALL = REQUIRED + ["sv2v"]


def parse_case(path):
    meta = {"top": "conf_top", "defines": "", "files": "", "depth": "12", "note": "", "by": "", "desc": "", "fails": "", "xfail": ""}
    for line in path.read_text().splitlines():
        m = re.match(r"\s*//\s*fwc:\s*(\w+)\s+(.*?)\s*$", line)
        if m:
            k, v = m.group(1), m.group(2)
            meta[k] = (meta[k] + " " + v).strip() if k in ("note", "desc") and meta.get(k) else v
    meta.setdefault("id", path.stem)
    meta["path"] = path
    return meta


def run(cmd, log, cwd, timeout=300):
    t0 = time.time()
    with open(log, "w") as f:
        f.write("$ " + (cmd if isinstance(cmd, str) else " ".join(map(str, cmd))) + "\n")
        f.flush()
        try:
            p = subprocess.run(cmd, shell=isinstance(cmd, str), cwd=cwd, stdout=f, stderr=subprocess.STDOUT,
                               timeout=timeout)
            rc = p.returncode
        except subprocess.TimeoutExpired:
            f.write("\nTIMEOUT\n")
            rc = -1
    return rc, time.time() - t0


def first_error(log):
    txt = Path(log).read_text(errors="replace")
    m = re.search(r"Assert failed in (\S+)", txt)
    if m:
        return "assert failed: " + m.group(1)
    pat = re.compile(r"(error|ERROR|%Error|FAIL|unsupported|Unsupported|TIMEOUT|Assert failed|failed)")
    for line in Path(log).read_text(errors="replace").splitlines():
        if line.startswith("$ "):
            continue
        if pat.search(line):
            s = re.sub(r"\S*/(cases|lib)/", "", line.strip())
            return s[:160]
    return ""


def check_case(c, out, checks):
    d = out / c["id"]
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    files = [str(LIB / "rv_if.sv")] + [str(LIB / f) for f in c["files"].split()] + [str(c["path"])]
    defs = c["defines"].split()
    top = c["top"]
    res = {}
    ydefs = " ".join(f"-D{x}" for x in defs) + f" -I{LIB}"
    fl = " ".join(files)

    if "elab" in checks:
        rc, _ = run(["yosys", "-q", "-p", f"read_slang {ydefs} {fl} --top {top}; hierarchy -check -top {top}"],
                    d / "elab.log", d)
        res["elab"] = rc == 0
    if "lint" in checks:
        rc, _ = run(["verilator", "--lint-only", "-Wno-fatal", "-Wno-lint", "-Wno-style", "-Wno-MULTIDRIVEN",
                     "+define+SYNTHESIS", f"-I{LIB}", *[f"+define+{x}" for x in defs], "--top-module", top, *files],
                    d / "lint.log", d)
        res["lint"] = rc == 0
    if "synth" in checks:
        rc, _ = run(["yosys", "-p", f"read_slang {ydefs} {fl} --top {top}; synth -flatten -top {top}; "
                     f"check -assert; stat; write_verilog -noattr {d}/net.v"], d / "synth.log", d)
        res["synth"] = rc == 0
        if rc == 0:
            t = (d / "synth.log").read_text()
            m = re.findall(r"(\d+)\s+\$_S?DFFE?_\w+", t)
            res["ff"] = sum(int(x) for x in m) if m else 0
    if "bmc" in checks:
        sby = d / "bmc.sby"
        sby.write_text(f"""[options]
mode bmc
depth {c['depth']}

[engines]
smtbmc boolector

[script]
read_slang -DFORMAL -DRV_IF_POISON {' '.join('-D' + x for x in defs)} -I. {' '.join(Path(f).name for f in files)} --top {top}
prep -top {top}
setundef -undriven -anyseq
async2sync
check -assert

[files]
{chr(10).join(files)}
{LIB / 'fwc.svh'}
""")
        rc, _ = run(["sby", "-f", str(sby)], d / "bmc.log", d, timeout=600)
        res["bmc"] = rc == 0
    if "sv2v" in checks:
        rc, _ = run(f"sv2v -DSYNTHESIS -I{LIB} {' '.join('-D' + x for x in defs)} {fl} > {d}/sv2v.v && "
                    f"yosys -p 'read_verilog -sv {d}/sv2v.v; synth -flatten -top {top}; check -assert'",
                    d / "sv2v.log", d)
        res["sv2v"] = rc == 0

    req = [k for k in REQUIRED if k in checks]
    ok_all = all(res[k] for k in req)
    if c["expect"] == "accept":
        verdict = "PASS" if ok_all else "FAIL"
        if c["xfail"]:
            ck = c["xfail"].split()[0]
            if not res.get(ck, True) and all(res[k] for k in req if k != ck):
                verdict = "XFAIL"
    elif c["by"] == "tool":
        verdict = "PASS" if not ok_all else "FAIL"
        if c["fails"]:
            ck, _, pat = c["fails"].partition(" ")
            hit = ck in res and not res[ck] and (not pat or re.search(pat, (d / f"{ck}.log").read_text(errors="replace")))
            verdict = "PASS" if hit else "FAIL"
    else:
        verdict = "RULE"
    res["verdict"] = verdict
    res["why"] = ""
    for k in ALL:
        if k in res and not res[k]:
            res["why"] = f"{k}: " + first_error(d / f"{k}.log")
            break
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", "--out", default=str(HERE / "build"))
    ap.add_argument("-k", default="")
    ap.add_argument("--report", default="")
    ap.add_argument("--checks", default=",".join(ALL))
    ap.add_argument("-j", type=int, default=os.cpu_count() or 4)
    a = ap.parse_args()
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    checks = a.checks.split(",")
    cases = [parse_case(p) for p in sorted((HERE / "cases").glob("*.sv")) if a.k in p.stem]
    with cf.ThreadPoolExecutor(a.j) as ex:
        results = dict(zip([c["id"] for c in cases], ex.map(lambda c: check_case(c, out, checks), cases)))

    mark = lambda r, k: "-" if k not in r else ("✔" if r[k] else "✘")
    lines = ["| case | rule | expect | " + " | ".join(ALL) + " | ff | verdict | first failure / note |",
             "|---|---|---|" + "---|" * len(ALL) + "---|---|---|"]
    for c in cases:
        r = results[c["id"]]
        exp = c["expect"] + (f"/{c['by']}" if c["expect"] == "reject" else "")
        why = r["why"] or c["note"]
        if r["why"] and c["note"]:
            why = f"{r['why']} ({c['note']})"
        lines.append(f"| {c['id']} | {c['rule']} | {exp} | " + " | ".join(mark(r, k) for k in ALL) +
                     f" | {r.get('ff', '')} | {r['verdict']} | {why.replace('|', '/')} |")
    n = {v: sum(1 for r in results.values() if r["verdict"] == v) for v in ("PASS", "FAIL", "RULE", "XFAIL")}
    summary = (f"{len(cases)} cases: {n['PASS']} PASS, {n['FAIL']} FAIL, {n['XFAIL']} XFAIL (known tool gap), "
               f"{n['RULE']} RULE (rejected by a G-form rule; no checker yet)")
    table = "\n".join(lines)
    (out / "results.md").write_text(summary + "\n\n" + table + "\n")
    print(table)
    print(summary)
    print(f"logs: {out}/<case>/")
    if a.report:
        Path(a.report).write_text(summary + "\n\n" + table + "\n")
    sys.exit(1 if n["FAIL"] else 0)


if __name__ == "__main__":
    main()
