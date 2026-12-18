# 10.3b: loop v1 over lowering options on the G-form axi_dma (sky130hd @4.0 ns).
#   direnv exec . python3 -I explore/results/phase4/refine_axi.py [start opts..]   (from the repo root)
# Replays the loop from cached runs (/tmp/b9/t1/<tag>); when an evaluation has no run yet it prints
# "NEED <tag> <flags>" and exits 2: run `nohup bash explore/results/phase4/refine_axi_eval.sh <tag> <flags>`
# (~10 min, /tmp/b10/r/<tag>.done), then rerun this. Table -> /tmp/b10/r/refine_axi.md.
import hashlib, os, re, subprocess, sys
import json
from zuspec.synth.explore.refine import (OptionMove, keep_option, keep_option_t70, make_keep_threshold,
                                         refine_options, threshold_target)

RD = "/tmp/b9/t1"; PH = os.path.dirname(os.path.abspath(__file__))
# 13.0: `--target <ns>` scores at another target: run dir /tmp/b13/t1, tags <tag>_<ns with p> (g124a_3p0);
# refine_axi_eval.sh reads the target from the tag suffix.  Default 4.0 = batches 9-12.
TARGET = sys.argv[sys.argv.index("--target") + 1] if "--target" in sys.argv else "4.0"
SFX = "" if TARGET == "4.0" else "_" + TARGET.replace(".", "p")
if SFX: RD = "/tmp/b13/t1"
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
          "fix:9a"): "g11d",  # 11.4
         ("bypass:c", "depth:rd_data.cmd=0", "depth:wr_sts.ent=0", "fix:10c", "fix:10s", "fix:11a", "fix:9a",
          "norate:rd_addr", "norate:wr_sts", "rate:all"): "g12x",  # 12.1 (same --depth string)
         ("bypass:c", "depth:rd_data.cmd=0", "depth:wr_sts.ent=0", "fix:10c", "fix:10s", "fix:11a", "fix:9a",
          "norate:wr_sts", "rate:all"): "gr6c7c31",  # 12.2 best
         ("bypass:c", "depth:rd_data.cmd=0", "depth:wr_sts.ent=0", "fix:10c", "fix:10s", "fix:11a", "fix:9a",
          "norate:wr_sts", "rate:all", "src:glib12"): "g124a"}  # 12.4 source fix
# 13.6: batch-13 runs at 2.5 with the current zuspec-synth code (runs13/r133{a,d,e,f}.sh); tag + "_2p5"
_B13 = ("bypass:c", "depth:rd_data.cmd=0", "depth:wr_sts.ent=0", "fix:10c", "fix:10s", "fix:11a", "fix:13a",
        "fix:13c", "fix:9a", "norate:wr_sts", "rate:all")
_PRE = ("pre:rd_addr.issue_ar", "pre:wr_eng.issue_aw")
if TARGET == "2.5":
    KNOWN.update({_B13: "g133a", tuple(sorted(_B13 + _PRE)): "g133d",
                  tuple(sorted(_B13 + _PRE + ("compl:wr_eng.beat",))): "g133e",
                  tuple(sorted(_B13 + _PRE + ("compl:wr_eng.beat", "fix:13s"))): "g133f"})
AUTO = "--auto" in sys.argv   # 13.6: no source-fix move (src:glib12): automatic lowering moves only
if DESIGN != "gform": KNOWN = {(): DZ["plain"]}
REFUSED = {}  # 11.4: depth:rd_data.cmd=0 (FW-E-NB-PORT until 11.4) now emits
if DESIGN != "gform": REFUSED = {}  # 11.3: refusals are per design; ask the emit again


def flags(opts):
    f, dep, sh, pre, cpl, one = list(DZ["base"]), [], [], [], [], []
    for o in opts:
        k, v = o.split(":", 1)
        if k == "fix": f += ["--fix", v]
        elif k == "pre": pre.append(v)        # 13.6: precompute move (zuspec-synth passes/precompute.py)
        elif k == "compl": cpl.append(v)      # 13.6: complement-counter move (same file, complement())
        elif k == "bypass": f += ["--bypass", v]
        elif k == "depth": dep.append(v)
        elif k == "shared": sh.append(v)
        elif k == "slot1": one.append(v + "=1p")  # 14.3: 1-slot full-rate put (zuspec-synth run_lower port_pipes)
        elif k == "state": one.append(v + "=0s")
        elif k == "cstate": one.append(v + "=0c")  # 15.2: conditional from-state put (loans cond=True)  # 14.3b: put driven from state, no slot (loans.put_from_state)
        elif k == "src": f += ["--src", "explore/results/phase4/" + v]   # 12.4: source-variant dir (a source fix)
        elif k == "rate" and v == "all":     # 12.2: every stream pair of rate_moves except norate:<mod>
            dep += [x for pr in PAIRS if "norate:" + pr.split(".")[0] not in opts for x in pair_depths(pr)]
        elif k == "rate":                    # 12.2: rate:<mod>.<get>><put> = get depth 0 + put depth 2 (full rate)
            dep += pair_depths(v)
    dep += one                               # last: overrides the put's depth 2 from rate:
    if dep: f += ["--depth", ";".join(dep)]
    if sh: f += ["--shared", ",".join(sh)]
    if pre: f += ["--precompute", ",".join(pre)]
    if cpl: f += ["--compl", ",".join(cpl)]
    return f


