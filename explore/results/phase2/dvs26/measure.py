"""2.6: measure the 2.3 solver loop: solve() calls per answer, unsat calls,
exclusions per call, time in pruning (numpy) vs dv-solve. No tool jobs."""
import json, os, sys, time, math, collections, statistics as st
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import score_algos as S
from zuspec.synth.explore import study as M
T = collections.defaultdict(float); N = collections.Counter(); EX = []
op, oa = M.SolverLoop.pruned, M.SolverLoop._ask_dvs
def pruned(self):
    t = time.perf_counter(); r = op(self); T["prune"] += time.perf_counter() - t; return r
def ask(self, excl, seed):
    t = time.perf_counter(); r = oa(self, excl, seed); T["solve"] += time.perf_counter() - t
    N["calls"] += 1; EX.append(len(excl))
    if r is None: N["unsat"] += 1
    return r
M.SolverLoop.pruned, M.SolverLoop._ask_dvs = pruned, ask
gt = json.load(open(os.path.join(os.path.dirname(__file__), "..", "ground_truth.json")))
res = {}
for d in ("mulN", "axireg"):
    T.clear(); N.clear(); EX.clear(); runs = 0; nprun = 0
    for c in [c for c in gt["cases"] if c["F"] == "F2" and c["design"] == d]:
        params = S.space_of(c)
        table = {S._key(v["choices"]): n for n, v in c["variants"].items()}
        nc = math.prod(len(v) for v in params.values())
        for s in range(20):
            S.run_one(c, "solver", s, params, table, 4 * nc + 10); runs += 1
    res[d] = {"runs": runs, "solve_calls": N["calls"], "calls_per_run": N["calls"] / runs,
              "unsat_calls": N["unsat"], "excl_median": st.median(EX), "excl_max": max(EX),
              "t_solve_s": T["solve"], "t_prune_s": T["prune"],
              "ms_per_solve": 1000 * T["solve"] / N["calls"]}
    print(d, json.dumps(res[d]))
json.dump(res, open(os.path.join(os.path.dirname(__file__), "measure.json"), "w"), indent=1)
