#!/usr/bin/env python3
"""2b.4: score each search algorithm on the 144-config mulN W16 space.

Same counting rules as explore/results/phase2/score_algos.py (imported; see
its docstring), restricted to the ground-truth cases tagged mulN2b.
`descent` runs without timing hints, `descent_h` with the hints from
mulN's space.json (WNS-guided descent, 2b.1); solver_rs / solver_pr /
solver_rs_pr: solver with RED x STAGES / PPG x RED / both interaction terms.

Run from the repo root:
    direnv exec . python explore/results/phase2b/score2b.py [--seeds 20] [--algos a,b]

Writes explore/results/phase2b/score2b_F2.json and score2b_F2.csv (CDF) and
prints the markdown tables (evaluations to band; shortcut savings).
"""
import argparse
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "explore", "results", "phase2"))

import score_algos as sa                                   # noqa: E402
from zuspec.synth.explore import study                      # noqa: E402

TAG = "mulN2b"
# solver with interaction terms in its area model (2b.4)
INTER = {"solver_rs": [("RED", "STAGES")],
         "solver_pr": [("PPG", "RED")],
         "solver_rs_pr": [("RED", "STAGES"), ("PPG", "RED")]}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=20)
    ap.add_argument("--algos", default="random,descent,descent_h,local,tpe,solver")
    ap.add_argument("--out", default="sub", help="file tag when --algos is not the default")
    args = ap.parse_args(argv)
    hints = study.timing_hints(json.load(open(os.path.join(
        ROOT, "examples/explore/rungs/designs/mulN/space.json"))))
    algos = args.algos.split(",")
    table_alg = {}
    for al in algos:
        if al in INTER:
            table_alg[al] = (lambda ix: lambda p, s: study.SolverLoop(
                p, s, interactions=ix))(INTER[al])
        elif al == "descent_h":
            table_alg[al] = lambda p, s: study.CoordinateDescent(p, s, hints=hints)
        else:
            table_alg[al] = (lambda n: lambda p, s: study.make_algorithm(n, p, s))(al)
    sa.ALGORITHMS = table_alg                # run_one builds via this dict
    sa.__file__ = os.path.join(HERE, "score2b.py")   # report() writes its CSV next to __file__
    gt = json.load(open(os.path.join(ROOT, "explore/results/phase2/ground_truth.json")))
    cases = [c for c in gt["cases"] if c.get("space_tag") == TAG and c["F"] == "F2"]
    out = {"F": "F2", "seeds": args.seeds, "hints": hints, "cases": [], "unmapped": {}}
    for i, c in enumerate(cases):
        params = sa.space_of(c)
        table = {sa._key(v["choices"]): n for n, v in c["variants"].items()}
        ncomb = math.prod(len(v) for v in params.values())
        assert ncomb == len(table) == 144, (c["id"], ncomb, len(table))
        rec = {"id": c["id"], "design": c["design"], "pdk": c["pdk"],
               "group": c["group"], "period_ps": c["period_ps"],
               "objective": c["objective"], "space": len(c["variants"]),
               "best": c["best"], "nhits": len(c["hits"]), "runs": {}}
        for al in algos:
            rec["runs"][al] = [sa.run_one(c, al, s, params, table, 4 * ncomb + 10)
                               for s in range(args.seeds)]
        out["cases"].append(rec)
        print(f"[{i + 1}/{len(cases)}] {c['id']}", file=sys.stderr, flush=True)
    tag = "" if args.algos == ap.get_default("algos") else "_" + args.out
    json.dump(out, open(os.path.join(HERE, f"score2b_F2{tag}.json"), "w"), indent=1)
    # report() names its CSV score_<F>.csv; give it F = "2b_F2"
    out["F"] = "2b_F2" + tag
    sa.report(out, algos)
    # per-case table: median evals to band per algorithm
    print("\n### per case: median evals to band (miss = no hit in budget)\n")
    print("| case | hits | " + " | ".join(algos) + " |")
    print("|---|---|" + "---|" * len(algos))
    for r in out["cases"]:
        if r["best"] is None:
            continue
        cells = []
        for al in algos:
            got = sorted(e for e, _, _ in r["runs"][al] if e is not None)
            cells.append(f"{got[len(got) // 2]:g}" if got else "miss")
        cid = r["id"].replace("mulN2b/", "").replace("/WIDTH=16", "").replace("/F2", "")
        print(f"| {cid} | {r['nhits']} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main()
