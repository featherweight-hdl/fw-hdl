"""Compare post-fix at-period sweeps with pre-fix (prefix_abcD/): F2 area per
config and the least-area feasible pick per width group. Usage (repo root):
python3 explore/results/phase2/cmp_prefix.py explore/results/sweep/addN_sky130hd_at4000.json ..."""
import json, os, sys
def load(p):
    d = json.load(open(p)); r = {}
    for pt in d["points"]:
        f = pt.get("F2") or {}
        r[json.dumps(pt["choices"], sort_keys=True)] = (pt["group"], f.get("feasible"), f.get("area"))
    return r
def picks(r):
    best = {}
    for c, (g, ok, a) in r.items():
        if ok and a is not None and (g not in best or a < best[g][1]): best[g] = (c, a)
    return best
for p in sys.argv[1:]:
    old = os.path.join(os.path.dirname(p), "prefix_abcD", os.path.basename(p))
    n, o = load(p), load(old)
    dA = sorted(100 * (n[c][2] - o[c][2]) / o[c][2] for c in n if c in o and n[c][2] and o[c][2])
    feas = sum(1 for c in n if c in o and n[c][1] != o[c][1])
    bn, bo = picks(n), picks(o)
    ch = [g for g in bn if g in bo and bn[g][0] != bo[g][0]]
    print(f"{os.path.basename(p)}: area change min {dA[0]:+.1f}% median {dA[len(dA)//2]:+.1f}% max {dA[-1]:+.1f}%"
          f"; feasibility flips {feas}; groups {len(bn)}, pick changed {len(ch)}"
          + "".join(f"\n    {g}: {bo[g][0]} -> {bn[g][0]}" for g in ch))
