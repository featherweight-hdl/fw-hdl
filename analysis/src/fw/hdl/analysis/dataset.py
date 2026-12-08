"""Analysis dataset: survey results aggregated across IPs (analysis/dataset/README.md).

Layout under a dataset directory:

    ips/<ip>/ip.yaml                     descriptor: source, RTL, tops (hand-written)
    ips/<ip>/triage.yaml                 verdicts on match keys (hand-written, optional)
    ips/<ip>/records/<name>@<variant>.json  one record per top entry and model variant (generated)
    summary.md                           across all IPs (generated)

`run` surveys each top of one IP (the `survey` command's code path) and writes its records;
`summarize` reads every record and triage file. Records hold no absolute paths or dates, so
they are byte-identical across runs; a change in a record is a change in the tool or the
inputs (`inputs` digests).
"""
from __future__ import annotations

import fnmatch
import hashlib
import json
import os
from pathlib import Path

import yaml

FORMAT = "fw-hdl-analysis/dataset-record"
VERSION = 1
VERDICTS = ("tp", "fp", "noise")
_TOP_N = 10


class DatasetError(Exception):
    pass


# ---- descriptors ------------------------------------------------------------

def load_ip(path: str | Path) -> dict:
    """Read and check an ip.yaml descriptor."""
    ip = yaml.safe_load(Path(path).read_text()) or {}
    for k in ("ip", "source", "rtl", "tops"):
        if k not in ip:
            raise DatasetError(f"{path}: missing `{k}`")
    if not ip["source"].get("repo") or not ip["source"].get("commit"):
        raise DatasetError(f"{path}: `source` needs `repo` and `commit`")
    if not ip["tops"]:
        raise DatasetError(f"{path}: `tops` is empty")
    for t in ip["tops"]:
        if "top" not in t:
            raise DatasetError(f"{path}: every entry in `tops` needs `top`")
    names = [entry_name(t) for t in ip["tops"]]
    dup = sorted({n for n in names if names.count(n) > 1})
    if dup:
        raise DatasetError(f"{path}: entries in `tops` share a name: {', '.join(dup)} "
                           "(give each a distinct `name`)")
    return ip


def entry_name(t: dict) -> str:
    """A `tops` entry's (or a record's) name: `name` if set, else the top module. One top
    surveyed at several parameter settings needs a distinct `name` per entry."""
    return t.get("name") or t["top"]


def source_root(ip: dict, src: str | Path | None = None) -> Path:
    """The IP's source checkout: `src`, else `$IVPM_PACKAGES/<source.package>`."""
    if src is not None:
        return Path(src)
    pkg = ip["source"].get("package")
    packages = os.environ.get("IVPM_PACKAGES")
    if pkg and packages:
        return Path(packages) / pkg
    raise DatasetError(f"{ip['ip']}: pass --src (no `source.package`, or IVPM_PACKAGES unset)")


def rtl_files(ip: dict, root: Path) -> tuple[list[str], list[str]]:
    """(sorted RTL files, include dirs) for the descriptor's `rtl` section under `root`."""
    rtl = ip["rtl"]
    d = root / rtl.get("dir", ".")
    if not d.is_dir():
        raise DatasetError(f"{ip['ip']}: RTL directory {d} not found")
    excl = rtl.get("exclude", [])
    files = sorted({str(p) for g in rtl.get("files", ["*.v", "*.sv"]) for p in d.glob(g)
                    if not any(fnmatch.fnmatch(p.name, x) for x in excl)})
    if not files:
        raise DatasetError(f"{ip['ip']}: no RTL files under {d}")
    return files, [str(d / i) for i in rtl.get("incdirs", ["."])]


# ---- records ----------------------------------------------------------------

def _digest(entries) -> str:
    h = hashlib.sha256()
    for name, sha in sorted(entries):
        h.update(f"{name} {sha}\n".encode())
    return h.hexdigest()


