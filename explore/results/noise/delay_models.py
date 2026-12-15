"""0.7: the two sky130hd delay models against measured F2/F3 min period.

Each design's critical register-to-register path is written by hand as a
chain of Term operators (op, x[, data width]); the model's path delay is
clk_to_q + sum(wire + op) + wire + setup (proc/delay.py module doc).
skid32's path starts at an input with set_input_delay 0.2*T, so there
T = (comb + setup) / 0.8 instead of clk_to_q + ... .
Run from the repo root: direnv exec . python3 explore/results/noise/delay_models.py
"""
import json, os, statistics as st
from zuspec.synth.proc.delay import DelayModel

D = 'explore/results/noise/'

def crc_fanin():
    # max XOR fan-in of one output bit of the 8-bit CRC-32 step over (state, data)
    sym = [{('c', i)} for i in range(32)]
    for i in range(8):
        fb = sym[0] ^ {('d', i)}
        sym = [sym[j + 1] if j < 31 else set() for j in range(32)]
        sym = [s ^ fb if (0xEDB88320 >> j) & 1 else s for j, s in enumerate(sym)]
    return max(len(s) for s in sym)

CRC_K = crc_fanin()
# design -> (path ops, note); x is the op's size, w the data width of an ite
PATHS = {
    'add32_ripple': ([('add', 32)], 'a 32-bit add'),
    'add32_ks': ([('add', 32)], 'a 32-bit add (model has no prefix adder)'),
    'mul16': ([('mul', 16)], '16x16 mul'),
    'crc32_8': ([('xor', CRC_K), ('ite', 3, 32)], f'xor fan-in {CRC_K}, 3:1 select (init/en/hold)'),
    'skid32': ([('or', 2), ('ite', 3, 32)], 'input m_ready -> or2 -> 3:1 select of m_data'),
    'gcd': ([('sub', 16), ('ite', 3, 16)], '16-bit sub -> 3:1 select into A'),
}
GCD_ALT = [('ult', 16), ('and', 2), ('ite', 3, 16)]   # a<b -> swap -> select

def path(m, ops, from_input=False):
    t = 0.0
    for o in ops:
        d, _ = m.op(o[0], o[1], o[2] if len(o) > 2 else None)
        t += m.wire + d
    t += m.wire + m.setup + m.margin
    return t / 0.8 if from_input else t + m.clk_to_q

def med(d, rung):
    f = D + f'{d}_sky130_k10.json'
    f3 = D + f'{d}_sky130_k10_f3e10.json'
    rows = None
    if rung == 'F3' and os.path.exists(f3):
        rows = [x for x in json.load(open(f3)) if x['rung'] == 'F3'][0]['rows']
    else:
        rows = [x for x in json.load(open(f)) if x['rung'] == rung][0]['rows']
    return st.median(r['min_period_ps'] for r in rows)

models = [DelayModel.load('sky130hd-tt'), DelayModel.load('sky130hd-tt-fwaxi')]
print(f'crc32_8 xor fan-in {CRC_K}')
print('| design | path | F2 ps | F3 ps | ' + ' | '.join(
    f'{m.name} ps | vs F2 | vs F3' for m in models) + ' |')
print('|---' * (4 + 3 * len(models)) + '|')
err = {m.name: {'F2': [], 'F3': []} for m in models}
for d, (ops, note) in PATHS.items():
    f2, f3 = med(d, 'F2'), med(d, 'F3')
    cells = []
    for m in models:
        p = path(m, ops, from_input=(d == 'skid32'))
        if d == 'gcd':
            p = max(p, path(m, GCD_ALT))
        e2, e3 = (p - f2) / f2 * 100, (p - f3) / f3 * 100
        if d != 'add32_ks':
            err[m.name]['F2'].append(abs(e2)); err[m.name]['F3'].append(abs(e3))
        cells.append(f'{p:.0f} | {e2:+.0f} % | {e3:+.0f} %')
    print(f'| {d} | {note} | {f2:.0f} | {f3:.0f} | ' + ' | '.join(cells) + ' |')
print()
for n, e in err.items():
    print(f'{n}: mean |err| vs F2 {st.mean(e["F2"]):.0f} %, vs F3 {st.mean(e["F3"]):.0f} % '
          f'(max {max(e["F2"]):.0f} / {max(e["F3"]):.0f} %), add32_ks excluded')
