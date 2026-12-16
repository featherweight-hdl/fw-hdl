"""Phase 4.1a: macN stage model with the accumulate add counted.

Reuses the 3.3b mulN stage model (explore/results/phase3/mulN_model.py,
coef 'scale+fanout' from mulN_model.json) at W32, and replaces the
'out' tail segment (one xor before the output register) with the operator
after the pipelined block: for FOLD > 1 the chunk shift (log2 FOLD mux
levels), then the 2W-bit accumulate add (G/P, log2(2W) prefix levels, sum xor).
Guess: for FOLD > 1 synthesis trims the zero rows of b, so only nlev(C)
CSA levels do work; the rest are modelled as wires (cuts there still cost
registers but no delay).

Prints predicted vs achieved period for the phase-3 macN runs (fixed cut
rule), old tail vs new tail, and model cuts (with the new tail) per FOLD x STAGES.
Writes macN_model.json. Run from repo root:
  direnv exec . python3 explore/results/phase4/macN_model.py
"""
import itertools, json, math, os, statistics as st, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'phase3'))
import mulN_model as mm
import mulN_cuts as mc
from zuspec.synth.proc.delay import DelayModel

W = 32
mm.W, mm.PW = W, 2 * W
CFG = ('and', 'wallace', 'ks')
PER = {'sky130hd': [4000, 6300, 10000], 'asap7': [500, 800, 1250]}
NODEF2 = {'sky130hd': 'sky130hd-tt-f2', 'asap7': 'asap7-tt-f2'}

_go = mm.gate_ops


def gate_ops(seg):
    k = seg[0] if isinstance(seg, tuple) else seg
    if k == 'wire':
        return []
    if k == 'acc':
        return []
    if k == 'mux':
        return [('and', 2), ('or', 2)]
    return _go(seg)


mm.gate_ops = gate_ops


def nlev(n):
    nl = 0
    while n > 2:
        n -= mm.ng(1, n)
        nl += 1
    return nl


def segs(fold, stages, tail):
    s = list(mm.structure(*CFG, stages, segs_only=True))
    if fold > 1:                       # trimmed CSA levels -> wires (guess)
        nl, act = nlev(W), nlev(W // fold)
        for i in range(1 + act, 1 + nl):
            s[i] = ('wire', 0.0)
    if tail:
        lg = math.ceil(math.log2(2 * W))
        # tail = chunk shift + the 2W-bit accumulate add, taken whole from the
        # F2 operator model (it is a yosys $add, not gates we wrote)
        s = s[:-1] + [('mux', 1.0)] * int(math.log2(fold)) + [('acc', 0.0)]
    return s


def pred(m, c, stages):
    """Stage model (c0 + a * gates + b * fanout); a stage holding the accumulate
    adds the F2-measured add(2W) delay unscaled."""
    add = m.op('add', 2 * W, None)[0]
    return max(sum(ci * xi for ci, xi in zip(c, mm.feat(m, st_, True))) +
               (add if any(x[0] == 'acc' for x in st_) else 0.0) for st_ in stages)


def group(s, cuts):
    stg, cur = [], []
    for k, x in enumerate(s):
        cur.append(x)
        if k in cuts:
            stg.append(cur)
            cur = []
    stg.append(cur)
    return stg


def fixed(fold, stages):
    return sorted(mc.fixed_cuts(CFG + (stages,)))


def achieved(pdk):
    best = {}
    for P in PER[pdk]:
        f = f'explore/results/sweep/macN3_{pdk}_at{P}.json'
        for p in json.load(open(f))['points']:
            ok = [r for r in p['F2_rows'] if r['status'] == 'ok']
            if not ok:
                continue
            per = P - st.median(r['wns_ps'] for r in ok)
            k = (p['choices']['FOLD'], p['choices']['STAGES'])
            if k not in best or per < best[k][0]:
                best[k] = (per, st.median(r['area_um2'] for r in ok))
    return best


def main():
    coef = json.load(open('explore/results/phase3/mulN_model.json'))
    out = {}
    for pdk in PER:
        m = DelayModel.load(NODEF2[pdk])
        c = coef[pdk]['coef']['scale+fanout']
        ach = achieved(pdk)
        rows, eo, en = [], [], []
        print(f'\n## {pdk}: macN period, achieved vs predicted (fixed cuts), model cuts with tail')
        print('| FOLD | S | achieved ps | pred old tail | pred new tail | model cuts (new tail) | pred |')
        print('|---|---|---|---|---|---|---|')
        for fold in (1, 2, 4):
            for S in range(6):
                fc = fixed(fold, S)
                po = pred(m, c, group(segs(fold, S, False), fc))
                sn = segs(fold, S, True)
                pn = pred(m, c, group(sn, fc))
                # model cuts: boundaries 0..T only (the tail is not cuttable in the RTL;
                # a cut at T = register after the core's final adder)
                T = len(mm.structure(*CFG, S, segs_only=True)) - 2
                best, bp = None, float('inf')
                for cuts in itertools.combinations(range(T + 1), S):
                    v = pred(m, c, group(sn, set(cuts)))
                    if v < bp - 1e-9:
                        best, bp = list(cuts), v
                a = ach.get((fold, S), (float('nan'), 0))[0]
                if a == a:
                    eo.append(abs(po - a) / a)
                    en.append(abs(pn - a) / a)
                print(f'| {fold} | {S} | {a:.0f} | {po:.0f} | {pn:.0f} | {best} | {bp:.0f} |')
                rows.append({'FOLD': fold, 'STAGES': S, 'achieved_ps': a, 'pred_old': po, 'pred_new': pn,
                             'fixed_cuts': fc, 'model_cuts': best, 'pred_model': bp,
                             'CUTA_CUTB': mc.mask(best)})
        print(f'mean abs err: old tail {st.mean(eo)*100:.1f} %, new tail {st.mean(en)*100:.1f} %')
        out[pdk] = {'rows': rows, 'err_old_pct': st.mean(eo) * 100, 'err_new_pct': st.mean(en) * 100}
    json.dump(out, open('explore/results/phase4/macN_model.json', 'w'), indent=1)


if __name__ == '__main__':
    main()
