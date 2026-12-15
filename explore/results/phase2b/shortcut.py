#!/usr/bin/env python3
"""2b.3: does the shortcut (one F2 synthesis per config, then a period
check) pick the same mulN as the honest at-period sweep?

Shortcut at period P, from a reference sweep at Pref (default: the loosest
period of the node): use seed 0 of each config at Pref; the config meets P
if Pref - wns0 <= P (estimated min period); its area is the Pref area. Pick the
least such area. Compare with the honest pick at P (ground truth, seeds
0..2 at P): same config, inside the honest noise band, or a miss (and how
much more area the shortcut's pick costs when measured honestly at P).

Run from the repo root:  python3 explore/results/phase2b/shortcut.py [--ref tightest|loosest]
"""
import glob, json, re, sys

ref_mode = sys.argv[sys.argv.index('--ref') + 1] if '--ref' in sys.argv else 'loosest'
gt = {c['id']: c for c in json.load(open('explore/results/phase2/ground_truth.json'))['cases']}


def lat_ok(pdk, name, P):
    lim = 16000 if pdk == 'sky130hd' else 2500
    d = json.load(open(f'examples/explore/rungs/designs/{name}/variant.json'))['derived']
    return d['latency_cycles'] * P <= lim


print(f'| node | P ps | objective | honest pick (area) | shortcut pick (area at P) | verdict |')
print('|---|---|---|---|---|---|')
for pdk in ('sky130hd', 'asap7'):
    sw = {}
    for f in glob.glob(f'explore/results/sweep/mulN2b_{pdk}_at*.json'):
        sw[int(re.search(r'_at(\d+)\.json$', f)[1])] = json.load(open(f))
    if not sw:
        continue
    for P in sorted(sw):
        refs = [Q for Q in sorted(sw) if Q != P] or [P]
        Pref = max(refs) if ref_mode == 'loosest' else min(refs)
        rows = {p['name']: (p['choices'], [r for r in p['F2_rows'] if r.get('seed') == 0][0])
                for p in sw[Pref]['points']}
        for on in ('area', 'lat<=16ns' if pdk == 'sky130hd' else 'lat<=2.5ns'):
            c = gt.get(f'mulN2b/{pdk}/WIDTH=16/{P}/{on}/F2')
            if c is None:
                continue
            ok = {n: r['area_um2'] for n, (ch, r) in rows.items()
                  if r.get('status') == 'ok' and Pref - r['wns_ps'] <= P
                  and (on == 'area' or lat_ok(pdk, n, P))}
            sc = min(ok, key=lambda n: (ok[n], n)) if ok else None
            hb = c['best']
            if sc is None and hb is None:
                v = 'both none'
            elif sc is None:
                v = 'shortcut finds none'
            elif sc == hb:
                v = 'same'
            elif sc in c['hits']:
                v = 'in band'
            else:
                hv = c['variants'][sc]
                v = ('MISS: infeasible at P' if not hv['feasible'] else
                     'MISS: +%.1f %% area' % (100 * (hv['area'] / c['best_area'] - 1)) if hb else 'MISS')
            fmt = lambda n, a: f'{n[6:]} ({a:.0f})' if n else '-'
            print(f'| {pdk} | {P} | {on} | {fmt(hb, c["best_area"] or 0)} | '
                  f'{fmt(sc, (c["variants"][sc]["area"] or 0) if sc else 0)} ref {Pref} | {v} |')
