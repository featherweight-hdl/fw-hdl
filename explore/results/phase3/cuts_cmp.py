#!/usr/bin/env python3
"""3.5: fixed-rule vs model-placed pipeline cuts on mulNc, from the F2
at-period sweeps (explore/results/sweep/mulNc3_<pdk>_at<P>.json).
Achieved period = target - wns. Pairs each config's fixed twin (CUTA=-1)
with that node's model cut (mulN_cuts.json). Writes cuts_cmp.json, prints a summary.
Also summarises macN (period per FOLD x STAGES, area, ps/bit).
"""
import glob, json, os, statistics as st

R = os.path.dirname(os.path.abspath(__file__))
SW = os.path.join(R, "..", "sweep")
cuts = json.load(open(os.path.join(R, "mulN_cuts.json")))


def load(pat):
    out = {}
    for f in sorted(glob.glob(os.path.join(SW, pat))):
        d = json.load(open(f))
        out[(d["pdk"], d["period_ps"])] = d
    return out


def ach(p, P):
    w = p["F2"]["wns"]
    return None if w is None else P - w


res = {}
for (pdk, P), d in load("mulNc3_*_at*.json").items():
    pts = {}
    for p in d["points"]:
        c = p["choices"]
        pts[(c["PPG"], c["RED"], c["FINAL"], c["STAGES"], c["CUTA"], c["CUTB"])] = p
    rows = []
    for key, m in cuts[pdk].items():
        ppg, red, fin, s = m["cfg"]
        if m["CUTA"] == -1 or s == 0:
            continue
        fx = pts.get((ppg, red, fin, s, -1, 0))
        mo = pts.get((ppg, red, fin, s, m["CUTA"], m["CUTB"]))
        if fx is None or mo is None:
            continue
        fa, ma = ach(fx, P), ach(mo, P)
        rows.append(dict(cfg=key, stages=s, same_cut=m["cuts"] == m["fixed_cuts"],
                         pred_fixed=m["fixed_pred_ps"], pred_model=m["pred_ps"],
                         f2_fixed=fa, f2_model=ma,
                         area_fixed=fx["F2"]["area"], area_model=mo["F2"]["area"]))
    diff = [r for r in rows if not r["same_cut"] and r["f2_fixed"] and r["f2_model"]]
    gains = [(r["f2_fixed"] - r["f2_model"]) / r["f2_fixed"] * 100 for r in diff]
    pgain = [(r["pred_fixed"] - r["pred_model"]) / r["pred_fixed"] * 100 for r in diff]
    agree = sum(1 for g, q in zip(gains, pgain) if (g > 0) == (q > 0) or abs(g) < 1)
    print(f"\n== mulNc {pdk} @{P}: {len(rows)} pairs, {len(diff)} with different cuts")
    if diff:
        print(f"  F2 period gain model vs fixed: median {st.median(gains):.1f}%  "
              f"mean {st.mean(gains):.1f}%  min {min(gains):.1f}%  max {max(gains):.1f}%")
        print(f"  model better (>1%): {sum(g > 1 for g in gains)}, worse (<-1%): "
              f"{sum(g < -1 for g in gains)}, within 1%: {sum(abs(g) <= 1 for g in gains)}")
        print(f"  predicted gain median {st.median(pgain):.1f}%; sign agrees (or |gain|<1%): "
              f"{agree}/{len(diff)}")
        da = [(r["area_model"] - r["area_fixed"]) / r["area_fixed"] * 100 for r in diff]
        print(f"  area change median {st.median(da):+.1f}%")
        for s in sorted({r["stages"] for r in diff}):
            g = [x for x, r in zip(gains, diff) if r["stages"] == s]
            print(f"  STAGES={s}: n={len(g)} median gain {st.median(g):.1f}%")
    res[f"{pdk}_{P}"] = rows
    # (achieved period, area) fronts: fixed-rule points only vs all points
    allp = [(ach(p, P), p["F2"]["area"], p["choices"]["CUTA"] == -1 or p["choices"]["STAGES"] == 0)
            for p in d["points"] if p["F2"]["wns"] is not None]
    def front(ps):
        return sorted({(a, b) for a, b, _ in ps
                       if not any(a2 <= a and b2 <= b and (a2, b2) != (a, b) for a2, b2, _ in ps)})
    ff = front([x for x in allp if x[2]])
    fa = front(allp)
    nmod = sum(1 for a, b, fx in allp if (a, b) in fa and not fx)
    print(f"  front (period, area): fixed-only {len(ff)} pts, min period {ff[0][0]:.0f}; "
          f"all {len(fa)} pts ({nmod} model-cut), min period {fa[0][0]:.0f}")
    # fixed-front points dominated by the combined front
    dom = sum(1 for a, b in ff if (a, b) not in fa)
    print(f"  fixed-front points dominated once model cuts are added: {dom}/{len(ff)}")
    res[f"front_{pdk}_{P}"] = dict(fixed=ff, all=fa)

for (pdk, P), d in load("macN3_*_at*.json").items():
    print(f"\n== macN {pdk} @{P}: achieved period ps (area um2) by FOLD x STAGES")
    tab = {}
    for p in d["points"]:
        c = p["choices"]
        tab[(c["FOLD"], c["STAGES"])] = (ach(p, P), p["F2"]["area"], p["F2"]["met"])
    for f in (1, 2, 4):
        print(f"  FOLD={f}: " + "  ".join(
            f"S{s}:{tab[(f, s)][0]:.0f}({tab[(f, s)][1]:.0f})" for s in range(6) if (f, s) in tab))
    res[f"macN_{pdk}_{P}"] = {f"{k[0]}_{k[1]}": v for k, v in tab.items()}

json.dump(res, open(os.path.join(R, "cuts_cmp.json"), "w"), indent=1)
