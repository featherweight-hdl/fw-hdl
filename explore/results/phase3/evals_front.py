#!/usr/bin/env python3
"""3.5: how many F2 evals a model-ranked search needs to recover the
(achieved period, area) front of mulNc, and whether a model bound stops
"nothing meets P" early with no false empties. Pure replay of the
3.5 sweeps; candidates per node = 144 fixed-rule pts + that node's model
cuts (predicted period from mulN_cuts.json). Writes evals_front.json.
"""
import json, os, random

R = os.path.dirname(os.path.abspath(__file__))
SW = os.path.join(R, "..", "sweep")
cuts = json.load(open(os.path.join(R, "mulN_cuts.json")))
out = {}
for pdk, P in (("sky130hd", 2500), ("asap7", 315)):
    d = json.load(open(os.path.join(SW, f"mulNc3_{pdk}_at{P}.json")))
    truth = {}
    for p in d["points"]:
        c = p["choices"]
        truth[(c["PPG"], c["RED"], c["FINAL"], c["STAGES"], c["CUTA"], c["CUTB"])] = (
            P - p["F2"]["wns"], p["F2"]["area"])
    cand = {}  # key -> predicted period
    for m in cuts[pdk].values():
        ppg, red, fin, s = m["cfg"]
        cand[(ppg, red, fin, s, -1, 0)] = m["fixed_pred_ps"]
        if s and m["CUTA"] != -1:
            cand[(ppg, red, fin, s, m["CUTA"], m["CUTB"])] = m["pred_ps"]
    pts = [(k, cand[k], *truth[k]) for k in cand if k in truth]
    front = {k for k, _, a, b in pts
             if not any(a2 <= a and b2 <= b and (a2, b2) != (a, b) for _, _, a2, b2 in pts)}
    n = len(pts)

    def evals(order):
        last = max(i for i, x in enumerate(order) if x[0] in front)
        return last + 1

    # model rank: predicted period, ties/area unknown -> fewer stages first (cheaper)
    mo = sorted(pts, key=lambda x: (x[1], x[0][3]))
    e_model = evals(mo)
    # 90% of front points
    need = int(0.9 * len(front) + 0.999)
    seen = 0
    for i, x in enumerate(mo):
        seen += x[0] in front
        if seen >= need:
            e90 = i + 1
            break
    rnd = []
    rng = random.Random(1)
    for _ in range(200):
        o = pts[:]
        rng.shuffle(o)
        rnd.append(evals(o))
    e_rnd = sum(rnd) / len(rnd)
    best = min(pts, key=lambda x: x[2])
    best5 = [x[0] for x in pts if x[2] <= best[2] * 1.05]
    e_best = 1 + next(i for i, x in enumerate(mo) if x[0] == best[0])
    e_best5 = 1 + next(i for i, x in enumerate(mo) if x[0] in best5)
    print(f"== {pdk}: {n} candidates, front {len(front)} pts")
    print(f"  fastest true point {best[0]} {best[2]:.0f} ps: model rank {e_best}; "
          f"first within 5% of it at model rank {e_best5} ({len(best5)} such pts)")
    print(f"  evals to full front: model-ranked {e_model}, random mean {e_rnd:.0f}; "
          f"model-ranked to 90% of front: {e90}")
    # early stop: predict "nothing meets P" if min pred * (1 - margin) > P
    minpred = min(x[1] for x in pts)
    mintrue = min(x[2] for x in pts)
    rows = []
    for margin in (0.0, 0.2, 0.3, 0.4):
        bound = minpred * (1 - margin)
        rows.append(dict(margin=margin, stop_below_ps=round(bound, 1),
                         false_empty=bound > mintrue))
        print(f"  margin {margin:.0%}: model stops for P < {bound:.0f} ps; best true "
              f"{mintrue:.0f} ps -> {'FALSE EMPTY' if bound > mintrue else 'ok'}")
    out[pdk] = dict(evals_fastest=e_best, evals_within5=e_best5, candidates=n, front=len(front), evals_model=e_model,
                    evals_model_90=e90, evals_random_mean=e_rnd,
                    min_pred=minpred, min_true=mintrue, early_stop=rows)
json.dump(out, open(os.path.join(R, "evals_front.json"), "w"), indent=1)
