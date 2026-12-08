"""Trim OpenSTA report_checks output (text and -format json) to a fixture size.

Keeps the first N paths of each path group (they are sorted worst first):
--keep core_clock=100 --keep '*=20'. Text: the report_wns/report_tns/
report_clock_min_period lines after the last path are kept as they are.
  python trim_sta.py ref_sta.txt ref_sta.json OUTDIR [--keep GROUP=N ...]
"""
import argparse
import fnmatch
import json
import os
import re


def _limit(keep, group):
    for pat, n in keep:
        if fnmatch.fnmatch(group, pat):
            return n
    return 0


def trim_text(text, keep):
    parts = re.split(r"(?m)^(?=Startpoint: )", text)
    head, paths = parts[0], parts[1:]
    tail = ""
    if paths:  # summary lines (wns/tns/period) follow the last path
        m = re.search(r"(?m)^\s*\S*\s*slack \((?:MET|VIOLATED)\)\s*\n", paths[-1])
        if m:
            tail = paths[-1][m.end():].lstrip("\n")
            paths[-1] = paths[-1][:m.end()] + "\n\n"
    seen, out = {}, [head]
    for p in paths:
        g = re.search(r"(?m)^Path Group: (\S+)", p).group(1)
        seen[g] = seen.get(g, 0) + 1
        if seen[g] <= _limit(keep, g):
            out.append(p)
    return "".join(out) + tail


def trim_json(doc, keep):
    seen, checks = {}, []
    for c in doc["checks"]:
        g = c.get("path_group", "")
        seen[g] = seen.get(g, 0) + 1
        if seen[g] <= _limit(keep, g):
            checks.append(c)
    return dict(doc, checks=checks)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("txt")
    ap.add_argument("json")
    ap.add_argument("outdir")
    ap.add_argument("--keep", action="append", default=[])
    a = ap.parse_args()
    keep = [(k.split("=")[0], int(k.split("=")[1]))
            for k in (a.keep or ["core_clock=100", "*=20"])]
    keep = keep or [("core_clock", 100), ("*", 20)]
    os.makedirs(a.outdir, exist_ok=True)
    with open(a.txt) as f:
        txt = trim_text(f.read(), keep)
    with open(os.path.join(a.outdir, os.path.basename(a.txt)), "w") as f:
        f.write(txt)
    with open(a.json) as f:
        doc = trim_json(json.load(f), keep)
    with open(os.path.join(a.outdir, os.path.basename(a.json)), "w") as f:
        json.dump(doc, f, indent=1)


if __name__ == "__main__":
    main()