PAIRS = []   # 12.2: "<mod>.<get>><put>" stream pairs, set by rate_moves (widest first)


def pair_depths(v):
    mo, gp = v.split(".", 1); g, pu = gp.split(">")
    return ["%s.%s=0" % (mo, g)] * bool(g) + ["%s.%s=2" % (mo, pu)] * bool(pu)


def sfx_of(target):
    """14.1b: tag suffix / run dir of a scoring target ("4.0" = batches 9-12, no suffix, /tmp/b9/t1)."""
    target = "%g" % float(target) if "." in "%g" % float(target) else "%g.0" % float(target)
    return ("", "/tmp/b9/t1") if target == "4.0" else ("_" + target.replace(".", "p"), "/tmp/b13/t1")


def tag_of(opts, target=None):
    t = KNOWN.get(opts) or DZ["pre"] + (hashlib.md5(" ".join(opts).encode()).hexdigest()[:6] if opts else "plain")
    sx = sfx_of(target)[0] if target is not None else SFX
    return os.path.basename(t) + sx if sx else t


def emit_of(base):
    """14.1b: an existing emit (score run-dir copy <dir>/p.*-emit) of the option set tagged `base` at any target."""
    import glob
    for d in [os.path.join("/tmp/b9/t1", base)] + sorted(glob.glob("/tmp/b13/t1/%s_*" % base)):
        if os.path.isdir(d + "/p.wr-emit") and re.fullmatch(re.escape(base) + r"(_\d+p\d+)?", os.path.basename(d)):
            return d + "/p"
    return None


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


def evaluate(opts, target=None):
    for o in opts:
        if o in REFUSED: return {"period": None, "area": None, "check": REFUSED[o]}
    sx, rdt = sfx_of(target) if target is not None else (SFX, RD)
    d = os.path.join(rdt, tag_of(opts, target)); rd, t = os.path.dirname(d), os.path.basename(d)
    row = [l for l in open(os.path.join(rd, "flow.txt")) if " %s gate " % t in l] if os.path.isdir(d) else []
    lg = "/tmp/b10/r/%s.log" % t           # 11.3: a failed emit (refine_axi_eval.sh) is a refusal, not a NEED
    if not row and os.path.exists("/tmp/b10/r/%s.done" % t) and "EMIT FAILED" in open(lg).read():
        err = [l.strip() for l in open(lg) if "Error" in l or "FW-E" in l][-1:] or ["?"]
        return {"period": None, "area": None, "check": "emit refused: " + err[0][:90], "opts": opts}
    if not row and sx and not os.path.exists(lg):  # 14.1b: same SV at another target -> rescore only (~40 s)
        e = emit_of(t[:-len(sx)])
        if e:
            print("RESCORE %s cd /packets/featherweight-ip/fw-verilog-axi && bash logs/t1/tool/score.sh %s %s %s %s"
                  % (t, rd, t, e, (target if target is not None else TARGET)))
    if not row:
        print("NEED %s %s" % (t, " ".join("'%s'" % x for x in flags(opts)))); sys.exit(2)
    w = row[-1].split(); g = w[w.index("gate") + 1]
    p = float(w[w.index("period_min") + 1]); a = float(w[w.index("area") + 1])
    t70 = p * float(w[w.index("cyc_p70") + 1])  # 12.0: time per item (the flow's own T70 column is nan)
    hf = os.path.join(rd, "heldout.txt")   # 13.0: rescored emits (same SV) share the 4.0 run's held-out result
    bt = t[:-len(sx)] if sx else t         # 14.1b: any target's held-out result for the same SV counts
    ho = [l.split()[1] for l in open(hf) if l.split()[0] == bt or re.fullmatch(re.escape(bt) + r"_\d+p\d+",
                                                                              l.split()[0])] \
        if os.path.exists(hf) else []
    if sx and not ho and os.path.exists("/tmp/b9/t1/heldout.txt"):
        ho = [l.split()[1] for l in open("/tmp/b9/t1/heldout.txt") if l.split()[0] == bt]
    chk = "pass" if g == "pass" and (not ho or ho[-1] == "pass") else "gate %s held-out %s" % (g, ho[-1:] or "-")
    fe = feats(d); fe["cyc"] = float(w[w.index("cyc_p70") + 1]); fe["opts"] = opts; fe["t70"] = t70    # 12.2: clock-bound trigger
    return {"period": p, "t70": t70, "area": a, "check": chk, "feats": fe, "tag": t,
            "target": float(target if target is not None else TARGET), "dir": d}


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


def src_actions():
    """13.6: (module, action) pairs of the G-form source: `module m` + `begin : a` labels (guess-level binding to
    the glib SV style; the emit's fw_action names are these labels)."""
    import glob
    out = []
    for fn in sorted(glob.glob(os.path.join(DZ["src"], "*.sv"))):
        t = open(fn).read(); m = re.search(r"\bmodule\s+(\w+)", t)
        if m: out += [(m.group(1), a) for a in re.findall(r"\bbegin\s*:\s*(\w+)", t)]
    return out


