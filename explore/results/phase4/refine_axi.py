# 10.3b: loop v1 over lowering options on the G-form axi_dma (sky130hd @4.0 ns).
#   direnv exec . python3 -I explore/results/phase4/refine_axi.py [start opts..]   (from the repo root)
# Replays the loop from cached runs (/tmp/b9/t1/<tag>); when an evaluation has no run yet it prints
# "NEED <tag> <flags>" and exits 2: run `nohup bash explore/results/phase4/refine_axi_eval.sh <tag> <flags>`
# (~10 min, /tmp/b10/r/<tag>.done), then rerun this. Table -> /tmp/b10/r/refine_axi.md.
import hashlib, os, re, subprocess, sys
from zuspec.synth.explore.refine import OptionMove, refine_options

RD = "/tmp/b9/t1"; PH = os.path.dirname(os.path.abspath(__file__))
# runs scored before 10.3b (phase4.md 9.1c / 10.1 / 10.2), keyed by option set
KNOWN = {(): "/tmp/b8/t1/g_all",  # batch-8 run: same SV as plain gform_emit.py today (diff 10.3b)
         ("fix:9a",): "ga", ("bypass:c", "fix:9a"): "g10a", ("bypass:c", "fix:10c", "fix:9a"): "g10ac",
         ("bypass:c", "depth:wr_sts.ent=0", "fix:10c", "fix:9a"): "g10abc",
         ("bypass:c", "depth:wr_sts.ent=0", "fix:10c", "fix:10s", "fix:9a"): "g10s"}
REFUSED = {"depth:rd_data.cmd=0": "emit refused: FW-E-NB-PORT (10.1; rechecked 10.3b, eng cfg)"}


def flags(opts):
    f, dep = [], []
    for o in opts:
        k, v = o.split(":", 1)
        if k == "fix": f += ["--fix", v]
        elif k == "bypass": f += ["--bypass", v]
        elif k == "depth": dep.append(v)
    if dep: f += ["--depth", ";".join(dep)]
    return f


def tag_of(opts):
    return KNOWN.get(opts) or "gr" + (hashlib.md5(" ".join(opts).encode()).hexdigest()[:6] if opts else "plain")


def run(script, *a):
    return subprocess.run([sys.executable, "-I", os.path.join(PH, script)] + list(a),
                          capture_output=True, text=True).stdout


def feats(d):
    out = {"worst": [], "inst": {}, "kind": {}, "slots": set()}
    for l in run("gpaths.py", d, "3").splitlines():
        c = [x.strip() for x in l.split("|")]
        if len(c) > 6 and c[1].isdigit():
            out["worst"].append((c[4], c[5]))
    sec = None
    for l in run("garea.py", d, "g").splitlines():
        if l.startswith("| instance | seq"): sec = "inst"; continue
        if l.startswith("| kind"): sec = "kind"; continue
        if l.startswith("| instance | register"): sec = "reg"; continue
        c = [x.strip() for x in l.split("|")]
        if len(c) < 5 or c[1].startswith("---"): continue
        if sec == "inst": out["inst"][c[1]] = float(c[4])
        elif sec == "kind": out["kind"][c[1]] = (float(c[2]), float(c[3]))
        elif sec == "reg" and c[3] == "FIFO slots":
            m = re.match(r"port (\w+) m\d", c[2])
            if m: out["slots"].add((c[1], m.group(1)))
    out["total"] = sum(out["inst"].values())
    return out


def evaluate(opts):
    for o in opts:
        if o in REFUSED: return {"period": None, "area": None, "check": REFUSED[o]}
    d = os.path.join(RD, tag_of(opts)); rd, t = os.path.dirname(d), os.path.basename(d)
    row = [l for l in open(os.path.join(rd, "flow.txt")) if " %s gate " % t in l] if os.path.isdir(d) else []
    if not row:
        print("NEED %s %s" % (t, " ".join("'%s'" % x for x in flags(opts)))); sys.exit(2)
    w = row[-1].split(); g = w[w.index("gate") + 1]
    p = float(w[w.index("period_min") + 1]); a = float(w[w.index("area") + 1])
    ho = [l.split()[1] for l in open(os.path.join(rd, "heldout.txt")) if l.split()[0] == t]
    chk = "pass" if g == "pass" and (not ho or ho[-1] == "pass") else "gate %s held-out %s" % (g, ho[-1:] or "-")
    return {"period": p, "area": a, "check": chk, "feats": feats(d), "tag": t}


def share(f, insts):
    return sum(v for k, v in f["inst"].items() if k in insts) / f["total"]


# Move table (order = try order). Triggers read the best's worst paths (gpaths) and area attribution (garea).
TABLE = [
    OptionMove("fix:9a", lambda f: any("loop state" in s or "loop state" in e for s, e in f["worst"][:1]),
               "worst path starts/ends at the reset-prefix loop state (run__state mux on loop-carried reads)"),
    OptionMove("bypass:c", lambda f: share(f, ("rd.c", "wr.c")) > 0.05,
               "pass-through stages rd.c / wr.c hold > 5 % of the area"),
    OptionMove("fix:10c", lambda f: f["kind"]["FIFO slots"][1] > 0.5 * f["kind"]["FIFO slots"][0],
               "FIFO slot comb (load mux) > half the slot flops: slots map no enable flops"),
    OptionMove("depth:wr_sts.ent=0", lambda f: {("wr.e", "ent"), ("wr.s", "ent")} <= f["slots"],
               "channel ent holds a slot at both ends"),
    OptionMove("depth:rd_data.cmd=0", lambda f: {("rd.a", "cmd"), ("rd.d", "cmd")} <= f["slots"],
               "channel cmd holds a slot at both ends"),
    OptionMove("fix:10s", lambda f: bool(f["worst"]) and
               re.sub(r"\[\d+\]", "", f["worst"][0][0]) == re.sub(r"\[\d+\]", "", f["worst"][0][1]) and
               " state " in f["worst"][0][0],
               "worst path is a loop-carried state update x -> x (x <= x - sel(..))"),
]

if __name__ == "__main__":
    res = refine_options(evaluate, tuple(sys.argv[1:]), TABLE, log=print)
    txt = res.table()
    print(txt); open("/tmp/b10/r/refine_axi.md", "w").write(txt + "\n")
