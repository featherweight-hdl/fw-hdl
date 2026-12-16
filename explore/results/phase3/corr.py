"""Step 3.1: rank correlation of F1 (generic yosys) vs F2 on the 144 mulN W16
configs. F2 from the 2b.3 at-period sweep at the loosest period Pref of each
node (shortcut: min period = Pref - wns, area at Pref), median of k=3 seeds.
F1 metrics: median of k=3 replicates. Prints Markdown tables; writes corr.json.
Run from the repo root: python3 explore/results/phase3/corr.py
"""
import json, statistics as st, itertools

F1 = json.load(open("explore/results/phase3/f1_mulN.json"))["points"]
PREF = {"sky130hd": 10000, "asap7": 1250}
NOISE = 0.01  # 1 % floor (phase 2b)


def ranks(x):
    o = sorted(range(len(x)), key=lambda i: x[i])
    r = [0.0] * len(x)
    i = 0
    while i < len(o):
        j = i
        while j + 1 < len(o) and x[o[j + 1]] == x[o[i]]:
            j += 1
        for k in range(i, j + 1):
            r[o[k]] = (i + j) / 2.0
        i = j + 1
    return r


def spearman(a, b):
    ra, rb = ranks(a), ranks(b)
    ma, mb = st.mean(ra), st.mean(rb)
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    den = (sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb)) ** 0.5
    return num / den if den else float("nan")


def pairs(f1, f2):
    """Concordance over pairs whose F2 values differ by > NOISE (relative).
    F1 ties count as half. Returns (n_pairs, concordant fraction)."""
    n = c = 0
    for i, j in itertools.combinations(range(len(f2)), 2):
        a, b = f2[i], f2[j]
        if abs(a - b) <= NOISE * min(a, b):
            continue
        n += 1
        d1 = f1[i] - f1[j]
        if d1 == 0:
            c += 0.5
        elif (d1 > 0) == (a > b):
            c += 1
    return n, (c / n if n else float("nan"))


f1 = {p["name"]: p for p in F1}
F1M = {}
for p in F1:
    ok = [r for r in p["F1_rows"] if r["status"] == "ok"]
    F1M[p["name"]] = {k: st.median(r[k] for r in ok)
                      for k in ("cells", "and", "depth", "ffs")}
    F1M[p["name"]]["logic"] = F1M[p["name"]]["cells"] - F1M[p["name"]]["ffs"]
    F1M[p["name"]]["rt"] = sum(r["runtime_s"] or 0 for r in ok) / len(ok)

out = {}
print("| node | F1 metric | F2 metric | n | Spearman all | Spearman per STAGES (min..max) | pairs > 1 % | concordant |")
print("|---|---|---|---|---|---|---|---|")
for pdk, pref in PREF.items():
    pts = json.load(open("explore/results/sweep/mulN2b_%s_at%d.json" % (pdk, pref)))["points"]
    f2 = {}
    for p in pts:
        ok = [r for r in p["F2_rows"] if r["status"] == "ok"]
        if not ok or p["name"] not in F1M:
            continue
        f2[p["name"]] = {"period": pref - st.median(r["wns_ps"] for r in ok),
                         "area": st.median(r["area_um2"] for r in ok),
                         "stages": p["choices"]["STAGES"]}
    names = sorted(f2)
    for m1, m2 in (("depth", "period"), ("cells", "area"), ("logic", "area"),
                   ("and", "area"), ("ffs", "area")):
        a = [F1M[n][m1] for n in names]
        b = [f2[n][m2] for n in names]
        rho = spearman(a, b)
        per = []
        for s in sorted({f2[n]["stages"] for n in names}):
            sub = [n for n in names if f2[n]["stages"] == s]
            per.append(spearman([F1M[n][m1] for n in sub], [f2[n][m2] for n in sub]))
        npair, conc = pairs(a, b)
        out["%s/%s/%s" % (pdk, m1, m2)] = {"n": len(names), "rho": rho,
                                          "rho_per_stage": per,
                                          "pairs": npair, "concordant": conc}
        print("| %s | %s | %s | %d | %.3f | %.2f..%.2f | %d | %.3f |" % (
            pdk, m1, m2, len(names), rho, min(per), max(per), npair, conc))
rt = [v["rt"] for v in F1M.values()]
out["f1_runtime_s"] = {"mean": st.mean(rt), "max": max(rt)}
print("\nF1 runtime per run: mean %.2f s, max %.2f s" % (st.mean(rt), max(rt)))
# F1 replicate spread
sp = []
for p in F1:
    c = [r["cells"] for r in p["F1_rows"]]
    d = [r["depth"] for r in p["F1_rows"]]
    sp.append((100 * (max(c) - min(c)) / min(c), max(d) - min(d)))
out["f1_spread"] = {"cells_pct_max": max(s[0] for s in sp),
                    "cells_any": sum(s[0] > 0 for s in sp),
                    "depth_any": sum(s[1] > 0 for s in sp),
                    "depth_max": max(s[1] for s in sp)}
print("F1 replicate spread:", out["f1_spread"])
json.dump(out, open("explore/results/phase3/corr.json", "w"), indent=1)


# Calibrated area proxy: area ~ c0 + a*logic + b*ffs, least squares per node
# (in-sample, 3 parameters; the 'feedback' form an estimator would use).
def lstsq3(X, y):
    import itertools as it
    n = len(X[0])
    A = [[sum(r[i] * r[j] for r in X) for j in range(n)] for i in range(n)]
    v = [sum(r[i] * t for r, t in zip(X, y)) for i in range(n)]
    for i in range(n):  # Gauss-Jordan
        p = A[i][i]
        for j in range(n):
            A[i][j] /= p
        v[i] /= p
        for k in range(n):
            if k != i:
                f = A[k][i]
                for j in range(n):
                    A[k][j] -= f * A[i][j]
                v[k] -= f * v[i]
    return v

print("\n| node | calibrated F1 area (c0 + a*logic + b*FF) | Spearman all | per STAGES | pairs > 1 % concordant | median abs err |")
print("|---|---|---|---|---|---|")
for pdk, pref in PREF.items():
    pts = json.load(open("explore/results/sweep/mulN2b_%s_at%d.json" % (pdk, pref)))["points"]
    rows = []
    for p in pts:
        ok = [r for r in p["F2_rows"] if r["status"] == "ok"]
        m = F1M[p["name"]]
        rows.append((m["logic"], m["ffs"], st.median(r["area_um2"] for r in ok),
                     p["choices"]["STAGES"]))
    c = lstsq3([[1.0, r[0], r[1]] for r in rows], [r[2] for r in rows])
    est = [c[0] + c[1] * r[0] + c[2] * r[1] for r in rows]
    y = [r[2] for r in rows]
    per = [spearman([e for e, r in zip(est, rows) if r[3] == s],
                    [r[2] for r in rows if r[3] == s]) for s in range(6)]
    npair, conc = pairs(est, y)
    err = st.median(abs(e - t) / t for e, t in zip(est, y))
    out["%s/calib_area" % pdk] = {"coef": c, "rho": spearman(est, y),
                                  "rho_per_stage": per, "concordant": conc,
                                  "median_abs_err": err}
    print("| %s | c0=%.1f a=%.4f b=%.3f | %.3f | %.2f..%.2f | %.3f | %.1f %% |" % (
        pdk, c[0], c[1], c[2], spearman(est, y), min(per), max(per), conc, 100 * err))
json.dump(out, open("explore/results/phase3/corr.json", "w"), indent=1)
