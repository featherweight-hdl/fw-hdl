"""3.3 part 2: gate-level stage model of mulN vs F2 min period, 144 configs, both nodes.

mulN.v (examples/explore/rungs/designs/mulN/) is all bitwise gates, so the
word-level `mul`/`add` ops do not apply. This script mirrors the RTL's
structure: PPG, NL carry-save levels, the final prefix/ripple adder (AL
levels), and the STAGES registers placed by the RTL's cut() function, then
costs each register-to-register stage with gate ops of a DelayModel.
Model period = max stage. Truth = per-config F2 min period from the 2b.3
sweeps: min over targets of (target - median WNS) over ok rows.

Run from the repo root: direnv exec . python3 explore/results/phase3/mulN_model.py
"""
import json, math, statistics as st, sys, itertools
from zuspec.synth.proc.delay import DelayModel
# ranks/spearman/pairs copied from corr.py (which runs its analysis on import)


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


NOISE = 0.01

W = 16
PW = 2 * W
NODES = {'sky130hd': ('sky130hd-tt', 'sky130hd-tt-f2'), 'asap7': ('asap7-tt', 'asap7-tt-f2')}
TARGETS = {'sky130hd': [1600, 2500, 4000, 6300, 10000], 'asap7': [200, 315, 500, 800, 1250]}


# ---- RTL structure (mirrors mulN_core's functions) ----
def dh(n):
    d, nx = 2, 3
    while nx < n:
        d, nx = nx, (nx * 3) // 2
    return d


