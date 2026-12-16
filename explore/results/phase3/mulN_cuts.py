"""Phase 3.4a: model-chosen pipeline cuts for mulN W16.

For each of the 144 (PPG, RED, FINAL, STAGES) configs and each node, place
STAGES registers on the mulN.v level boundaries so the largest predicted stage
delay is smallest, using the 3.3b fitted stage model
(stage = c0 + a * gate delay + b * sum log2 fanout; coef from mulN_model.json).
Writes mulN_cuts.json (CUTA/CUTB per config and node, predicted period for the
model cuts and for the RTL's fixed weighted-depth rule). With --tb, runs the
mulN testbench (iverilog) on every distinct model-cut variant.

Run from the repo root: direnv exec . python3 explore/results/phase3/mulN_cuts.py [--tb]
"""
import json, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(__file__))
import mulN_model as mm
from zuspec.synth.proc.delay import DelayModel
from zuspec.synth.explore.space import set_top

D = 'examples/explore/rungs/designs/mulN'


def seg_cost(m, c, seg):
    return c[1] * mm.gates(m, [seg]) + c[2] * seg[1]


def best_cuts(m, c, segs, stages):
    """Min-max partition of segs (cut after seg k, k = 0..T) into stages+1 groups."""
    n = len(segs)                      # T + 2; last group must hold segs[n-1]
    pre = [0.0]
    for s in segs:
        pre.append(pre[-1] + seg_cost(m, c, s))
    INF = float('inf')
    # f[j][i]: best max for the first i segs in j groups (group ends at a boundary)
    f = [[INF] * (n + 1) for _ in range(stages + 2)]
    arg = [[-1] * (n + 1) for _ in range(stages + 2)]
    f[0][0] = 0.0
    for j in range(1, stages + 2):
        for i in range(j, n + 1):
            for k in range(j - 1, i):
                v = max(f[j - 1][k], c[0] + pre[i] - pre[k])
                if v < f[j][i] - 1e-9:
                    f[j][i], arg[j][i] = v, k
    cuts, i = [], n
    for j in range(stages + 1, 0, -1):
        k = arg[j][i]
        if k > 0:
            cuts.append(k - 1)         # group ends after seg k-1 = boundary k-1
        i = k
    return sorted(cuts), f[stages + 1][n]


def mask(cuts):
    a = sum(1 << b for b in cuts if b < 31)
    b = sum(1 << (x - 31) for x in cuts if x >= 31)
    return a, b


def fixed_cuts(cfg):
    segs = mm.structure(*cfg, segs_only=True)
    stg = mm.structure(*cfg)
    cuts, k = [], -1
    for s in stg[:-1]:
        k += len(s)
        cuts.append(k)
    return cuts


def tb(cfg, a, b):
    ppg, red, fin, s = cfg
    ch = {'WIDTH': 16, 'PPG': ppg, 'RED': red, 'FINAL': fin, 'STAGES': s, 'CUTA': a, 'CUTB': b}
    src = set_top(open(f'{D}/mulN.v').read(), 'mulN', 'mulN', ch)
    with tempfile.TemporaryDirectory() as t:
        open(f'{t}/mulN.v', 'w').write(src)
        r = subprocess.run(['iverilog', '-g2012', '-DDUT=mulN', f'-DP_STAGES={s}', '-o', f'{t}/sim',
                            f'{D}/tb/tb.v', f'{t}/mulN.v'], capture_output=True, text=True)
        if r.returncode:
            return 'ELAB ' + r.stderr[-300:]
        r = subprocess.run(['vvp', '-n', f'{t}/sim'], capture_output=True, text=True)
        ln = [x for x in r.stdout.splitlines() if x.startswith(('PASS', 'FAIL'))]
        return ln[-1] if ln else 'NOOUT ' + r.stdout[-200:]


def main():
    mj = json.load(open('explore/results/phase3/mulN_model.json'))
    cfgs = sorted({tuple(p['cfg']) for p in mj['sky130hd']['points'].values()})
    out = {}
    for pdk, names in mm.NODES.items():
        m = DelayModel.load(names[1])
        c = mj[pdk]['coef']['scale+fanout']
        rows = {}
        for cfg in cfgs:
            segs = mm.structure(*cfg, segs_only=True)
            cuts, per = best_cuts(m, c, segs, cfg[3])
            fx = fixed_cuts(cfg)
            assert abs(mm.pred(m, c, mm.structure(*cfg, cuts=cuts), True) - per) < 1e-6
            pf = mm.pred(m, c, mm.structure(*cfg), True)
            a, b = mask(cuts)
            rows['_'.join(map(str, cfg))] = {'cfg': list(cfg), 'T': len(segs) - 2, 'cuts': cuts,
                                             'CUTA': a, 'CUTB': b, 'pred_ps': round(per, 1),
                                             'fixed_cuts': fx, 'fixed_pred_ps': round(pf, 1)}
        out[pdk] = rows
        diff = [r for r in rows.values() if r['cuts'] != r['fixed_cuts']]
        gain = [1 - r['pred_ps'] / r['fixed_pred_ps'] for r in diff]
        print(f"{pdk}: {len(diff)} of {len(rows)} configs get different cuts; predicted period "
              f"gain mean {100 * sum(gain) / max(1, len(gain)):.1f} %, max {100 * max(gain, default=0):.1f} %")
    same = sum(out['sky130hd'][k]['cuts'] == out['asap7'][k]['cuts'] for k in out['sky130hd'])
    print(f'cuts identical across nodes: {same} of {len(cfgs)}')
    if '--tb' in sys.argv:
        todo = {}
        for pdk in out:
            for r in out[pdk].values():
                todo[(tuple(r['cfg']), r['CUTA'], r['CUTB'])] = 1
        bad = 0
        res = {}
        from concurrent.futures import ThreadPoolExecutor
        keys = sorted(todo)
        with ThreadPoolExecutor(8) as ex:
            msgs = list(ex.map(lambda t: tb(*t), keys))
        for (cfg, a, b), msg in zip(keys, msgs):
            res['_'.join(map(str, cfg)) + f'_{a}_{b}'] = msg
            if not msg.startswith('PASS'):
                bad += 1
                print('FAIL', cfg, a, b, msg)
        print(f'testbench: {len(todo) - bad} of {len(todo)} distinct model-cut variants PASS')
        out['tb'] = res
    json.dump(out, open('explore/results/phase3/mulN_cuts.json', 'w'), indent=1)


if __name__ == '__main__':
    main()
