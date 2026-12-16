"""Step 3.1 add-on: if F2 evaluated configs in calibrated-F1 order (predicted
area ascending, among configs F1 predicts feasible), how many F2 evals until
the ground-truth band is hit? In-sample calibration per node (3 params area,
2 params period on F1 depth); margin m on the period prediction.
Run: python3 explore/results/phase3/screen.py  (after corr.py)"""
import json, statistics as st
C = json.load(open("explore/results/phase3/corr.json"))
F1 = {p["name"]: p for p in json.load(open("explore/results/phase3/f1_mulN.json"))["points"]}
G = [c for c in json.load(open("explore/results/phase2/ground_truth.json"))["cases"]
     if c.get("space_tag") == "mulN2b" and c["objective"] == "area"]
PREF = {"sky130hd": 10000, "asap7": 1250}
def med(p, k):
    return st.median(r[k] for r in F1[p]["F1_rows"])
fit = {}
for pdk, pref in PREF.items():
    pts = json.load(open("explore/results/sweep/mulN2b_%s_at%d.json" % (pdk, pref)))["points"]
    xs = [med(p["name"], "depth") for p in pts]
    ys = [pref - st.median(r["wns_ps"] for r in p["F2_rows"]) for p in pts]
    mx, my = st.mean(xs), st.mean(ys)
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    res = [abs(y - (my + b * (x - mx))) / y for x, y in zip(xs, ys)]
    fit[pdk] = (my - b * mx, b, st.median(res), max(res))
    print("%s period ~ %.0f + %.1f*depth  median err %.1f %%  max %.1f %%" % (
        pdk, fit[pdk][0], b, 100 * fit[pdk][2], 100 * fit[pdk][3]))
print("\n| case | best | margin 0 % | 10 % | 25 % | local+shortcut (2b, median) |")
print("|---|---|---|---|---|---|")
for c in sorted(G, key=lambda c: (c["pdk"], c["period_ps"])):
    pdk, P = c["pdk"], c["period_ps"]
    a0, a, b = C["%s/calib_area" % pdk]["coef"]
    p0, pb = fit[pdk][:2]
    def area(n):
        return a0 + a * (med(n, "cells") - med(n, "ffs")) + b * med(n, "ffs")
    def per(n):
        return p0 + pb * med(n, "depth")
    hits = set(c["hits"])
    cells = []
    for m in (0.0, 0.10, 0.25):
        order = sorted((n for n in c["variants"] if per(n) <= P * (1 + m)), key=area)
        if not hits:
            cells.append("%d evals, empty" % len(order))
            continue
        k = next((i + 1 for i, n in enumerate(order) if n in hits), None)
        cells.append(str(k) if k else "miss (%d)" % len(order))
    print("| %s %d | %s | %s | %s | %s |" % (pdk, P, "yes" if hits else "none", *cells))
