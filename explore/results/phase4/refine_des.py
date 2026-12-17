# 11.3b: the refine_axi.py loop on a third design, fw-des (pipelined P-form, ctl_des.py global @4 ns, rung F2
# sky130hd @4000 ps). Reuses refine_axi.topo/make_table unchanged; only evaluate/feats/EMITS are fw-des's.
#   direnv exec . python3 -I explore/results/phase4/refine_des.py [--speed-first] [start opts..]   (repo root)
# "NEED <tag> <flags>" (exit 2) -> `direnv exec . bash explore/results/phase4/refine_des_eval.sh <tag> <flags>`
# (~3 min; /tmp/b11/des/<tag>/ + .done), then rerun. Table -> /tmp/b11/des/refine_des.md.
import hashlib, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import refine_axi as R
from zuspec.synth.explore.refine import refine_options
RD = "/tmp/b11/des"
R.EMITS = {"emit": "des"}                 # topo(): fw-des emit dir -> instance prefix
R.DZ = {"base": []}                       # flags(): no per-design base flags


def tag_of(opts):
    return "des" + (hashlib.md5(" ".join(opts).encode()).hexdigest()[:6] if opts else "plain")


def name(x):
    """F2 report point -> refine_axi feature name: pin stays; u_des.<reg>[i]$_DFF -> 'des.u_des state <reg>[i]'
    ('loop state' for the run__state register)."""
    if "." not in x and "$" not in x: return x
    r = re.sub(r"\$.*", "", x).split(".", 1)[-1]
    return "des.u_des loop state" if r.startswith("run__state") else "des.u_des state " + r


def feats(d):
    t = open(os.path.join(d, "1_report.log")).read()
    pts = re.findall(r"Startpoint: (\S+).*?\nEndpoint: (\S+)", t, re.S)
    return {"worst": [(name(s), name(e)) for s, e in pts[:1]], "inst": {}, "kind": {"FIFO slots": (0.0, 0.0)},
            "slots": set(), "total": 1.0}


def evaluate(opts):
    t = tag_of(opts); d = os.path.join(RD, t)
    if not os.path.exists(d + ".done"):
        print("NEED %s %s" % (t, " ".join("'%s'" % x for x in R.flags(opts)))); sys.exit(2)
    lg = open(os.path.join(d, "emit.log")).read()
    if "EMIT FAILED" in lg:
        err = [l.strip() for l in lg.splitlines() if "Error" in l or "FW-E" in l][-1:] or ["?"]
        return {"period": None, "area": None, "check": "emit refused: " + err[0][:90]}
    q = json.load(open(os.path.join(d, "qor.json"))); b = open(os.path.join(d, "bench.txt")).read()
    chk = "pass" if b.startswith("PASS") else "bench " + (b.strip()[:60] or "-")
    return {"period": q["min_period_ps"] / 1000, "area": q["cell_area_um2"], "check": chk, "feats": feats(d), "tag": t}


if __name__ == "__main__":
    TABLE = R.make_table(os.path.join(RD, "desplain"), "--speed-first" in sys.argv)
    for m in TABLE: print("move", m.name, "-", m.why)
    res = refine_options(evaluate, tuple(a for a in sys.argv[1:] if not a.startswith("--")), TABLE, noise=0.01, log=print)
    txt = res.table(); print(txt); open(os.path.join(RD, "refine_des.md"), "w").write(txt + "\n")
