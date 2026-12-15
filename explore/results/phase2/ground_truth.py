#!/usr/bin/env python3
"""Phase 2.2: ground truth for the replay harness.

One case per (design, node, group, period, objective, F) from the
at-period sweeps (same cases as `verdict.py --period`). Each case holds the
exhaustive pick (least area among feasible, admissible variants), the
noise band (band_F<n>_pct.area from the sweep JSON, at least 1 %), the
variants inside the band (any of them counts as a hit), and every variant's
replay record so a search can be scored without re-reading sweeps.

Run from the repo root:
  python3 explore/results/phase2/ground_truth.py [-o explore/results/phase2/ground_truth.json]
"""
import collections, glob, json, re, sys

sys.path.insert(0, 'explore/results/phase1')


BASE = {'mulN2b': 'mulN'}   # sweep-file tag -> design name


def objectives():
    bw = lambda lo: (lambda c, P: c['bits_per_cycle'] * 1000 / P >= lo)   # bits/ns
    lat = lambda hi: (lambda c, P: c['latency_cycles'] * P <= hi)          # ps
    O = {}
    for n in ('sky130hd', 'asap7'):
        O[('axireg', n)] = [('tp>=1', lambda c, P: c['throughput'] >= 1)]
        O[('axififo', n)] = [('no AW/AR wait', lambda c, P: c['aw_wait_beats_max'] == 0
                              and c['ar_wait_beats_max'] == 0)]
    O[('crcN', 'sky130hd')] = [('bw>=2b/ns', bw(2)), ('bw>=8b/ns', bw(8))]
    O[('crcN', 'asap7')] = [('bw>=10b/ns', bw(10)), ('bw>=50b/ns', bw(50))]
    O[('mulN', 'sky130hd')] = [('lat<=16ns', lat(16000))]
    O[('mulN', 'asap7')] = [('lat<=2.5ns', lat(2500))]
    return O


def main(argv):
    out = argv[argv.index('-o') + 1] if '-o' in argv else 'explore/results/phase2/ground_truth.json'
    S = collections.defaultdict(dict)   # (design,pdk,group) -> P -> (sweep json, [points])
    files = {}
    for f in sorted(glob.glob('explore/results/sweep/*_at*.json')):
        m = re.match(r'.*/(\w+?)_(sky130hd|asap7)_at(\d+)\.json$', f)
        if not m:
            continue
        d = json.load(open(f))
        files[f] = {'flow_note': 'post-fix' if m[1] in ('addN', 'mulN', 'mulN2b') else 'pre-fix (ABC -D not applied)'}
        by = collections.defaultdict(list)
        for p in d['points']:
            g = p['group']
            if m[1] == 'axififo':
                g = json.dumps({'DEPTH': p['choices']['DEPTH']})
            by[g].append(p)
        for g, pts in by.items():
            S[(m[1], m[2], g)][int(m[3])] = (f, d, pts)
    vj = {}

    def _v(n):
        if n not in vj:
            vj[n] = json.load(open(f'examples/explore/rungs/designs/{n}/variant.json'))
        return vj[n]
    cap = lambda n: _v(n).get('derived', {})
    choices = lambda n: _v(n).get('choices', {})

    O = objectives()
    cases = []
    for (tag, pdk, g), byP in sorted(S.items()):
        grp = json.loads(g)
        des = BASE.get(tag, tag)   # mulN2b sweeps: 144-config mulN (2b.3), design mulN
        for P, (f, d, pts) in sorted(byP.items()):
            skipped = [s['name'] for s in d.get('skipped', [])]
            for on, ob in [('area', None)] + O.get((des, pdk), []):
                for F in ('F2', 'F3'):
                    if not any(p.get(F) for p in pts):
                        continue
                    bandd = d.get(f'band_{F}_pct') or {}
                    band = max(1.0, float(bandd.get('area') or 0.0))
                    var = {}
                    for p in pts:
                        r = p.get(F) or {}
                        adm = True if ob is None else bool(ob(cap(p['name']), P))
                        var[p['name']] = {'choices': p['choices'], 'feasible': bool(r.get('feasible')),
                                          'area': r.get('area'), 'admissible': adm}
                    for n in skipped:
                        ch = choices(n)
                        if all(ch.get(k) == v for k, v in grp.items()) and n not in var:
                            var[n] = {'choices': ch, 'feasible': False, 'area': None,
                                      'admissible': True if ob is None else bool(ob(cap(n), P)),
                                      'skipped': True}
                    ok = {n: v for n, v in var.items() if v['feasible'] and v['admissible']}
                    if ok:
                        a0 = min(v['area'] for v in ok.values())
                        best = min(ok, key=lambda n: (ok[n]['area'], n))
                        hits = sorted(n for n, v in ok.items() if v['area'] <= a0 * (1 + band / 100))
                    else:
                        a0, best, hits = None, None, []
                    params = sorted({k for p in pts for k in p['choices'] if k not in grp})
                    cases.append({
                        'id': f'{tag}/{pdk}/{",".join(f"{k}={v}" for k, v in grp.items()) or "-"}/{P}/{on}/{F}',
                        'design': des, 'space_tag': tag, 'pdk': pdk, 'group': grp, 'period_ps': P,
                        'objective': on, 'F': F, 'band_pct': band, 'sweep': f,
                        'flow': files[f]['flow_note'], 'params': params,
                        'space': len(var), 'evaluated': len(pts), 'best': best, 'best_area': a0, 'hits': hits,
                        'variants': var})
    json.dump({'source': 'explore/results/phase2/ground_truth.py', 'cases': cases},
              open(out, 'w'), indent=1, sort_keys=True)
    cnt = collections.Counter((c['space_tag'], c['pdk'], c['objective'], c['F']) for c in cases)
    print(f'{len(cases)} cases -> {out}')
    print('| design | node | objective | F | cases | with a feasible pick | median hits | space |')
    print('|---|---|---|---|---|---|---|---|')
    for k in sorted(cnt):
        cs = [c for c in cases if (c['space_tag'], c['pdk'], c['objective'], c['F']) == k]
        h = sorted(len(c['hits']) for c in cs if c['best'])
        print(f'| {k[0]} | {k[1]} | {k[2]} | {k[3]} | {cnt[k]} | {len(h)} | {h[len(h)//2] if h else "-"} | {min(c['space'] for c in cs)}-{max(c['space'] for c in cs)} |')




if __name__ == '__main__':
    main(sys.argv)
