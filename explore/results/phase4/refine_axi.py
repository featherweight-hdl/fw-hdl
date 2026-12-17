# 10.3b: loop v1 over lowering options on the G-form axi_dma (sky130hd @4.0 ns).
#   direnv exec . python3 -I explore/results/phase4/refine_axi.py [start opts..]   (from the repo root)
# Replays the loop from cached runs (/tmp/b9/t1/<tag>); when an evaluation has no run yet it prints
# "NEED <tag> <flags>" and exits 2: run `nohup bash explore/results/phase4/refine_axi_eval.sh <tag> <flags>`
# (~10 min, /tmp/b10/r/<tag>.done), then rerun this. Table -> /tmp/b10/r/refine_axi.md.
import hashlib, os, re, subprocess, sys
from zuspec.synth.explore.refine import OptionMove, refine_options

RD = "/tmp/b9/t1"; PH = os.path.dirname(os.path.abspath(__file__))
# 11.3: `--design pform` runs the same loop on the batch-8 P-form axi_dma (AX mod/spec): base emit flags,
# plain run, tag prefix and source dir (gpaths channel names) are the only per-design values.
AXM = "/packets/featherweight-ip/fw-verilog-axi/arch/axi_dma/mod/"
DESIGNS = {"gform": {"base": [], "plain": "/tmp/b8/t1/g_all", "pre": "gr", "src": AXM + "glib/src"},
           "pform": {"base": ["--src", "spec"], "plain": "pfplain", "pre": "pf", "src": AXM + "spec"}}
DESIGN = sys.argv[sys.argv.index("--design") + 1] if "--design" in sys.argv else "gform"
DZ = DESIGNS[DESIGN]
# runs scored before 10.3b (phase4.md 9.1c / 10.1 / 10.2), keyed by option set
KNOWN = {(): "/tmp/b8/t1/g_all",  # batch-8 run: same SV as plain gform_emit.py today (diff 10.3b)
         ("fix:9a",): "ga", ("bypass:c", "fix:9a"): "g10a", ("bypass:c", "fix:10c", "fix:9a"): "g10ac",
         ("bypass:c", "depth:wr_sts.ent=0", "fix:10c", "fix:9a"): "g10abc",
         ("bypass:c", "depth:wr_sts.ent=0", "fix:10c", "fix:10s", "fix:9a"): "g10s",
         ("bypass:c", "depth:wr_sts.ent=0", "fix:10c", "fix:10s", "fix:11a", "fix:9a"): "g11a",  # 11.1
         ("bypass:c", "depth:rd_data.cmd=0", "depth:wr_sts.ent=0", "fix:10c", "fix:10s", "fix:11a",
          "fix:9a"): "g11d"}  # 11.4
if DESIGN != "gform": KNOWN = {(): DZ["plain"]}
REFUSED = {}  # 11.4: depth:rd_data.cmd=0 (FW-E-NB-PORT until 11.4) now emits
if DESIGN != "gform": REFUSED = {}  # 11.3: refusals are per design; ask the emit again


def flags(opts):
    f, dep = list(DZ["base"]), []
    for o in opts:
        k, v = o.split(":", 1)
        if k == "fix": f += ["--fix", v]
        elif k == "bypass": f += ["--bypass", v]
        elif k == "depth": dep.append(v)
    if dep: f += ["--depth", ";".join(dep)]
    return f


def tag_of(opts):
    return KNOWN.get(opts) or DZ["pre"] + (hashlib.md5(" ".join(opts).encode()).hexdigest()[:6] if opts else "plain")


def run(script, *a):
    return subprocess.run([sys.executable, "-I", os.path.join(PH, script)] + list(a),
                          capture_output=True, text=True).stdout