def pre_moves():
    """13.6: retiming moves of 13.3 as loop moves.  pre:<m>.<a> (precompute a's state-only locals one action
    earlier) when a worst path ends at a state register of m written in a (the last action of its {..} set, i.e.
    not the start action that loads it); compl:<m>.<a> (complement counter for `item.f - s` in a) when a worst
    path starts at m's held item field (port .. .f) and ends at a channel load in a."""
    def ends_in(f, m, a, kind):
        for s, e in f["worst"][:3]:
            me = re.search(r"\((\w+)\)\.run (state|port) .*\{([\w,]+)\}$", e)
            if not me or me.group(1) != m or me.group(3).split(",")[-1] != a: continue
            if kind == "pre" and me.group(2) == "state": return True
            if kind == "compl" and me.group(2) == "port" and re.search(r"\(%s\)\.run port \w+ .*\.\w+\[\d+\]$" % m, s):
                return True
        return False
    mv = []
    for m, a in src_actions():
        mv.append(OptionMove("pre:%s.%s" % (m, a), lambda f, m=m, a=a: ends_in(f, m, a, "pre"),
                             "a worst path ends at a state register of %s written in action %s" % (m, a)))
        mv.append(OptionMove("compl:%s.%s" % (m, a), lambda f, m=m, a=a: ends_in(f, m, a, "compl"),
                             "a worst path runs %s's held item field -> a channel load in action %s" % (m, a)))
    return mv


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
        # 13.1: chunked down counters (zuspec-synth proc.chunkcnt): a carry chain low bit -> high bit of one state reg
        OptionMove("fix:13c", lambda f: any(
                       (lambda ms, me: ms and me and ms.group(1) == me.group(1) and int(ms.group(2)) < 4
                        <= int(me.group(2)))(re.search(r" state (\w+)\[(\d+)\]", s), re.search(r" state (\w+)\[(\d+)\]", e))
                       for s, e in f["worst"][:3]),
                   "a worst path is a carry chain x[low] -> x[high] of one state register (a counter)"),
        # 13.2: range-split adders + narrowing (zuspec-synth proc.rangesplit): state -> state arithmetic in one
        # process (x <= x +- y, y bounded; or a bounded selection feeding y's next value)
        OptionMove("fix:13a", lambda f: any(" state " in s and " state " in e and
                                            s.split(" state ")[0] == e.split(" state ")[0]
                                            for s, e in f["worst"][:3]),
                   "a worst path runs state -> state in one process: split adds/compares with a bounded operand"),
        # 13.6 (13.3c): chunked-counter split after the range split: a counter carry chain x[low] -> x[high] or
        # x[low] -> x_cmp[high] is still worst with 13a and 13c on (the `x == 0` guard / x_cmp + q chain)
        OptionMove("fix:13s", lambda f: {"fix:13a", "fix:13c"} <= set(f.get("opts", ())) and any(
                       (lambda ms, me: ms and me and re.sub("_cmp$", "", me.group(1)) == ms.group(1)
                        and int(ms.group(2)) < 8 <= int(me.group(2)))(re.search(r" state (\w+)\[(\d+)\]", s), re.search(r" state (\w+)\[(\d+)\]", e))
                       for s, e in f["worst"][:3]),
                   "a counter carry chain x[low] -> x(_cmp)[high] is worst with 13a/13c on: flag-register split"),
    ] + pre_moves() + [
        # 12.4: source fix, not a lowering move (glib12 = mod/glib/src with the burst size registered a cycle
        # before AW/AR issue and the status length as a done_b counter; phase4.md "## 12.4"). gform only.
        OptionMove("src:glib12", lambda f: DESIGN == "gform" and any(
                       re.search(r"issue_a[rw]\}|port ent .*\.len", s + " " + e) for s, e in f["worst"][:3]),
                   "a worst path is the burst-size chain at AW/AR issue or the status length d.len - left"),
    ]
    if AUTO: speed = [m for m in speed if not m.name.startswith("src:")]
    area = [OptionMove("bypass:" + b, lambda f, t=thru[b]: share(f, t) > 0.05,
                       "pass-through instances %s hold > 5 %% of the area" % "/".join(thru[b])) for b in byp]
    area.append(OptionMove("fix:10c", lambda f: f["kind"]["FIFO slots"][1] > 0.5 * f["kind"]["FIFO slots"][0],
                           "FIFO slot comb (load mux) > half the slot flops: slots map no enable flops"))
    # 15.3: every buffer choice (depth 0 / 1 / 1p / 0s / 0c of a channel end) is one realization move class
    rm = realize_moves(d, ch)
    speed += rm["pin"]; speed[3:3] = rm["rate"]; area += rm["area"] + rm["prune"] + PRUNE
    drops = drop_moves(speed) if T_STAR else []   # 14.4: after the area moves (they shrink at the same T70)
    return speed + area + drops if speed_first else speed[:1] + area + drops + speed[1:]


def drop_moves(speed):
    """14.2: with --t70-max, once the best meets T* (feats t70 <= T*), try dropping each speed move's option
    (drop:<opt>; zuspec-synth option_moves) so a looser threshold can give back the area a speed fix costs.
    Only speed-class options: fix:* that cut paths, pre:/compl: retiming; not rate:* (the cyc_p70 structure),
    src:*, pin depth:*=1, nor area options (bypass/fix:10c/depth:*=0/norate).  Order: reverse speed-table order
    (the later, more specific fixes first; guess: garea cannot attribute a fix to instances)."""
    ok = [m.name for m in speed if not m.name.startswith(("rate:", "shared:", "src:", "depth:"))]
    return [OptionMove("drop:" + n, lambda f: f.get("t70") is not None and f["t70"] <= T_STAR,
                       "best meets T* %g: try without %s" % (T_STAR, n)) for n in ok[::-1]]