def build_record(ip: dict, top: dict, variant: str, report: dict, design) -> dict:
    """The dataset record for one survey report (and its design, for module names)."""
    prov = report["provenance"]
    rtl = [(i["name"], i["sha256"]) for i in prov.get("inputs", []) if i["role"] == "rtl"]
    reps = {i["role"]: i["sha256"] for i in prov.get("inputs", []) if i["role"] != "rtl"}
    summ = report["summary"]
    timing = None
    if summ.get("wns_ps") is not None:
        timing = {k: summ.get(k) for k in ("wns_ps", "tns_ps", "paths", "area_um2", "ff_count")}

    def module(inst: str) -> str:
        i = design.instances.get(inst)
        return i.module if i is not None else design.top[0]

    counts: dict = {}
    matches = []
    for m in report["matches"]:
        mm = m["match"]
        g = counts.setdefault(m["group"], {})
        g[mm["pattern"]] = g.get(mm["pattern"], 0) + 1
        insts = mm.get("instances") or [design.top[0]]
        matches.append({"key": m["key"], "rank": m["rank"], "group": m["group"],
                        "pattern": mm["pattern"], "score": m["score"],
                        "module": module(insts[0]),
                        "count": mm.get("params", {}).get("count", 1),
                        "slack_ps": m.get("detail", {}).get("worst_slack_ps")})
    fcounts: dict = {}
    findings = []
    for f in report["findings"]:
        fcounts[f["kind"]] = fcounts.get(f["kind"], 0) + 1
        if f["kind"] != "slack_histogram":
            findings.append({"id": f["id"], "kind": f["kind"],
                             "worst_slack_ps": f.get("worst_slack_ps"),
                             "matches": list(f.get("matches", []))})
    labels: dict = {}
    for b in report["boundaries"]:
        labels[b["label"]] = labels.get(b["label"], 0) + 1
    regs = sum(1 for s in design.signals.values() for k in s.values() if k == "reg")
    return {
        "format": FORMAT, "version": VERSION,
        "ip": ip["ip"], "top": top["top"], "variant": variant,
        **({"name": top["name"]} if top.get("name") else {}),
        "source": {k: ip["source"][k] for k in ("repo", "commit", "license")
                   if ip["source"].get(k) is not None},
        "params": {k: str(v) for k, v in sorted((top.get("params") or {}).items())},
        "tool_version": prov.get("tool_version"),
        "inputs": {"rtl_files": len(rtl), "rtl_sha256": _digest(rtl),
                   "reports": dict(sorted(reps.items()))},
        "design": {"instances": len(design.instances),
                   "modules": len({i.module for i in design.instances.values()}),
                   "blocks": len(design.blocks), "registers": regs,
                   "handshakes": len(design.handshakes), "memories": len(design.memories)},
        "timing": timing,
        "boundaries": dict(sorted(labels.items())),
        "counts": {"matches": {g: dict(sorted(c.items())) for g, c in sorted(counts.items())},
                   "findings": dict(sorted(fcounts.items()))},
        "matches": matches,
        "findings": findings,
    }


def dumps(rec: dict) -> str:
    """Canonical JSON, one match / finding per line so record diffs stay readable."""
    parts = []
    for k in sorted(rec):
        v = rec[k]
        if k in ("matches", "findings") and v:
            body = ",\n".join("  " + json.dumps(x, sort_keys=True) for x in v)
            parts.append(f' "{k}": [\n{body}\n ]')
        else:
            parts.append(f' "{k}": ' + json.dumps(v, sort_keys=True, indent=1)
                         .replace("\n", "\n "))
    return "{\n" + ",\n".join(parts) + "\n}\n"


def run(ip_path: str | Path, *, dataset: str | Path | None = None, tops=None,
        variant: str = "baseline", src=None, reports=None) -> list[Path]:
    """Survey the IP's tops (all, or those named in `tops`, by entry name or top module)
    and write their records."""
    from fw.hdl.analysis.cli import _build_survey, _load_design, build_parser
    from fw.hdl.analysis.model.variants import VARIANTS
    from fw.hdl.analysis.schemas import validate

    if variant not in VARIANTS:
        raise DatasetError(f"unknown variant {variant!r}; known: {', '.join(VARIANTS)}")
    ip_path = Path(ip_path)
    ip = load_ip(ip_path)
    ds = Path(dataset) if dataset is not None else ip_path.parent.parent.parent
    root = source_root(ip, src)
    files, incdirs = rtl_files(ip, root)
    rbase = Path(reports) if reports is not None else ip_path.parent
    want = set(tops or [])
    unknown = want - {t["top"] for t in ip["tops"]} - {entry_name(t) for t in ip["tops"]}
    if unknown:
        raise DatasetError(f"{ip['ip']}: no such top in ip.yaml: {', '.join(sorted(unknown))}")
    out = []
    for t in ip["tops"]:
        if want and t["top"] not in want and entry_name(t) not in want:
            continue
        argv = ["survey", *files, "--top", t["top"], "--variant", variant, "-o", "-"]
        for i in incdirs:
            argv += ["-I", i]
        for k, v in sorted((t.get("params") or {}).items()):
            argv += ["-G", f"{k}={v}"]
        if ip["rtl"].get("keyword_shim"):
            argv += ["--keyword-shim", ip["rtl"]["keyword_shim"]]
        for role, opt in (("sta", "--sta-report"), ("regs", "--regs"),
                          ("area", "--area-report")):
            r = (t.get("reports") or {}).get(role)
            if r is not None:
                p = rbase / r
                if not p.is_file():
                    raise DatasetError(f"{ip['ip']}/{entry_name(t)}: {role} report {p} not found "
                                       "(pass --reports)")
                argv += [opt, str(p)]
        args = build_parser().parse_args(argv)
        design = _load_design(args)
        rec = build_record(ip, t, variant, _build_survey(args, design), design)
        validate("dataset-record", rec)
        p = ds / "ips" / ip["ip"] / "records" / f"{entry_name(t)}@{variant}.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(dumps(rec))
        out.append(p)
    return out