def feats(d):
    out = {"worst": [], "inst": {}, "kind": {}, "slots": set()}
    for l in run("gpaths.py", d, "3", DZ["src"]).splitlines():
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
    lg = "/tmp/b10/r/%s.log" % t           # 11.3: a failed emit (refine_axi_eval.sh) is a refusal, not a NEED
    if not row and os.path.exists("/tmp/b10/r/%s.done" % t) and "EMIT FAILED" in open(lg).read():
        err = [l.strip() for l in open(lg) if "Error" in l or "FW-E" in l][-1:] or ["?"]
        return {"period": None, "area": None, "check": "emit refused: " + err[0][:90]}
    if not row:
        print("NEED %s %s" % (t, " ".join("'%s'" % x for x in flags(opts)))); sys.exit(2)
    w = row[-1].split(); g = w[w.index("gate") + 1]
    p = float(w[w.index("period_min") + 1]); a = float(w[w.index("area") + 1])
    ho = [l.split()[1] for l in open(os.path.join(rd, "heldout.txt")) if l.split()[0] == t]
    chk = "pass" if g == "pass" and (not ho or ho[-1] == "pass") else "gate %s held-out %s" % (g, ho[-1:] or "-")
    return {"period": p, "area": a, "check": chk, "feats": feats(d), "tag": t}


def share(f, insts):
    return sum(v for k, v in f["inst"].items() if k in insts) / f["total"]


# 11.2: design binding = emit dirs -> garea instance prefix; everything below reads channel ends from the emit.
EMITS = {"p.eng-emit": "rd", "p.wr-emit": "wr"}


def topo(d):
    """Channels of a scored run's G-form emit: [{"ends": [(ginst, port, module, is_input)], "thru": [ginst]}].
    Ends on one net (gnames.gform_channels, resolved up the hierarchy) form a channel; a pass-through
    instance (two data ports of one type, one in, one out) joins the channels on its two sides."""
    import glob
    from zuspec.synth.explore.gnames import gform_channels, parse_modules
    out = []
    for e, pre in EMITS.items():
        txt = "".join(open(f).read() for f in sorted(glob.glob(os.path.join(d, e, "*.sv"))))
        mods = parse_modules(txt); conn = gform_channels(txt)
        body = dict(re.findall(r"\bmodule\s+(\w+)\s*\((.*?)\bendmodule", txt, re.S))
        parent = {m: (pm, i) for pm, md in mods.items() for i, (m, _) in md.insts.items()}

        def up(m, net):                      # net in module m -> topmost net it is wired to
            while m in parent and net in mods[m].ports:
                m, i = parent[m]; net = conn.get((i, net), net)
            return (m, net)
        uf = {}

        def find(x):
            while uf.setdefault(x, x) != x: x = uf[x]
            return x
        ends, thru = [], []
        for pm, md in mods.items():
            for i, (m, _) in md.insts.items():
                if mods.get(m) is None or mods[m].insts: continue
                dp = [q[:-5] for q in mods[m].ports if q.endswith("_data")]
                isin = {q: bool(re.search(r"\binput\b[^,;)]*\b%s_data\b" % q, body.get(m, ""))) for q in dp}
                node = {q: up(pm, conn.get((i, q + "_data"), "")) for q in dp}
                gi = pre + "." + i
                if len(dp) == 2 and len({mods[m].ports[q + "_data"] for q in dp}) == 1 and sum(isin.values()) == 1:
                    uf[find(node[dp[0]])] = find(node[dp[1]]); thru.append((gi, node[dp[0]]))
                else:
                    ends += [(gi, q, m, isin[q], node[q]) for q in dp]
        grp = {}
        for gi, q, m, ii, n in ends:
            grp.setdefault(find(n), {"ends": [], "thru": []})["ends"].append((gi, q, m, ii))
        for gi, n in thru:
            grp.setdefault(find(n), {"ends": [], "thru": []})["thru"].append(gi)
        out += list(grp.values())
    return out