# 15.3: channel realization as one move class.  A channel end <mod>.<port> is realized as one of the kinds
# below; each kind is a row of REAL (data, not code): its option spelling (the legacy names, so cached runs keep
# their tags), the ends it applies to, the move class it joins and its trigger.  The contract of an end bounds
# the kinds it may take: "elastic" (default: any), "fixed" (none: the loop never re-buffers it) or a list of
# kinds "0,1p" (a range).  15.3b: contracts, put actions and the 0s/0c verdicts are the emitter's
# (`gform_emit.py --list-ends`: zuspec-synth guarded_to_task fw_put_action / fw_from_state(_c) / fw_contract,
# the last from a `fw_contract` pragma on the port field), read once per source + fixes (end_list).


def end_list():
    """15.3b: {"put": {mp: (action, verdict_0s, verdict_0c)}, "contract": {mp: kind}} of the design's source
    and the start options' fixes/bypass (they decide the actions the verdicts check), cached in /tmp/b15/ends."""
    st = [a for i, a in enumerate(sys.argv[1:], 1) if not a.startswith("--")
          and sys.argv[i - 1] not in ("--design", "--target", "--t70-max", "--max-iter")]
    f = flags(tuple(sorted(o for o in st if o.split(":")[0] in ("fix", "bypass", "src"))))
    fn = "/tmp/b15/ends/%s.txt" % hashlib.md5(" ".join(f).encode()).hexdigest()[:8]
    if not os.path.exists(fn):
        os.makedirs(os.path.dirname(fn), exist_ok=True)
        r = subprocess.run([sys.executable, "-I", os.path.join(PH, "gform_emit.py"), "/tmp/b15/ends/e"] + f +
                           ["--list-ends", fn, "eng", "wr"], capture_output=True, text=True)
        if r.returncode or not os.path.exists(fn): sys.exit("end_list: gform_emit --list-ends failed\n" + r.stderr[-2000:])
    out = {"put": {}, "contract": {}}
    for ln in open(fn):
        w = ln.split()
        if w[0] == "END": out["put"][w[1]] = (w[2], w[3][3:], w[4][3:])
        elif w[0] == "CONTRACT": out["contract"][w[1]] = w[2]
    return out


# 15.3b: try order within a class (first-improvement loop: order decides the trajectory).  Policy only, not a
# verdict: ends listed first in this order, the rest sorted; an end the emitter refuses gets no move.  This is
# the 15.3a order (it keeps the r153a.sh replay); an order by payoff (slot bits saved) is the open fix.
TRY_ORDER = ("wr_sts.sts", "rd_data.sts", "rd_addr.cmd", "rd_data.axis", "rd_addr.ar", "wr_eng.aw",
             "wr_eng.ent", "wr_eng.w")
PRE_ORDER = ("rd_addr.ar", "wr_eng.aw", "rd_data.axis", "rd_addr.cmd", "wr_sts.sts", "rd_data.sts", "wr_eng.ent",
             "wr_eng.w")
def _ordered(mps, order):
    return sorted(mps, key=lambda m: (order.index(m) if m in order else len(order), m))
_o = lambda f: f.get("opts", ())
REAL = [  # (kind, option, ends, class, trigger(f, end), why); order = try order within the class
    ("0", "depth:%(mp)s=0", "chan-get", "area", lambda f, e: e["k"] <= f["slots"],
     "channel %(chan)s holds a slot at both ends"),
    # 14.3c: the engine reads the pin until it pops; the threshold rejects it when the pin's fields reach a worst path
    ("0", "depth:%(mp)s=0", "pin-get", "area", lambda f, e: e["k"] <= f["slots"], "pin get port %(mp)s holds a slot"),
    # 11.3: a worst path at a top pin goes through an unbuffered engine port on a pin channel: buffer that port
    ("1", "depth:%(mp)s=1", "pin", "pin", lambda f, e: e["mq"] in e["pin_port"](f),
     "a worst path starts/ends at the pin of unbuffered port %(mp)s"),
    # 14.3b: a put whose action is precomputed (pre:) reads registers that hold until acceptance: no slot
    ("0s", "state:%(mp)s", "pre-put", "prune", lambda f, e: e["pre"] in _o(f),
     "%(pre)s is on: %(mp)s driven from state, no slot (area)"),
    # 14.3: a full-rate pair's put as one slot (room = not full or ready) instead of 2 entries
    ("1p", "slot1:%(mp)s", "pair-put", "prune", lambda f, e: "rate:all" in _o(f) and "norate:" + e["mo"] not in _o(f)
     and "state:" + e["mp"] not in _o(f), "rate:all is on: %(mp)s as one full-rate slot, not 2 entries (area)"),
    # 15.2: conditional from-state put (loans.put_from_state cond=True): the load under ifs, no slot
    ("0c", "cstate:%(mp)s", "put-0c", "prune", lambda f, e: not any(x + e["mp"] in _o(f) for x in ("state:", "cstate:")),
     "%(mp)s driven from state under its action's guard, no slot (area)"),
]