# ---- summary ----------------------------------------------------------------

def load_records(dataset: str | Path) -> list[dict]:
    recs = [json.loads(p.read_text())
            for p in sorted(Path(dataset).glob("ips/*/records/*.json"))]
    return sorted(recs, key=lambda r: (r["ip"], entry_name(r), r["variant"]))


def load_triage(dataset: str | Path) -> dict[str, list[dict]]:
    """ip -> verdict entries (`key` exact, or `match` glob), checked."""
    out = {}
    for p in sorted(Path(dataset).glob("ips/*/triage.yaml")):
        d = yaml.safe_load(p.read_text()) or {}
        ents = d.get("verdicts") or []
        for e in ents:
            if ("key" in e) == ("match" in e):
                raise DatasetError(f"{p}: each verdict needs exactly one of `key`, `match`")
            if e.get("verdict") not in VERDICTS:
                raise DatasetError(f"{p}: verdict must be one of {', '.join(VERDICTS)}: {e}")
        out[p.parent.name] = ents
    return out


def verdict(entries: list[dict], key: str, top: str, name: str | None = None) -> dict | None:
    """The entry that labels `key` in `top` (entry `name`): an exact `key` first, else the
    first glob. An entry with `tops` applies to those tops (module or entry name) only."""
    ok = [e for e in entries if not e.get("tops") or top in e["tops"] or name in e["tops"]]
    for e in ok:
        if e.get("key") == key:
            return e
    for e in ok:
        if "match" in e and fnmatch.fnmatchcase(key, e["match"]):
            return e
    return None


def _pct(n: int, d: int) -> str:
    return f"{100 * n / d:.0f}%" if d else "-"


