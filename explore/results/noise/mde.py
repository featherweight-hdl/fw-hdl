"""Phase-0 step 0.8: how far apart can two median-of-k evaluations of the same
design land?  For each design x rung x PDK, take every subset of k of the
10 replicates, compute the median min-met period, and report
(max - min) / median-of-all for k = 1 (the full noise band), 3 and 5.
Reads the 0.6b/0.6c1 json only; no tool runs.
Usage: python3 explore/results/noise/mde.py
"""
import itertools
import json
import os
import statistics

HERE = os.path.dirname(os.path.abspath(__file__))
DESIGNS = ["add32_ripple", "add32_ks", "mul16", "crc32_8", "skid32", "gcd"]


def load(design, pdk):
    rows = {}
    for suffix in ("", "_f3e10"):
        path = os.path.join(HERE, f"{design}_{pdk}_k10{suffix}.json")
        if not os.path.exists(path):
            continue
        for ent in json.load(open(path)):
            rows[ent["rung"]] = [r["min_period_ps"] for r in ent["rows"]
                                 if r.get("min_period_ps")]
    return rows


def band(vals, k):
    ref = statistics.median(vals)
    meds = [statistics.median(s) for s in itertools.combinations(vals, k)]
    return 100.0 * (max(meds) - min(meds)) / ref


print("| design | pdk | rung | k=1 (band) | median of 3 | median of 5 |")
print("|---|---|---|---|---|---|")
for pdk in ("sky130", "asap7"):
    for d in DESIGNS:
        for rung, vals in sorted(load(d, pdk).items()):
            if len(vals) < 5:
                continue
            print(f"| {d} | {pdk} | {rung} | {band(vals, 1):.1f} % | "
                  f"{band(vals, 3):.1f} % | {band(vals, 5):.1f} % |")