def realize_moves(d, ch):
    """15.3: the realization moves of design d by class: {"rate", "pin", "area", "prune"} (rate = rate_moves)."""
    out = {"rate": rate_moves(d, ch), "pin": [], "area": [], "prune": []}
    pins = sorted({(e[2], e[1]) for c in topo(d) if len(c["ends"]) == 1 for e in c["ends"]})

    def pin_port(f, n=3):
        hit = set()
        for s, e in f["worst"][:n]:
            for x in (s, e):
                if " " in x: continue                 # a named register, not a pin
                m = [(len(q), mo, q) for mo, q in pins if re.search(r"%s_?(valid|ready)$" % re.escape(q), x)]
                if m: hit.add(max(m)[1:])
        return hit
    ends = {"chan-get": [], "pin-get": [], "pin": [], "pre-put": [], "pair-put": [], "put-0c": []}
    for c in sorted(ch, key=lambda c: [e[0] for e in c["ends"]], reverse=True):
        cons = [e for e in c["ends"] if e[3]][0]
        ends["chan-get"].append({"mp": "%s.%s" % (cons[2], cons[1]), "k": frozenset((e[0], e[1]) for e in c["ends"]),
                                 "chan": "/".join(sorted("%s.%s" % (e[0], e[1]) for e in c["ends"]))})
    for c in topo(d):
        if len(c["ends"]) == 1 and c["ends"][0][3]:
            e = c["ends"][0]; ends["pin-get"].append({"mp": "%s.%s" % (e[2], e[1]), "k": frozenset([(e[0], e[1])])})
    ends["pin"] = [{"mp": "%s.%s" % mq, "mq": mq, "pin_port": pin_port} for mq in pins]
    el = end_list(); mods = {e[2] for c in topo(d) for e in c["ends"]}
    puts = {mp: v for mp, v in el["put"].items() if mp.split(".")[0] in mods and v[0] != "None"}  # bypassed: no end
    ends["pre-put"] = [{"mp": mp, "pre": "pre:%s.%s" % (mp.split(".")[0], puts[mp][0])}
                       for mp in _ordered(puts, PRE_ORDER)]
    ends["pair-put"] = [{"mp": "%s.%s" % (mo, pr.split(">")[1]), "mo": mo} for pr in PAIRS for mo in [pr.split(".")[0]]]
    ends["put-0c"] = [{"mp": mp} for mp in _ordered(puts, TRY_ORDER) if puts[mp][2] == "ACCEPT"]  # refused: none
    # 15.3b: the kinds of one end are exclusive: a kind is not tried while another kind of the same end is on
    # (cstate:rd_data.axis on top of slot1:rd_data.axis was a no-op: the emitter keeps the last one)
    kinds = {}
    for kind, opt, where, cls, trig, why in REAL:
        for e in ends[where]: kinds.setdefault(e["mp"], set()).add(opt % e)
    for kind, opt, where, cls, trig, why in REAL:
        for e in ends[where]:
            ct = el["contract"].get(e["mp"], "elastic")
            if ct == "fixed" or (ct != "elastic" and kind not in ct.split(",")): continue
            o = opt % e; other = tuple(kinds[e["mp"]] - {o})
            out[cls].append(OptionMove(o, lambda f, e=e, t=trig, x=other: t(f, e) and not any(y in _o(f) for y in x),
                                       why % e))
    return out

PRUNE = []        # 12.2: norate:<mod> area moves (appended to the area moves)
CYC_BOUND = 1.2   # 12.2: cyc_p70 above this = clock-bound (g11d 1.68; g12x 1.16 = per-descriptor channels left)


def rate_moves(d, ch):
    """12.2: full-rate moves for a clock-bound design (cyc_p70 > CYC_BOUND).  Per module with a pin get and a
    pin put: the widest of each is its item stream (guess-level binding: widths from the emit's structs;
    axi_dma -> rd_data r>axis, wr_eng axis>w).  rate:<mod>.<get>><put> = get depth 0 + put depth 2 (the
    shared 2-entry form of 12.1 across the module); then each side alone; then shared: on joined channels."""
    from zuspec.synth.explore.gnames import load_emit
    wid = {}
    for e in EMITS:
        mods, st = load_emit(os.path.join(d, e))
        for m, md in mods.items():
            for q, t in md.ports.items():
                if q.endswith("_data") and t: wid[(m, q[:-5])] = sum(x for _, x in st.get(t, []))
    pins = {(e[2], e[1], e[3]) for c in topo(d) if len(c["ends"]) == 1 for e in c["ends"]}
    pair = []
    for mo in sorted({p[0] for p in pins}):
        g = max(((wid.get((mo, q), 0), q) for m, q, i in pins if m == mo and i), default=None)
        p = max(((wid.get((mo, q), 0), q) for m, q, i in pins if m == mo and not i), default=None)
        if g and p: pair.append((min(g[0], p[0]), mo, g[1], p[1]))
    pair.sort(reverse=True)
    PAIRS[:] = ["%s.%s>%s" % (mo, g, p) for _, mo, g, p in pair]
    cb = lambda f: f.get("cyc", 0) > CYC_BOUND
    # a stream pair alone may not move clocks while another stream still limits the rate (12.2: rd_data alone
    # leaves cyc_p70 1.678): first all pairs at once, then area moves that drop one pair each.
    mv = [OptionMove("rate:all", cb, "cyc_p70 > %.1f: full-rate on every stream pair (%s)" % (CYC_BOUND, ", ".join(PAIRS)))]
    PRUNE[:] = [OptionMove("norate:" + mo, lambda f: "rate:all" in f.get("opts", ()),
                           "rate:all is on: drop the %s.%s>%s pair (area)" % (mo, g, p)) for _, mo, g, p in pair[::-1]]
    # 14.4b: one pair's rate moves are no-ops while rate:all is on (T* 4.8: 9 identical 23613 evals after
    # slot1:wr_eng.w raised cyc_p70 past 1.2), unless that pair was dropped (norate:<mo>)
    cbp = lambda mo: (lambda f: cb(f) and ("rate:all" not in f.get("opts", ()) or "norate:" + mo in f.get("opts", ())))
    mv += [OptionMove("rate:%s.%s>%s" % (mo, g, p), cbp(mo), "cyc_p70 > %.1f: full-rate stream %s.%s -> %s.%s "
                     "(get depth 0, put depth 2)" % (CYC_BOUND, mo, g, mo, p)) for _, mo, g, p in pair]
    mv += [OptionMove("rate:%s.%s>" % (mo, g), cbp(mo), "cyc_p70 > %.1f: get %s.%s depth 0" % (CYC_BOUND, mo, g))
           for _, mo, g, p in pair]
    mv += [OptionMove("rate:%s.>%s" % (mo, p), cbp(mo), "cyc_p70 > %.1f: put %s.%s depth 2" % (CYC_BOUND, mo, p))
           for _, mo, g, p in pair]
    for c in ch:
        cons = [e for e in c["ends"] if e[3]][0]
        mv.append(OptionMove("shared:%s.%s" % (cons[2], cons[1]), cb,
                             "cyc_p70 > %.1f: one shared 2-entry buffer on %s.%s" % (CYC_BOUND, cons[2], cons[1])))
    return mv