def make_table(d, speed_first=False):
    """Move table (order = try order) for the design whose plain run is d. Triggers read the best's
    worst paths (gpaths) and area attribution (garea); depth/bypass moves come from topo(d)."""
    ch = [c for c in topo(d) if len(c["ends"]) == 2 and sum(e[3] for e in c["ends"]) == 1]
    byp = sorted({g.split(".", 1)[1] for c in topo(d) for g in c["thru"]})
    thru = {b: tuple(g for c in topo(d) for g in c["thru"] if g.split(".", 1)[1] == b) for b in byp}
    speed = [
        OptionMove("fix:9a", lambda f: any("loop state" in s or "loop state" in e for s, e in f["worst"][:1]),
                   "worst path starts/ends at the reset-prefix loop state (run__state mux on loop-carried reads)"),
        OptionMove("fix:10s", lambda f: bool(f["worst"]) and
                   re.sub(r"\[\d+\]", "", f["worst"][0][0]) == re.sub(r"\[\d+\]", "", f["worst"][0][1]) and
                   " state " in f["worst"][0][0],
                   "worst path is a loop-carried state update x -> x (x <= x - sel(..))"),
        OptionMove("fix:11a", lambda f: any(" state " in s and " state " in e and
                                            s.split(" state ")[0] == e.split(" state ")[0] and
                                            re.sub(r"\[\d+\].*", "", s) != re.sub(r"\[\d+\].*", "", e)
                                            for s, e in f["worst"][:3]),
                   "a worst path runs state y -> state x in one process (x <= x + sel(y..)): add over select"),
    ]
    area = [OptionMove("bypass:" + b, lambda f, t=thru[b]: share(f, t) > 0.05,
                       "pass-through instances %s hold > 5 %% of the area" % "/".join(thru[b])) for b in byp]
    area.append(OptionMove("fix:10c", lambda f: f["kind"]["FIFO slots"][1] > 0.5 * f["kind"]["FIFO slots"][0],
                           "FIFO slot comb (load mux) > half the slot flops: slots map no enable flops"))
    for c in sorted(ch, key=lambda c: [e[0] for e in c["ends"]], reverse=True):
        cons = [e for e in c["ends"] if e[3]][0]
        ends = frozenset((e[0], e[1]) for e in c["ends"])
        area.append(OptionMove("depth:%s.%s=0" % (cons[2], cons[1]), lambda f, k=ends: k <= f["slots"],
                               "channel %s holds a slot at both ends" % "/".join(sorted("%s.%s" % k for k in ends))))
    # 11.3: a worst path that starts/ends at a top pin goes through an unbuffered engine port on a pin channel
    # (one end): buffer that port.  Pin -> port by name: the longest port q with pin ending in q+valid/ready
    # (guess-level binding to AXI-style pin names: m_axi_arready -> ar; 11.3b: also u_des_req_valid -> req).
    pins = sorted({(e[2], e[1]) for c in topo(d) if len(c["ends"]) == 1 for e in c["ends"]})

    def pin_port(f, n=3):
        hit = set()
        for s, e in f["worst"][:n]:
            for x in (s, e):
                if " " in x: continue                 # a named register, not a pin
                m = [(len(q), mo, q) for mo, q in pins if re.search(r"%s_?(valid|ready)$" % re.escape(q), x)]
                if m: hit.add(max(m)[1:])
        return hit
    for mo, q in pins:
        speed.append(OptionMove("depth:%s.%s=1" % (mo, q), lambda f, k=(mo, q): k in pin_port(f),
                                "a worst path starts/ends at the pin of unbuffered port %s.%s" % (mo, q)))
    return speed + area if speed_first else speed[:1] + area + speed[1:]


SPEED_FIRST = "--speed-first" in sys.argv

if __name__ == "__main__":      # 11.3b: TABLE built here so refine_des.py can import topo/make_table
    TABLE = make_table(os.path.join(RD, KNOWN[()]), SPEED_FIRST)
    # 11.0 (seeds_axi.json): the score flow is deterministic (no placement); +-0.2 ns target jitter moves the
    # period <= 0.2 % and the area <= 0.6 %, so 1 % period noise (5x margin) replaces the 3 % default.
    for m in TABLE: print("move", m.name, "-", m.why)
    res = refine_options(evaluate, tuple(a for i, a in enumerate(sys.argv[1:], 1)
                                                 if not a.startswith("--") and sys.argv[i - 1] != "--design"), TABLE,
                         noise=0.01, log=print)
    txt = res.table()
    print(txt); open("/tmp/b10/r/refine_axi%s%s.md" % ("_" + DESIGN if DESIGN != "gform" else "", "_sf" if SPEED_FIRST else ""), "w").write(txt + "\n")
