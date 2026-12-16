#!/usr/bin/env python3
"""4.2: macNcs (carry-save acc) vs macN (fused add, fixed cuts) F2 achieved period
(P - WNS) and area per FOLD x STAGES, at the same period. Run: python3 explore/results/phase4/macNcs_cmp.py"""
import json, os
SW = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sweep")
def load(f, P):
    d = json.load(open(os.path.join(SW, f)))
    return {(p["choices"]["FOLD"], p["choices"]["STAGES"]): (P - p["F2"]["wns"], p["F2"]["area"])
            for p in d["points"] if p.get("F2") and p["F2"].get("wns") is not None}
for pdk, P in (("sky130hd", 4000), ("asap7", 500)):
    a, b = load(f"macN3_{pdk}_at{P}.json", P), load(f"macNcs4_{pdk}_at{P}.json", P)
    print(f"== {pdk} @ {P}: FOLD STAGES | macN period area | macNcs period area | dP% dA%")
    bp = min(a.values()); bc = min(b.values())
    for k in sorted(b):
        if k in a:
            (pa, aa), (pc, ac) = a[k], b[k]
            print(f"  {k[0]} {k[1]} | {pa:7.0f} {aa:8.0f} | {pc:7.0f} {ac:8.0f} | {100*(pc/pa-1):+5.0f} {100*(ac/aa-1):+5.0f}")
    print(f"  best period: macN {bp[0]:.0f} (area {bp[1]:.0f}), macNcs {bc[0]:.0f} (area {bc[1]:.0f})")