SPEED_FIRST = "--speed-first" in sys.argv
# 12.0: objective is time per item (T70) then area (keep_option_t70); `--period` = the batch 9-11 period rule.
PERIOD_RULE = "--period" in sys.argv

def keep_t70_ap(b, c, noise=0.01, area_noise=0.005, area_band=0.05):
    """12.2: keep_option_t70 with the area band widened to the T70 gain (area may grow by as much as time per
    item shrinks: area x T70 does not get worse).  `--band5` = the fixed 5 % band of 12.0."""
    g = 1 - c["t70"] / b["t70"] if c.get("t70") and b.get("t70") else 0
    return keep_option_t70(b, c, noise, area_noise, max(area_band, g))


# 14.1: `--t70-max <ns>` = threshold objective (least area with T70 <= T*; zuspec-synth keep_threshold); until met,
# keep_t70_ap.  Every evaluation is appended to runs14/points.jsonl (tag, options, flags, area, T70, period,
# cyc_p70, scored target, and the target T*/cyc_p70 the threshold asks for).  Scoring: 14.1b below.
T_STAR = float(sys.argv[sys.argv.index("--t70-max") + 1]) if "--t70-max" in sys.argv else None
POINTS = os.path.join(PH, "runs14", "points.jsonl")


def record(opts, r):
    cyc = (r.get("feats") or {}).get("cyc")
    pt = {"tag": r.get("tag"), "design": DESIGN, "opts": list(opts), "flags": flags(opts), "area": r.get("area"),
          "t70": r.get("t70"), "period": r.get("period"), "cyc_p70": cyc, "target": r.get("target"),
          "check": r.get("check"), "t_star": T_STAR,
          "target_ask": threshold_target(T_STAR, cyc) if T_STAR and cyc else None}
    os.makedirs(os.path.dirname(POINTS), exist_ok=True)
    with open(POINTS, "a") as f: f.write(json.dumps(pt) + "\n")


# 14.1b: with --t70-max every point is scored at ASK = threshold_target(T*, cyc_p70) instead of --target: the
# start point is scored once at --target for its cyc_p70 (cycles per item do not depend on the target), then at
# ASK.  When a kept point's cyc_p70 is > 2 % off the cyc ASK came from, ASK is re-derived and the kept point is
# rescored at it (keep_rederive; also when its own ask is tighter), so the next comparisons are all at one target.
ASK = {"target": None, "cyc": None}


def evaluate_rec(opts):
    if T_STAR and ASK["target"] is None:
        r0 = evaluate(opts); record(opts, r0)
        cyc = (r0.get("feats") or {}).get("cyc")
        if cyc:
            ASK.update(target=threshold_target(T_STAR, cyc), cyc=cyc)
            print("ask target %.2f ns (T* %g / cyc_p70 %.3f)" % (ASK["target"], T_STAR, cyc))
    r = evaluate(opts, ASK["target"]) if T_STAR and ASK["target"] is not None else evaluate(opts)
    record(opts, r); return r