def ng(a, n):
    if n < 3:
        return 0
    if a == 0:
        return 1
    if a == 1:
        return n // 3
    return min(n - dh(n), n // 3)


def structure(ppg, red, final, stages, cuts=None, segs_only=False):
    """Stages as lists of segments. cuts: explicit set of boundaries (as mulN.v CUTA/CUTB);
    None = the RTL's fixed weighted-depth rule. segs_only: return the T+2 segments."""
    pb = 1 if ppg == 'booth4' else 0
    a = {'array': 0, 'wallace': 1, 'dadda': 2}[red]
    f = {'ripple': 0, 'sklansky': 1, 'ks': 2, 'bk': 3}[final]
    npp = (W // 2 + 1) + 1 if pb else W
    n, nl = npp, 0
    while n > 2:
        n -= ng(a, n)
        nl += 1
    lg = math.ceil(math.log2(PW))
    al = PW - 1 if f == 0 else (2 * lg - 1 if f == 3 else lg)
    pg = 2 if pb else 0
    T = nl + al
    wt = pg + 2 * nl + al

    def wpos(b):
        return pg + 2 * b if b <= nl else pg + 2 * nl + (b - nl)
    fixed, prev = set(), -1
    for i in range(1, stages + 1):
        fcut = -1
        for c in range(T, -1, -1):
            if wpos(c) * (stages + 1) >= i * wt:
                fcut = c
        if fcut <= prev:
            fcut = prev + 1
        fixed.add(fcut)
        prev = fcut
    cuts = fixed if cuts is None else set(cuts)
    assert len(cuts) == stages and all(0 <= c <= T for c in cuts)
    # Segments: 'ppg' -> boundary 0; 'csa' -> boundaries 1..NL;
    # 'pfx' -> NL+1..T (first one also does G0/P0); 'out' -> output register.
    # Each segment carries log2 of the fanout its driver sees (no buffering):
    # PPG and: b[r] drives W gates; Booth: b1 drives PW xors; CSA: x drives xor3+maj;
    # Sklansky level l: G drives 2^l bits (+ itself); KS/BK/ripple: 2.
    def pfo(l):
        return math.log2((1 << l) + 1) if f == 1 else 1.0
    segs = ([('ppg_booth', math.log2(PW)) if pb else ('ppg_and', math.log2(W))] +
            [('csa', 1.0)] * nl + [('pfx0', pfo(0))] + [('pfx', pfo(l)) for l in range(1, al)] +
            [('out', 0.0)])
    # segs[k] ends at boundary k (k = 0..T); segs[T+1] ends at the output register.
    if segs_only:
        return segs
    stg, cur = [], []
    for k, s in enumerate(segs):
        cur.append(s)
        if k in cuts:
            stg.append(cur)
            cur = []
    stg.append(cur)
    return stg


def gate_ops(seg):
    seg = seg[0] if isinstance(seg, tuple) else seg
    return {'ppg_and': [('and', 2)],
            'ppg_booth': [('xor', 2), ('and', 2), ('or', 2), ('xor', 2)],
            'csa': [('xor', 3)],
            'pfx0': [('xor', 2), ('and', 2), ('or', 2)],
            'pfx': [('and', 2), ('or', 2)],
            'out': [('xor', 2)]}[seg]


def gates(m, stage):
    return sum(m.wire + m.op(o[0], o[1], None)[0] for seg in stage for o in gate_ops(seg))


def fo(stage):
    return sum(seg[1] for seg in stage)


def stage_ps(m, stage):
    t = 0.0
    for s in stage:
        for o in gate_ops(s):
            t += m.wire + m.op(o[0], o[1], None)[0]
    return m.clk_to_q + t + m.wire + m.setup + m.margin


# ---- truth ----
def truth(pdk):
    best = {}
    for P in TARGETS[pdk]:
        for p in json.load(open(f'explore/results/sweep/mulN2b_{pdk}_at{P}.json'))['points']:
            ok = [r for r in p['F2_rows'] if r['status'] == 'ok']
            if not ok:
                continue
            per = P - st.median(r['wns_ps'] for r in ok)
            c = p['choices']
            if p['name'] not in best or per < best[p['name']][0]:
                best[p['name']] = (per, (c['PPG'], c['RED'], c['FINAL'], c['STAGES']))
    return best


# ---- correction fit: stage = c0 + a * gate delay + b * sum log2(fanout); period = max stage ----
def lstsq(X, y):
    n = len(X[0])
    A = [[sum(r[i] * r[j] for r in X) for j in range(n)] for i in range(n)]
    b = [sum(r[i] * yy for r, yy in zip(X, y)) for i in range(n)]
    for i in range(n):  # Gauss-Jordan
        p = max(range(i, n), key=lambda k: abs(A[k][i]))
        A[i], A[p], b[i], b[p] = A[p], A[i], b[p], b[i]
        for k in range(n):
            if k != i:
                f = A[k][i] / A[i][i]
                A[k] = [x - f * z for x, z in zip(A[k], A[i])]
                b[k] -= f * b[i]
    return [b[i] / A[i][i] for i in range(n)]


def feat(m, stage, use_fo):
    return [1.0, gates(m, stage)] + ([fo(stage)] if use_fo else [])


def pred(m, c, stages, use_fo):
    return max(sum(ci * xi for ci, xi in zip(c, feat(m, s, use_fo))) for s in stages)


def fit(m, rows, use_fo):
    """rows: (stages, truth). Iterate: pick the critical stage under c, refit."""
    c = [m.clk_to_q + m.setup + m.margin + m.wire, 1.0] + ([0.0] if use_fo else [])
    for _ in range(30):
        X = [feat(m, max(stgs, key=lambda s: sum(ci * xi for ci, xi in zip(c, feat(m, s, use_fo)))), use_fo)
             for stgs, _ in rows]
        # relative-error weighting: divide each row by its truth
        cn = lstsq([[xi / t for xi in x] for x, (_, t) in zip(X, rows)], [1.0] * len(rows))
        if max(abs(a - b) for a, b in zip(cn, c)) < 1e-3:
            break
        c = cn
    return c


def report(tag, est, tr):
    rho = spearman(est, tr)
    err = st.mean(abs(e - t) / t for e, t in zip(est, tr)) * 100
    n, conc = pairs(est, tr)
    return {'tag': tag, 'rho': round(rho, 3), 'mean_abs_err_pct': round(err, 1), 'pairs': n, 'concordant': round(conc, 3)}


def main():
    out = {}
    print('\n## mulN stage model vs F2 min period (144 configs)\n')
    print('| node | model | Spearman | mean abs err | concordant pairs (>1 %) |')
    print('|---|---|---|---|---|')
    for pdk, names in NODES.items():
        tr = truth(pdk)
        keys = sorted(tr)
        y = [tr[k][0] for k in keys]
        stg = {k: structure(*tr[k][1]) for k in keys}
        res = []
        for nm in names:
            m = DelayModel.load(nm)
            est = [max(stage_ps(m, s) for s in stg[k]) for k in keys]
            res.append(report(nm + ' raw', est, y))
        m = DelayModel.load(names[1])
        coefs = {}
        for use_fo, lab in ((False, 'scale'), (True, 'scale+fanout')):
            c = fit(m, [(stg[k], tr[k][0]) for k in keys], use_fo)
            coefs[lab] = c
            res.append(report(f'F2 {lab} fit (in-sample)', [pred(m, c, stg[k], use_fo) for k in keys], y))
            for gi, gname in ((0, 'PPG'), (1, 'RED'), (2, 'FINAL')):
                est = {}
                for g in sorted({tr[k][1][gi] for k in keys}):
                    cg = fit(m, [(stg[k], tr[k][0]) for k in keys if tr[k][1][gi] != g], use_fo)
                    for k in keys:
                        if tr[k][1][gi] == g:
                            est[k] = pred(m, cg, stg[k], use_fo)
                res.append(report(f'F2 {lab} fit (leave-one-{gname}-out)', [est[k] for k in keys], y))
        c = coefs['scale+fanout']
        ps = [spearman([pred(m, c, stg[k], True) for k in keys if tr[k][1][3] == s],
                       [tr[k][0] for k in keys if tr[k][1][3] == s]) for s in range(6)]
        for r in res:
            print(f"| {pdk} | {r['tag']} | {r['rho']} | {r['mean_abs_err_pct']} % | {r['concordant']} of {r['pairs']} |")
        print(f'\n{pdk} coef (c0 ps, a, b ps per fanout doubling): ' +
              '; '.join(f'{k} ' + ', '.join(f'{v:.2f}' for v in cv) for k, cv in coefs.items()) +
              f'; per-STAGES rho (scale+fanout) {min(ps):.2f}..{max(ps):.2f}\n')
        out[pdk] = {'results': res, 'coef': coefs, 'per_stages_rho_fit': ps,
                    'points': {k: {'f2': tr[k][0], 'cfg': tr[k][1], 'fit': pred(m, c, stg[k], True)}
                               for k in keys}}
    json.dump(out, open('explore/results/phase3/mulN_model.json', 'w'), indent=1)


if __name__ == '__main__':
    main()
