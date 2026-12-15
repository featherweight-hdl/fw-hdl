"""1b.5 datasheet per family: area vs (width, target period), with a fit.

Data: period-sweep JSONs explore/results/sweep/<d>_<pdk>_at<P>[_B2].json
(one run per replicate at the target period; F2 = synth, F3 = floorplan).
Area is the F2 median (present on every point; band from the sweep file).

Fit per (design, node, family), family = choices minus the size parameter:
    ln A = b0 + b1 ln S + b2 * (Pmin / P)
S = size parameter (WIDTH, DW for crcN, DEPTH for axififo; none for axireg),
Pmin = tightest target period swept on that node. Train on every period
but the held-out one (median target period per design/node); report the
error of the prediction at the held-out period.

Cross-node ratio: per config feasible on both nodes at each node's loosest
period, F2 area sky130hd / asap7; median per design (and per family).

Usage (repo root): python3 explore/results/phase1b/datasheet.py [--md out.md]
"""
import argparse, glob, json, math, re, statistics, collections

SIZE = {"addN": "WIDTH", "mulN": "WIDTH", "crcN": "DW", "axififo": "DEPTH", "axireg": None}


def load():
    """rows[(design, pdk)] -> {config_key: {period: (feasible, f2_area, f3_area)}}"""
    rows = collections.defaultdict(lambda: collections.defaultdict(dict))
    periods = collections.defaultdict(set)
    choices = {}
    band = {}
    for f in sorted(glob.glob("explore/results/sweep/*_at*.json")):
        m = re.match(r".*/(\w+?)_(sky130hd|asap7)_at(\d+)(_B2)?\.json$", f)
        if not m:
            continue
        d = json.load(open(f))
        key, P = (m[1], m[2]), int(m[3])
        periods[key].add(P)
        band[key] = d.get("band_F2_pct", {}).get("area")
        for p in d["points"]:
            ck = json.dumps(p["choices"], sort_keys=True)
            choices[ck] = p["choices"]
            f2, f3 = p.get("F2") or {}, p.get("F3") or {}
            rows[key][ck][P] = (bool(f2.get("feasible")), f2.get("area"),
                                f3.get("area") if f3.get("feasible") else None)
    return rows, periods, choices, band


def family(design, ch):
    s = SIZE[design]
    return ",".join(f"{k}={v}" for k, v in sorted(ch.items()) if k != s) or "-"


def lstsq(X, y):
    """Normal equations with a tiny ridge; X rows are feature lists."""
    n = len(X[0])
    A = [[sum(r[i] * r[j] for r in X) + (1e-9 if i == j else 0) for j in range(n)] for i in range(n)]
    b = [sum(r[i] * yy for r, yy in zip(X, y)) for i in range(n)]
    for i in range(n):  # Gauss-Jordan
        piv = max(range(i, n), key=lambda k: abs(A[k][i]))
        A[i], A[piv], b[i], b[piv] = A[piv], A[i], b[piv], b[i]
        for k in range(n):
            if k != i and A[i][i]:
                f = A[k][i] / A[i][i]
                A[k] = [a - f * c for a, c in zip(A[k], A[i])]
                b[k] -= f * b[i]
    return [b[i] / A[i][i] if A[i][i] else 0.0 for i in range(n)]


