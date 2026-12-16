"""Step 3.1: F1 (generic yosys + orfs.YosysQoR) on all 144 mulN W16 configs,
k=3 replicates (base, __p1, __p2), stored in the explore DB (fidelity F1).
Resumable: DB hits cost nothing. Writes explore/results/phase3/f1_mulN.json.
Run from the repo root: direnv exec . python explore/results/phase3/f1_all.py
"""
import json, os, sys, time
from zuspec.synth.explore.db import ExploreDB
from zuspec.synth.explore import evaluate as ev, noise as nz

FLOW = os.path.abspath("examples/explore/rungs")
SRC = "explore/results/sweep/mulN2b_asap7_at800.json"
OUT = "explore/results/phase3/f1_mulN.json"
PERIOD = 1500  # F1 has no liberty; the period only enters the key

pts = json.load(open(SRC))["points"]
res = []
t_tool = 0.0
with ExploreDB("explore/db/explore.sqlite") as db:
    for i, p in enumerate(pts):
        rows = []
        for r in nz.replicate_names(FLOW, p["name"], 3):
            e, hit = ev.evaluate(db, FLOW, r["name"], "F1", "sky130hd", PERIOD,
                                 seed=r["seed"])
            if not hit:
                t_tool += e.get("runtime_s") or 0.0
            q = e.get("qor")
            q = json.loads(q) if isinstance(q, str) else (q or {})
            ct = q.get("cell_types", {})
            rows.append({"name": r["name"], "seed": r["seed"],
                         "status": e.get("status"),
                         "cells": e.get("cell_count"), "ffs": e.get("ff_count"),
                         "and": ct.get("$_AND_"), "not": ct.get("$_NOT_"),
                         "depth": e.get("logic_depth"),
                         "runtime_s": e.get("runtime_s"), "hit": hit})
        res.append({"name": p["name"], "choices": p["choices"], "F1_rows": rows})
        print("%3d %s %s" % (i, p["name"],
              [(x["cells"], x["depth"]) for x in rows]), flush=True)
json.dump({"period_ps": PERIOD, "tool_time_s": t_tool, "points": res},
          open(OUT, "w"), indent=1)
print("done tool_time_s=%.1f" % t_tool)
