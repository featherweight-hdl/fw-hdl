#!/usr/bin/env python3
"""4.1b: per-config area estimate for mulN/mulNc, and the 3.5 evals-to-front
replay re-scored with a model rank by (predicted period, predicted area).

Area model (per node, um^2):
  FF   = live register bits at the cuts (+ in/out regs, same for all) x reg area
  LOG  = per-bit gate areas (F2 op model area / 8: op areas are for 8-bit
         bitwise words; checked for sky130 and2/xor2) x live bits per segment
  est  = area_ref * (wf * FF + wl * LOG) + c
Raw (wf = wl = 1, c = 0) and fitted (least squares on the 2b.3 fixed-rule
sweep at the replay period, a different data set from the replay) are reported.
Live bits: zero-padded bits of the PW-wide rows are dropped by synthesis, so a
row at CSA level l is taken as W+1 .. PW bits wide (linear in l/NL) (guess).

Run from the repo root: direnv exec . python3 explore/results/phase4/evals_front_area.py
"""
import json, math, os, random, sys
R = os.path.dirname(os.path.abspath(__file__))
P3 = os.path.join(R, "..", "phase3")
SW = os.path.join(R, "..", "sweep")
sys.path.insert(0, P3)
import mulN_model as mm  # noqa: E402
from zuspec.synth.proc.delay import DelayModel  # noqa: E402

W, PW = mm.W, mm.PW


