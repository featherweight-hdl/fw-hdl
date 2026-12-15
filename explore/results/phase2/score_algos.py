"""Phase 2.3b: score each search algorithm against the exhaustive ground truth.

Run from the repo root:
    direnv exec . python explore/results/phase2/score_algos.py [--F F2] [--seeds 20]

Writes explore/results/phase2/score_<F>.json (per case x algorithm: evals per
seed) and score_<F>.csv (evals-to-band CDF per algorithm x design), and
prints the markdown tables for phase2.md section 2.3b.

Counting rules
- One evaluation = one tell() of a point that maps to a cached variant.
- A combination of parameter values with no cached variant (e.g. axireg
  0/0/0, excluded by the space's legality) is told infeasible at no cost.
- skipped variants (the sweep did not run them) are told infeasible and cost 1.
- feasible := feasible and admissible (the case's objective constraint).
- Evals-to-band: evaluations until a member of `hits` has been told.  None if
  the algorithm stops (ask() -> None) first; only the solver loop can.
- Cases with no feasible point (best null): evaluations until the algorithm
  stops or has seen every variant (cost to prove "nothing fits").
"""
import argparse
import collections
import csv
import json
import logging
import math
import os
import statistics
import sys

from zuspec.synth.explore.study import ALGORITHMS

HERE = os.path.dirname(os.path.abspath(__file__))
logging.getLogger("optuna").setLevel(logging.WARNING)
try:
    import optuna
    optuna.logging.set_verbosity(optuna.logging.WARNING)
except ImportError:
    pass


def _key(ch):
    return tuple(sorted(ch.items()))


def space_of(case):
    params = {}
    for v in case["variants"].values():
        for p, x in v["choices"].items():
            params.setdefault(p, set()).add(x)
    return {p: sorted(xs) for p, xs in params.items()}


def run_one(case, algo, seed, params, table, budget, paid=None):
    """-> (evals_to_band or None, evals_used, stopped_early).
    paid: configs already synthesized (shortcut); they cost nothing and are
    added to as the run goes."""
    a = ALGORITHMS[algo](params, seed)
    hits = set(case["hits"])
    nvar = len(case["variants"])
    seen = set()
    evals = 0
    for _ in range(budget):
        ch = a.ask()
        if ch is None:
            return None, evals, True
        name = table.get(_key(ch))
        if name is None:
            a.tell(ch, {"feasible": False, "area": None, "wns": None})
            continue
        v = case["variants"][name]
        if name not in seen:
            seen.add(name)
            if paid is None or name not in paid:
                evals += 1
            if paid is not None:
                paid.add(name)
        ok = bool(v.get("feasible")) and bool(v.get("admissible")) \
            and not v.get("skipped")
        a.tell(ch, {"feasible": ok,
                    "area": v.get("area") if not v.get("skipped") else None,
                    "wns": v.get("wns")})
        if name in hits:
            return evals, evals, False
        if not hits and len(seen) == nvar:
            return evals, evals, False
    return None, evals, False


def pct(xs, q):
    xs = sorted(xs)
    if not xs:
        return None
    k = max(0, math.ceil(q * len(xs)) - 1)
    return xs[k]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--F", default="F2")
    ap.add_argument("--seeds", type=int, default=20)
    ap.add_argument("--algos", default=",".join(ALGORITHMS))
    args = ap.parse_args(argv)
    gt = json.load(open(os.path.join(HERE, "ground_truth.json")))
    cases = [c for c in gt["cases"] if c["F"] == args.F]
    algos = args.algos.split(",")
    out = {"F": args.F, "seeds": args.seeds, "cases": []}
    unmapped = collections.Counter()
    for i, c in enumerate(cases):
        params = space_of(c)
        table = {_key(v["choices"]): n for n, v in c["variants"].items()}
        ncomb = math.prod(len(v) for v in params.values())
        if ncomb != len(table):
            unmapped[(c["design"], ncomb - len(table))] += 1
        rec = {"id": c["id"], "design": c["design"], "pdk": c["pdk"],
               "group": c["group"], "period_ps": c["period_ps"],
               "objective": c["objective"], "space": len(c["variants"]),
               "best": c["best"], "nhits": len(c["hits"]), "runs": {}}
        for al in algos:
            rec["runs"][al] = [run_one(c, al, s, params, table, 4 * ncomb + 10)
                               for s in range(args.seeds)]
        out["cases"].append(rec)
        print(f"[{i + 1}/{len(cases)}] {c['id']}", file=sys.stderr)
    out["unmapped"] = {f"{d}:{n}": k for (d, n), k in unmapped.items()}
    json.dump(out, open(os.path.join(HERE, f"score_{args.F}.json"), "w"),
              indent=1)
    report(out, algos)