def keep_rederive(keep):
    def k(b, c, *a):
        ok, rule = keep(b, c, *a)
        cyc = (c.get("feats") or {}).get("cyc")
        nt = threshold_target(T_STAR, cyc) if cyc else None
        # > 2 % drift (exploration.md), or any drift that needs a tighter target: g133f at 4.15 (cyc 1.156 ->
        # 1.160) closed at 4.15 but T70 4.814 missed T* 4.8 by the rounding of the ask.
        if ok and cyc and ASK["cyc"] and (abs(cyc / ASK["cyc"] - 1) > 0.02 or nt < ASK["target"]):
            ASK["cyc"] = cyc
            if nt != ASK["target"]:
                print("ask target %.2f -> %.2f ns (kept cyc_p70 %.3f)" % (ASK["target"], nt, cyc))
                ASK["target"] = nt
                r = evaluate_rec(c["feats"]["opts"]); c.clear(); c.update(r)
        # 14.4b: a move that adds cycles per item (cyc_p70 > best's by > 2 %) misses T* at the best's ask only by
        # those cycles when it closed at that ask: retry it at its own ask T*/cyc_p70 and judge it there (T* 4.8:
        # slot1:wr_eng.w cyc 1.175 -> 1.217 missed at 4.05, T70 4.49 at 3.7).  Kept -> ASK follows it.
        bcyc = (b.get("feats") or {}).get("cyc")
        if (not ok and rule == "misses T*" and cyc and bcyc and cyc > bcyc * 1.02 and nt < c.get("target", 0)
                and c.get("period") and c["period"] <= c["target"] * 1.03):
            print("retry at own ask %.2f ns (cyc_p70 %.3f > best %.3f)" % (nt, cyc, bcyc))
            r = evaluate(c["feats"]["opts"], nt); record(c["feats"]["opts"], r)
            ok2, rule2 = keep(b, r, *a)
            if ok2:
                print("ask target %.2f -> %.2f ns (kept at own ask, cyc_p70 %.3f)" % (ASK["target"], nt, cyc))
                ASK.update(target=nt, cyc=cyc); c.clear(); c.update(r)
                return ok2, rule2 + " at own ask"
            return ok2, rule2 + " (also at own ask %.2f)" % nt
        return ok, rule
    k.__name__ = keep.__name__
    return k


# 15.1: `--near` = a move rejected as "misses T*" only by synthesis noise is held and retried combined with the
# next such move from the same best (15.0: rejected realization moves never had their port in the worst 40 STA
# paths; their misses came from engine arithmetic paths that moved with the netlist; the union gr9ee96b closed).
# Noise test: the candidate closed within NEAR_NS of its ask (period - target in (0, NEAR_NS]), has less area than
# best, and the move's port (mod + port/action name) is on none of its run's worst paths (gpaths.py, 40 paths).
# Prediction for such a move = best's period (it does not touch the worst path); its error is logged.
NEAR = "--near" in sys.argv
NEAR_NS = 0.25
_HELD = {}                     # best opts -> [candidate opts held as near misses]


def move_opts(b, c):
    return sorted(set(c["feats"]["opts"]) - set(b["feats"]["opts"])) + \
        ["-" + o for o in sorted(set(b["feats"]["opts"]) - set(c["feats"]["opts"]))]


