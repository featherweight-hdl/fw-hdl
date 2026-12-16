"""3.3 part 1: model path delay vs F2 min period, phase-0 designs, old vs F2 models.

Paths are the hand-written critical chains of explore/results/noise/delay_models.py
(0.7); F2 truth is a fresh k=3 noise run after the ABC delay-target fix:
explore/results/phase3/stage/fixed_{sky130,asap7}_k3.json.
Run from the repo root: direnv exec . python3 explore/results/phase3/stage_check.py
"""
import json, statistics as st
from zuspec.synth.proc.delay import DelayModel

D = 'explore/results/phase3/stage/'
CRC_K = 14  # crc_fanin() of delay_models.py (8-bit CRC-32 step), checked
PATHS = {
    'add32_ripple': [('add', 32)],
    'add32_ks': [('add', 32)],
    'mul16': [('mul', 16)],
    'crc32_8': [('xor', CRC_K), ('ite', 3, 32)],
    'skid32': [('or', 2), ('ite', 3, 32)],
    'gcd': [('sub', 16), ('ite', 3, 16)],
}
GCD_ALT = [('ult', 16), ('and', 2), ('ite', 3, 16)]
NODES = {'sky130': ('sky130hd-tt', 'sky130hd-tt-f2'), 'asap7': ('asap7-tt', 'asap7-tt-f2')}


def path(m, ops, from_input=False):
    t = 0.0
    for o in ops:
        d, _ = m.op(o[0], o[1], o[2] if len(o) > 2 else None)
        t += m.wire + d
    t += m.wire + m.setup + m.margin
    return t / 0.8 if from_input else t + m.clk_to_q


def truth(node):
    rows = json.load(open(D + f'fixed_{node}_k3.json'))
    return {x['design']: st.median(r['min_period_ps'] for r in x['rows'])
            for x in rows if x['rung'] == 'F2'}


def main():
    out = {}
    for node, names in NODES.items():
        f2 = truth(node)
        models = [DelayModel.load(n) for n in names]
        print(f'\n### {node}\n')
        print('| design | F2 ps | ' + ' | '.join(f'{m.name} ps | err' for m in models) + ' |')
        print('|---' * (2 + 2 * len(models)) + '|')
        errs = {m.name: [] for m in models}
        for d, ops in PATHS.items():
            cells = []
            for m in models:
                p = path(m, ops, from_input=(d == 'skid32'))
                if d == 'gcd':
                    p = max(p, path(m, GCD_ALT))
                e = (p - f2[d]) / f2[d] * 100
                errs[m.name].append(abs(e))
                out.setdefault(node, {}).setdefault(d, {'f2': f2[d]})[m.name] = round(p)
                cells.append(f'{p:.0f} | {e:+.0f} %')
            print(f'| {d} | {f2[d]:.0f} | ' + ' | '.join(cells) + ' |')
        for n, e in errs.items():
            print(f'\n{n}: mean |err| {st.mean(e):.0f} %, max {max(e):.0f} %')
    json.dump(out, open(D + 'fixed_check.json', 'w'), indent=1)


if __name__ == '__main__':
    main()