def report(out, algos):
    F = out["F"]
    groups = collections.defaultdict(lambda: collections.defaultdict(list))
    nofit = collections.defaultdict(lambda: collections.defaultdict(list))
    ncases = collections.Counter()
    for c in out["cases"]:
        g = (c["design"], c["space"])
        if c["best"] is None:
            for al in algos:
                nofit[g][al] += [r[1] for r in c["runs"][al]]
            continue
        ncases[g] += 1
        for al in algos:
            groups[g][al] += [(r[0], c["space"]) for r in c["runs"][al]]
    print(f"\nUnmapped combinations (design:missing -> cases): {out['unmapped']}")
    print(f"\n### {F}: evaluations to reach the band "
          "(median / p90 / success within ceil(20 % of space) / solver stops)\n")
    print("| design | space | cases | " + " | ".join(algos) + " |")
    print("|---|---|---|" + "---|" * len(algos))
    rows = []
    for g in sorted(groups):
        cells = []
        for al in algos:
            rs = groups[g][al]
            lim = math.ceil(0.2 * g[1])
            got = [e for e, _ in rs if e is not None]
            miss = sum(1 for e, _ in rs if e is None)
            succ = sum(1 for e in got if e <= lim) / len(rs)
            med = statistics.median(got) if got else None
            p90 = pct(got, 0.9)
            cell = f"{med:g} / {p90} / {succ:.0%}" if got else "- / - / 0%"
            if miss:
                cell += f" / miss {miss / len(rs):.0%}"
            cells.append(cell)
            rows.append((g, al, rs))
        print(f"| {g[0]} | {g[1]} | {ncases[g]} | " + " | ".join(cells) + " |")
    if nofit:
        print(f"\n### {F}: cases with no feasible point: evaluations until "
              "the method stops (median / max)\n")
        print("| design | space | " + " | ".join(algos) + " |")
        print("|---|---|" + "---|" * len(algos))
        for g in sorted(nofit):
            print(f"| {g[0]} | {g[1]} | " + " | ".join(
                f"{statistics.median(nofit[g][al]):g} / {max(nofit[g][al])}"
                for al in algos) + " |")
    # CDF CSV: fraction of (case, seed) runs in band after k evaluations
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        f"score_{F}.csv")
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["design", "space", "algorithm", "k", "frac_in_band"])
        for g, al, rs in rows:
            for k in range(1, g[1] + 1):
                w.writerow([g[0], g[1], al, k, round(
                    sum(1 for e, _ in rs if e is not None and e <= k)
                    / len(rs), 3)])
    shortcut(out, algos)


def shortcut(out, algos):
    """'One synthesis per config, then a period check': within one
    (design, pdk, group, objective) run the periods loosest first and charge
    a config only the first time it is synthesized in the group."""
    gt = json.load(open(os.path.join(HERE, "ground_truth.json")))
    byid = {c["id"]: c for c in gt["cases"]}
    grp = collections.defaultdict(list)
    for c in out["cases"]:
        grp[(c["design"], c["pdk"], json.dumps(c["group"], sort_keys=True),
             c["objective"])].append(c)
    # does a config's area stay the same across periods? (pre-fix: yes)
    same = diff = 0
    for cs in grp.values():
        areas = collections.defaultdict(set)
        for c in cs:
            for n, v in byid[c["id"]]["variants"].items():
                if v.get("area") is not None and not v.get("skipped"):
                    areas[n].add(round(v["area"], 1))
        for s in areas.values():
            if len(s) > 1:
                diff += 1
            else:
                same += 1
    print(f"\nShortcut check: configs whose area is identical at every period "
          f"of their group: {same}; differing: {diff}")
    # rerun each group with a shared synthesis cache, loosest period first;
    # a config is charged once per group, later periods only check timing
    tot = collections.defaultdict(lambda: [0, 0])     # algo -> [plain, shortcut]
    for cs in grp.values():
        cs = sorted(cs, key=lambda c: -c["period_ps"])
        for al in algos:
            plain, cut = [], []
            for seed in range(out["seeds"]):
                paid = set()
                p = s_ = 0
                for c in cs:
                    case = byid[c["id"]]
                    params = space_of(case)
                    table = {_key(v["choices"]): n
                             for n, v in case["variants"].items()}
                    budget = 4 * math.prod(len(v) for v in params.values()) + 10
                    p += run_one(case, al, seed, params, table, budget)[1]
                    s_ += run_one(case, al, seed, params, table, budget,
                                  paid)[1]
                plain.append(p)
                cut.append(s_)
            tot[al][0] += statistics.median(plain)
            tot[al][1] += statistics.median(cut)
    print("\n| algorithm | syntheses, each period alone | with shortcut | saved |")
    print("|---|---|---|---|")
    for al in algos:
        a, b = tot[al]
        print(f"| {al} | {a:g} | {b:g} | {1 - b / a:.0%} |")
    print(f"({len(grp)} groups; sum over groups of the median over seeds; "
          "runs stop at the band, or at the end of the space when nothing fits)")

if __name__ == "__main__":
    main()
