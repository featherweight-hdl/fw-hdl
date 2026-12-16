"""Phase 3.4c: design mulNc = mulN W16 with the cut mask as options.

Creates examples/explore/rungs/designs/mulNc/ from designs/mulN/ (top module
renamed mulN -> mulNc, mulN_core unchanged; tb and SDC copied) and writes its
space.json: PPG, RED, FINAL, STAGES, WIDTH [16], CUTA, CUTB. `legal` admits
the fixed rule (CUTA = -1, CUTB = 0) for every config, and the model cuts of
mulN_cuts.json (either node) where they differ from the fixed rule. The
derived `cut_rule` is 'fixed' or 'model'. mulN's own space (and its DB rows)
is unchanged. 3.5 picks the model point per node from mulN_cuts.json.

Run from the repo root: python3 explore/results/phase3/mulNc_make.py
"""
import json, os, re, shutil

R = 'examples/explore/rungs/designs'
SRC, DST = os.path.join(R, 'mulN'), os.path.join(R, 'mulNc')
cuts = json.load(open('explore/results/phase3/mulN_cuts.json'))

os.makedirs(DST, exist_ok=True)
v = open(os.path.join(SRC, 'mulN.v')).read()
v = v.replace('module mulN #(', 'module mulNc #(', 1)
assert 'module mulNc #(' in v
open(os.path.join(DST, 'mulNc.v'), 'w').write(
    '// Phase 3.4c copy of ../mulN/mulN.v (top renamed); made by\n'
    '// explore/results/phase3/mulNc_make.py. Edit mulN.v, then rerun it.\n' + v)
sdc = open(os.path.join(SRC, 'constraint.sdc')).read()
open(os.path.join(DST, 'constraint.sdc'), 'w').write(re.sub(r'\bmulN\b', 'mulNc', sdc))
if os.path.isdir(os.path.join(DST, 'tb')):
    shutil.rmtree(os.path.join(DST, 'tb'))
shutil.copytree(os.path.join(SRC, 'tb'), os.path.join(DST, 'tb'))

sp = json.load(open(os.path.join(SRC, 'space.json')))
sp['params']['WIDTH']['domain'] = [16]
pts = set()
for node in ('sky130hd', 'asap7'):
    for r in cuts[node].values():
        ppg, red, fin, st = r['cfg']
        pts.add((ppg, red, fin, st, -1, 0))
        if r['cuts'] != r['fixed_cuts']:
            pts.add((ppg, red, fin, st, r['CUTA'], r['CUTB']))
pts = sorted(pts)
sp['params']['CUTA'] = {'domain': sorted({p[4] for p in pts}), 'kind': 'implementation',
                        'latency': False}
sp['params']['CUTB'] = {'domain': sorted({p[5] for p in pts}), 'kind': 'implementation',
                        'latency': False}
sp['legal'] = ['(PPG, RED, FINAL, STAGES, CUTA, CUTB) in {%s}' %
               ', '.join(repr(p) for p in pts)]
sp['derived']['cut_rule'] = "'fixed' if CUTA < 0 else 'model'"
json.dump(sp, open(os.path.join(DST, 'space.json'), 'w'), indent=1)
print('%d legal points (%d model)' % (len(pts), sum(p[4] >= 0 for p in pts)))