def feats(design, ch, P, Pmin, with_size):
    f = [1.0]
    if with_size:
        f.append(math.log(ch[SIZE[design]]))
    f.append(Pmin / P)
    return f


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--md")
    a = ap.parse_args()
    rows, periods, choices, band = load()
    out = []
    w = out.append

    # ---- datasheet tables
    w("### Datasheet (F2 area um^2 at each target period; '-' = not met, "
      "'.' = skipped by the prior)\n")
    for (d, pdk) in sorted(rows):
        Ps = sorted(periods[(d, pdk)])
        w(f"**{d} / {pdk}** (F2 area band {band[(d, pdk)]} %; "
          f"Pmin met = tightest target met)\n")
        w("| family | " + (SIZE[d] or "config") + " | " + " | ".join(f"{P} ps" for P in Ps) + " | Pmin met |")
        w("|---|---|" + "---|" * len(Ps) + "---|")
        for ck in sorted(rows[(d, pdk)], key=lambda c: (family(d, choices[c]), choices[c].get(SIZE[d] or "", 0))):
            ch, r = choices[ck], rows[(d, pdk)][ck]
            cells = []
            for P in Ps:
                if P not in r:
                    cells.append(".")
                elif not r[P][0]:
                    cells.append("-")
                else:
                    cells.append(f"{r[P][1]:.0f}")
            met = [P for P in Ps if P in r and r[P][0]]
            w(f"| {family(d, ch)} | {ch.get(SIZE[d], '-') if SIZE[d] else '-'} | "
              + " | ".join(cells) + f" | {min(met) if met else 'none'} |")
        w("")

    # ---- fit and held-out error
    w("### Fit: ln A = b0 + b1 ln S + b2 (Pmin/P), held-out median period\n")
    w("| design | node | held-out P | family | n train | b1 (size exp) | b2 (period) | "
      "held-out pts | median abs err % | max abs err % | size-only err % |")
    w("|---|---|---|---|---|---|---|---|---|---|---|")
    summ = collections.defaultdict(list)
    for (d, pdk) in sorted(rows):
        Ps = sorted(periods[(d, pdk)])
        Pmin, Ph = Ps[0], Ps[len(Ps) // 2]
        fams = collections.defaultdict(list)
        for ck, r in rows[(d, pdk)].items():
            for P, (feas, a2, _) in r.items():
                if feas and a2:
                    fams[family(d, choices[ck])].append((choices[ck], P, a2))
        for fam, pts in sorted(fams.items()):
            tr = [p for p in pts if p[1] != Ph]
            te = [p for p in pts if p[1] == Ph]
            sizes = {p[0][SIZE[d]] for p in tr} if SIZE[d] else set()
            ws = len(sizes) >= 2
            if not te or len(tr) < 2:
                continue
            X = [feats(d, c, P, Pmin, ws) for c, P, _ in tr]
            b = lstsq(X, [math.log(A) for *_, A in tr])
            errs = [abs(math.exp(sum(x * y for x, y in zip(b, feats(d, c, P, Pmin, ws)))) / A - 1) * 100
                    for c, P, A in te]
            # baseline: same fit without the period term
            X0 = [f[:-1] for f in X]
            b0 = lstsq(X0, [math.log(A) for *_, A in tr])
            e0 = [abs(math.exp(sum(x * y for x, y in zip(b0, feats(d, c, P, Pmin, ws)[:-1]))) / A - 1) * 100
                  for c, P, A in te]
            summ[(d, pdk)].append((statistics.median(errs), statistics.median(e0), len(te)))
            w(f"| {d} | {pdk} | {Ph} | {fam} | {len(tr)} | "
              f"{b[1]:.2f} | {b[-1]:+.2f} | {len(te)} | " +
              f"{statistics.median(errs):.1f} | {max(errs):.1f} | {statistics.median(e0):.1f} |"
              if ws else
              f"| {d} | {pdk} | {Ph} | {fam} | {len(tr)} | - | {b[-1]:+.2f} | {len(te)} | "
              f"{statistics.median(errs):.1f} | {max(errs):.1f} | {statistics.median(e0):.1f} |")
    w("")
    w("Per design/node (median over families of the family median error):\n")
    w("| design | node | families | held-out pts | fit err % | size-only err % |")
    w("|---|---|---|---|---|---|")
    for k, v in sorted(summ.items()):
        w(f"| {k[0]} | {k[1]} | {len(v)} | {sum(x[2] for x in v)} | "
          f"{statistics.median(x[0] for x in v):.1f} | {statistics.median(x[1] for x in v):.1f} |")
    w("")

    # ---- cross-node ratio
    w("### Cross-node ratio: F2 area sky130hd / asap7 at each node's loosest period\n")
    w("| design | family | configs | median ratio | min | max |")
    w("|---|---|---|---|---|---|")
    for d in sorted({k[0] for k in rows}):
        s, a7 = rows.get((d, "sky130hd"), {}), rows.get((d, "asap7"), {})
        if not s or not a7:
            continue
        Ps, Pa = max(periods[(d, "sky130hd")]), max(periods[(d, "asap7")])
        byfam = collections.defaultdict(list)
        for ck in set(s) & set(a7):
            rs, ra = s[ck].get(Ps), a7[ck].get(Pa)
            if rs and ra and rs[0] and ra[0] and rs[1] and ra[1]:
                byfam[family(d, choices[ck])].append(rs[1] / ra[1])
        allr = [x for v in byfam.values() for x in v]
        for fam, v in sorted(byfam.items()):
            w(f"| {d} | {fam} | {len(v)} | {statistics.median(v):.1f} | {min(v):.1f} | {max(v):.1f} |")
        if allr:
            w(f"| **{d}** | all | {len(allr)} | **{statistics.median(allr):.1f}** | "
              f"{min(allr):.1f} | {max(allr):.1f} |")
    w("")
    text = "\n".join(out)
    print(text)
    if a.md:
        open(a.md, "w").write(text + "\n")


if __name__ == "__main__":
    main()