def summarize(dataset: str | Path) -> str:
    """summary.md text for every record and triage file in the dataset."""
    recs = load_records(dataset)
    triage = load_triage(dataset)
    base = [r for r in recs if r["variant"] == "baseline"]
    L = ["# Analysis dataset summary", "",
         "Generated by `fw-hdl-analyze dataset summary` from `ips/*/records` and "
         "`ips/*/triage.yaml`; do not edit. See README.md.", ""]
    ips = sorted({r["ip"] for r in recs})
    L += [f"{len(ips)} IPs, {len(base)} tops (baseline), {len(recs)} records.", ""]

    L += ["## Tops (baseline)", "",
          "| IP | Top | Instances | Registers | WNS (ps) | Positive | Poor fit | Negative "
          "| Labelled |",
          "|---|---|---|---|---|---|---|---|---|"]
    for r in base:
        c = r["counts"]["matches"]
        n = {g: sum(c.get(g, {}).values()) for g in ("positive", "poor_fit", "negative")}
        lab = sum(1 for m in r["matches"]
                  if verdict(triage.get(r["ip"], []), m["key"], r["top"], entry_name(r)))
        wns = r["timing"]["wns_ps"] if r["timing"] else "-"
        L.append(f"| {r['ip']} | `{entry_name(r)}` | {r['design']['instances']} "
                 f"| {r['design']['registers']} | {wns} | {n['positive']} | {n['poor_fit']} "
                 f"| {n['negative']} | {lab} of {len(r['matches'])} |")
    L.append("")

    L += ["## Patterns (baseline)", "",
          "Matches over all baseline tops; verdicts from triage (tp: real and worth acting "
          "on, noise: real but no value, fp: wrong). Precision is tp over labelled.", "",
          "| Group | Pattern | Matches | Tops | In a top 10 | tp | noise | fp | Unlabelled "
          "| Precision |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    agg: dict = {}
    for r in base:
        pos = [m for m in r["matches"] if m["group"] == "positive"]
        top10 = {m["key"] for m in sorted(pos, key=lambda m: m["rank"])[:_TOP_N]}
        for m in r["matches"]:
            a = agg.setdefault((m["group"], m["pattern"]),
                               {"n": 0, "tops": set(), "top10": 0, **{v: 0 for v in VERDICTS},
                                "none": 0})
            a["n"] += 1
            a["tops"].add((r["ip"], entry_name(r)))
            a["top10"] += m["key"] in top10
            e = verdict(triage.get(r["ip"], []), m["key"], r["top"], entry_name(r))
            a[e["verdict"] if e else "none"] += 1
    for (g, p), a in sorted(agg.items()):
        lab = sum(a[v] for v in VERDICTS)
        L.append(f"| {g} | `{p}` | {a['n']} | {len(a['tops'])} | {a['top10']} | {a['tp']} "
                 f"| {a['noise']} | {a['fp']} | {a['none']} | {_pct(a['tp'], lab)} |")
    L.append("")

    L += ["## Variants against baseline", "",
          "Per top run in more than one model variant (`model/variants.py`): positive "
          "top-10 keys that enter or leave, and match counts that change.", ""]
    byk: dict = {}
    for r in recs:
        byk.setdefault((r["ip"], entry_name(r)), {})[r["variant"]] = r
    any_v = False
    for (ip, top), vs in sorted(byk.items()):
        b = vs.get("baseline")
        mod = b["top"] if b else top
        for vn, v in sorted(vs.items()):
            if vn == "baseline" or b is None:
                continue
            any_v = True

            def t10(r):
                pos = sorted((m for m in r["matches"] if m["group"] == "positive"),
                             key=lambda m: m["rank"])
                return [m["key"] for m in pos[:_TOP_N]]
            bt, vt = t10(b), t10(v)
            enter = [k for k in vt if k not in bt]
            leave = [k for k in bt if k not in vt]
            L.append(f"### {ip} `{top}`: {vn}")
            L.append("")
            if not enter and not leave:
                L.append("- top 10 unchanged")
            for k in enter:
                e = verdict(triage.get(ip, []), k, mod, top)
                L.append(f"- enters top 10 at {vt.index(k)}: `{k}`"
                         + (f" ({e['verdict']})" if e else ""))
            for k in leave:
                e = verdict(triage.get(ip, []), k, mod, top)
                L.append(f"- leaves top 10 (was {bt.index(k)}): `{k}`"
                         + (f" ({e['verdict']})" if e else ""))
            diffs = []
            for g in sorted(set(b["counts"]["matches"]) | set(v["counts"]["matches"])):
                bc, vc = b["counts"]["matches"].get(g, {}), v["counts"]["matches"].get(g, {})
                for p in sorted(set(bc) | set(vc)):
                    if bc.get(p, 0) != vc.get(p, 0):
                        diffs.append(f"{g} `{p}` {bc.get(p, 0)} -> {vc.get(p, 0)}")
            L.append("- counts: " + ("; ".join(diffs) if diffs else "unchanged"))
            L.append("")
    if not any_v:
        L += ["None yet.", ""]

    stale = []
    for ip, ents in sorted(triage.items()):
        keys = [(m["key"], (r["top"], entry_name(r))) for r in recs if r["ip"] == ip
                for m in r["matches"]]
        for e in ents:
            tops = e.get("tops")
            hit = any((not tops or t[0] in tops or t[1] in tops) and
                      (k == e["key"] if "key" in e else fnmatch.fnmatchcase(k, e["match"]))
                      for k, t in keys)
            if not hit:
                stale.append(f"- {ip}: `{e.get('key') or e.get('match')}`")
    L += ["## Stale verdicts", "",
          "Triage entries that label no match in any record (the tool changed, or a typo).",
          ""]
    L += stale or ["None."]
    return "\n".join(L) + "\n"


def write_summary(dataset: str | Path) -> Path:
    p = Path(dataset) / "summary.md"
    p.write_text(summarize(dataset))
    return p