def port_paths(r, n=40):
    """Worst-path lines of a scored run (gpaths.py, cached in <dir>/sta/gpaths.txt)."""
    d = r.get("dir"); g = os.path.join(d or "", "sta", "gpaths.txt")
    if d and not os.path.exists(g) and os.path.exists(os.path.join(d, "sta", "buf_sta.txt")):
        src = [os.path.join(PH, "glib12")] if "src:glib12" in r["feats"]["opts"] else []
        subprocess.run([sys.executable, "-I", os.path.join(PH, "gpaths.py"), d, str(n)] + src,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if not os.path.exists(g): return None
    return [l for l in open(g) if l.startswith("| ") and l[2].isdigit()][:n]


def on_paths(mv, lines):
    """Does a move's port appear in any path line?  mv like depth:rd_data.axis=0, state:rd_addr.ar, -pre:x.y."""
    m = re.search(r":(\w+)\.(\w+)", mv)
    if not m: return True       # rate:all etc.: no single port; never treated as noise
    mod, port = m.groups()
    if not re.match(r"-?(pre|compl):", mv):  # a port move: the {actions} that write a register are not its port
        lines = [re.sub(r"\{[^}]*\}", "", l) for l in lines]
    return any("(%s)" % mod in l and re.search(r"\b%s\b|_%s\b|_%s_" % (port, port, port), l) for l in lines)


def keep_near(keep):
    def k(b, c, *a):
        ok, rule = keep(b, c, *a)
        if ok or rule != "misses T*" or not (c.get("period") and c.get("target") and b.get("period")):
            return ok, rule
        miss = c["period"] - c["target"]
        if not (0 < miss <= NEAR_NS) or c["area"] >= b["area"]:
            return ok, rule
        mv = move_opts(b, c); lines = port_paths(c)
        if lines is None or any(on_paths(x, lines) for x in mv):
            return ok, rule + " (port on worst paths)" if lines else rule
        print("near %s: miss %.2f ns, port off worst paths; pred %.2f err %+.2f" %
              (",".join(mv), miss, b["period"], c["period"] - b["period"]))
        held = _HELD.setdefault(tuple(sorted(b["feats"]["opts"])), [])
        if held:
            u = tuple(sorted(set(c["feats"]["opts"]) | set(held[-1])))
            print("near pair %s + %s" % (",".join(mv), ",".join(sorted(set(held[-1]) - set(b["feats"]["opts"])))))
            r = evaluate_rec(u); ok2, rule2 = keep(b, r, *a)
            cyc = (r.get("feats") or {}).get("cyc"); nt = threshold_target(T_STAR, cyc) if cyc else None
            if (not ok2 and rule2.startswith("misses T*") and nt and r.get("period") and nt < r["target"]
                    and r["period"] <= r["target"]):  # the pair closed; T70 missed by its cycles: its own ask
                print("near pair retry at own ask %.2f ns (cyc_p70 %.3f)" % (nt, cyc))
                r = evaluate(u, nt); record(u, r); ok2, rule2 = keep(b, r, *a)
                if ok2: ASK.update(target=nt, cyc=cyc)
            held.append(tuple(c["feats"]["opts"]))
            if ok2:
                c.clear(); c.update(r); c["opts_kept"] = u
                return ok2, rule2 + " (near pair)"
            return ok, rule + " (near pair also: %s)" % rule2
        held.append(tuple(c["feats"]["opts"]))
        return ok, rule + " (near, held)"
    k.__name__ = keep.__name__
    return k


# 15.5: `--f155` = three loop fixes (off = the 15.1 loop, replays unchanged):
#  (a) refused end: a move whose emit is refused ("check", e.g. shared:rd_data.cmd "not the consumer end of a
#      joined channel", cstate:rd_data.sts FW-E-EMIT-DEPTH) is not offered again (15.1: re-listed every iteration);
#  (b) drop at same cost: a drop move (fewer options) that still meets T* with area <= best x 1.005 (the keep rule's
#      area noise; the 1 % first tried kept -pre:rd_addr.issue_ar at +0.7 % on T* 4.8 and lost the -fix:13s win)
#      and period not worse than best by > 1 % is labelled "no gain (droppable)", not kept: keeping one (tried on
#      T* 4.8: -fix:10s) re-offers every move on the new option set, ~10 fresh evals (~35 min) for no area gain;
#  (c) period stall: a move with less area that misses T* because it did not close its ask by <= STALL_NS is
#      rescored once at ask - 0.05 (synthesis works harder; 15.1 near events missed by +0.08..+0.27).
F155 = "--f155" in sys.argv
STALL_NS = 0.10
REFUSED_MOVES = set()
_AMIN = [None]


def keep_f155(keep):
    def k(b, c, *a):
        ok, rule = keep(b, c, *a)
        bo = set(b["feats"]["opts"])
        if rule == "check" and c.get("period") is None and "emit refused" in (c.get("check") or ""):
            mv = set(c.get("opts") or ()) - bo
            if len(mv) == 1:
                REFUSED_MOVES.update(mv); print("refused end %s: not offered again" % ",".join(mv))
            return ok, rule
        if c.get("period") is None:
            return ok, rule
        if _AMIN[0] is None or b["area"] < _AMIN[0]: _AMIN[0] = b["area"]
        co = set(c["feats"]["opts"])
        if (not ok and rule == "no gain" and co < bo and c["area"] <= min(_AMIN[0], b["area"]) * 1.005
                and c["period"] <= b["period"] * 1.01):
            return False, "no gain (droppable)"
        miss = c["period"] - c.get("target", 0)
        if (not ok and rule.startswith("misses T*")
                and not rule.startswith("misses T* (also at own ask") and 0 < miss <= STALL_NS
                and c["area"] < b["area"]):
            nt = round(c["target"] - 0.05, 2)
            print("stall retry at ask %.2f ns (missed %.2f by %.2f)" % (nt, c["target"], miss))
            r = evaluate(c["feats"]["opts"], nt); record(c["feats"]["opts"], r)
            ok2, rule2 = keep(b, r, *a)
            if ok2:
                c.clear(); c.update(r); return ok2, rule2 + " at ask -0.05"
            return ok, rule + " (also at ask %.2f: %s)" % (nt, rule2)
        return ok, rule
    k.__name__ = keep.__name__
    return k


if __name__ == "__main__":      # 11.3b: TABLE built here so refine_des.py can import topo/make_table
    TABLE = make_table(os.path.join(RD, KNOWN[()]), SPEED_FIRST)
    if F155:  # 15.5a: refused moves are skipped at the trigger
        TABLE = [OptionMove(m.name, lambda f, m=m: m.name not in REFUSED_MOVES and m.fires(f), m.why) for m in TABLE]
    # 11.0 (seeds_axi.json): the score flow is deterministic (no placement); +-0.2 ns target jitter moves the
    # period <= 0.2 % and the area <= 0.6 %, so 1 % period noise (5x margin) replaces the 3 % default.
    for m in TABLE: print("move", m.name, "-", m.why)
    res = refine_options(evaluate_rec, tuple(a for i, a in enumerate(sys.argv[1:], 1)
                                                 if not a.startswith("--") and sys.argv[i - 1] not in
                                                 ("--design", "--target", "--t70-max", "--max-iter")), TABLE,
                         noise=0.01, log=print, max_iter=int(sys.argv[sys.argv.index("--max-iter") + 1]) if "--max-iter" in sys.argv else
                         20 if T_STAR else 12,   # 14.3: room for drop:/area moves; 14.4b: --max-iter
                         keep=(keep_f155 if F155 else lambda f: f)((keep_near if NEAR else lambda f: f)(keep_rederive(make_keep_threshold(T_STAR, keep_t70_ap)))) if T_STAR else
                         keep_option if PERIOD_RULE else
                         keep_option_t70 if "--band5" in sys.argv else keep_t70_ap)
    txt = res.table()
    print(txt); open("/tmp/b10/r/refine_axi%s%s%s.md" % ("_" + DESIGN if DESIGN != "gform" else "", "_sf" if SPEED_FIRST else "",
                                               "_period" if PERIOD_RULE else "") + ("_t%g" % T_STAR if T_STAR else ""), "w").write(txt + "\n")