def geom(ppg, red, final):
    pb = ppg == 'booth4'
    a = {'array': 0, 'wallace': 1, 'dadda': 2}[red]
    npp = (W // 2 + 1) + 1 if pb else W
    rows, n = [npp], npp
    while n > 2:
        n -= mm.ng(a, n)
        rows.append(n)
    nl = len(rows) - 1
    lg = math.ceil(math.log2(PW))
    al = {'ripple': PW - 1, 'bk': 2 * lg - 1}.get(final, lg)
    return pb, rows, nl, al, lg


def live(l, nl, pb):
    w0 = W + 2 if pb else W
    return w0 + (PW - w0) * (l / nl if nl else 1)


def area_feats(m, cfg, cuts):
    ppg, red, final, stages = cfg
    pb, rows, nl, al, lg = geom(ppg, red, final)
    pa = lambda k, n: m.op(k, n, None)[1] / 8.0  # per-bit area, nand2 units
    log = 0.0
    if pb:
        log += (W // 2 + 1) * (W + 2) * (2 * pa('xor', 2) + pa('and', 2) * 3 + pa('or', 2))
    else:
        log += W * W * pa('and', 2)
    fa = pa('xor', 3) + 3 * pa('and', 2) + pa('or', 3)
    for l in range(nl):
        log += (rows[l] - rows[l + 1]) * live(l, nl, pb) * fa
    log += PW * (pa('xor', 2) + pa('and', 2))           # G0/P0
    cell = 2 * pa('and', 2) + pa('or', 2)
    ncell = {'ripple': PW - 1, 'sklansky': PW // 2 * lg, 'bk': 2 * PW - lg - 2,
             'ks': sum(PW - (1 << l) for l in range(lg))}[final]
    log += ncell * cell + PW * pa('xor', 2)                # prefix + sum xor
    ff = 2 * W + PW                                         # in/out regs
    for c in cuts:
        if c <= nl:
            ff += rows[c] * live(c, nl, pb)
        else:
            ff += 3 * PW
    return ff * m.reg_area, log


def lstsq(X, y):
    import numpy as np
    return list(np.linalg.lstsq(np.array(X), np.array(y), rcond=None)[0])


def spearman(a, b):
    return mm.spearman(a, b)


def layers(pts):
    """Non-dominated sorting on (pred period, pred area); within a layer by period."""
    rest, order = list(pts), []
    while rest:
        nd = [p for p in rest if not any(q[1] <= p[1] and q[2] <= p[2] and (q[1], q[2]) != (p[1], p[2])
                                         for q in rest)]
        order += sorted(nd, key=lambda p: (p[1], p[2]))
        rest = [p for p in rest if p not in nd]
    return order


def main():
    cutsj = json.load(open(os.path.join(P3, "mulN_cuts.json")))
    out = {}
    for pdk, P in (("sky130hd", 2500), ("asap7", 315)):
        m = DelayModel.load(mm.NODES[pdk][1])
        ref = m.area_ref
        # fit on the 2b.3 fixed-rule sweep at the same period
        d2 = json.load(open(os.path.join(SW, f"mulN2b_{pdk}_at{P}.json")))
        X, y, raw = [], [], []
        for p in d2["points"]:
            c = p["choices"]
            cfg = (c["PPG"], c["RED"], c["FINAL"], c["STAGES"])
            fx = sorted(next(v for v in cutsj[pdk].values() if tuple(v["cfg"]) == cfg)["fixed_cuts"])
            ff, lg = area_feats(m, cfg, fx)
            X.append([ref * ff, ref * lg, 1.0])
            y.append(p["F2"]["area"])
            raw.append(ref * (ff + lg))
        wf, wl, c0 = lstsq(X, y)
        fit2 = [wf * a + wl * b + c0 * k for a, b, k in X]
        mape = lambda e: 100 * sum(abs(u - v) / v for u, v in zip(e, y)) / len(y)
        print(f"== {pdk} @ {P}: area fit on mulN2b ({len(y)} pts): wf {wf:.2f} wl {wl:.2f} c {c0:.0f}")
        print(f"  raw: rho {spearman(raw, y):.3f} mean |err| {mape(raw):.1f}%;"
              f"  fitted: rho {spearman(fit2, y):.3f} mean |err| {mape(fit2):.1f}%")
        # replay on the 3.5 mulNc3 sweep
        d = json.load(open(os.path.join(SW, f"mulNc3_{pdk}_at{P}.json")))
        truth = {}
        for p in d["points"]:
            c = p["choices"]
            truth[(c["PPG"], c["RED"], c["FINAL"], c["STAGES"], c["CUTA"], c["CUTB"])] = (
                P - p["F2"]["wns"], p["F2"]["area"])
        cand = {}
        for v in cutsj[pdk].values():
            ppg, red, fin, s = v["cfg"]
            cand[(ppg, red, fin, s, -1, 0)] = (v["fixed_pred_ps"], v["fixed_cuts"])
            if s and v["CUTA"] != -1:
                cand[(ppg, red, fin, s, v["CUTA"], v["CUTB"])] = (v["pred_ps"], v["cuts"])
        pts = []
        for k, (pp, cuts) in cand.items():
            if k not in truth:
                continue
            ff, lg = area_feats(m, k[:4], cuts)
            pts.append((k, pp, ref * (wf * ff + wl * lg) + c0, *truth[k]))
        ta = [x[4] for x in pts]
        print(f"  replay {len(pts)} candidates: area rho fitted {spearman([x[2] for x in pts], ta):.3f}")
        front = {x[0] for x in pts
                 if not any(z[3] <= x[3] and z[4] <= x[4] and (z[3], z[4]) != (x[3], x[4]) for z in pts)}

        def evals(order, frac=1.0):
            need = int(frac * len(front) + 0.999)
            seen = 0
            for i, x in enumerate(order):
                seen += x[0] in front
                if seen >= need:
                    return i + 1

        orders = {
            "period only (phase 3)": sorted(pts, key=lambda x: (x[1], x[0][3])),
            "Pareto layers (period, area)": layers(pts),
            "area only": sorted(pts, key=lambda x: x[2]),
        }
        rng = random.Random(1)
        rnd = []
        for _ in range(200):
            o = pts[:]
            rng.shuffle(o)
            rnd.append(evals(o))
        res = dict(fit=dict(wf=wf, wl=wl, c=c0, rho_raw=spearman(raw, y), rho_fit=spearman(fit2, y),
                            mape_fit=mape(fit2)), candidates=len(pts), front=len(front),
                   random_mean=sum(rnd) / len(rnd), orders={})
        print(f"  front {len(front)} pts; random mean to full front {res['random_mean']:.0f}")
        for nm, o in orders.items():
            e, e90, e50 = evals(o), evals(o, 0.9), evals(o, 0.5)
            res["orders"][nm] = dict(full=e, f90=e90, f50=e50)
            print(f"  {nm:30s}: full front {e}, 90% {e90}, 50% {e50}")
        out[pdk] = res
    json.dump(out, open(os.path.join(R, "evals_front_area.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
