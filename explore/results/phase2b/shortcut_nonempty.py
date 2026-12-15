#!/usr/bin/env python3
"""2b.4: shortcut savings per algorithm over the mulN2b cases that have a
feasible pick (empty cases force every config, which hides the saving).
Run from the repo root after score2b.py:
    direnv exec . python explore/results/phase2b/shortcut_nonempty.py"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "phase2"))
sys.path.insert(0, HERE)
import score_algos as sa
import score2b
from zuspec.synth.explore import study
out = json.load(open(os.path.join(HERE, "score2b_F2.json")))
hints = out["hints"]
algos = list(out["cases"][0]["runs"])
sa.ALGORITHMS = {a: (lambda n: (lambda p, s: study.CoordinateDescent(p, s, hints=hints))
                     if n == "descent_h" else (lambda p, s: study.make_algorithm(n, p, s)))(a)
                 for a in algos}
out["cases"] = [c for c in out["cases"] if c["best"] is not None]
sa.shortcut(out, algos)
