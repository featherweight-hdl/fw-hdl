import json,collections,sys
d=json.load(open('explore/results/phase1/picks.json'))
T=['area','balanced','freq']
def ok(e,c): return c==e['best'] or c in e.get('ties',[])
by=collections.defaultdict(dict)
for e in d:
    g=json.dumps(e['group'],sort_keys=True)
    by[(e['design'],g)][e['pdk']]=e
for (des,g),m in (sorted(by.items()) if '--period' not in sys.argv else []):
    for pdk,e in sorted(m.items()):
        # target change: best for target a not best/tie for b
        tc=[]
        for a in T:
            for b in T:
                if a!=b and not ok(e[b],e[a]['best']): tc.append(f"{a}->{b}")
        picks=' / '.join(f"{e[t]['best']}{'(+'+str(len(e[t]['ties']))+')' if e[t]['ties'] else ''}" for t in T)
        print(f"T {des} {g} {pdk} n={e['n']} nF3={e['n_F3']} band={e['band_F3_pct']} | {picks} | change:{'yes' if tc else 'no'} {tc[:2]}")
    if len(m)==2:
        a,b=m['sky130hd'],m['asap7']
        nc=[t for t in T if not (ok(a[t],b[t]['best']) or ok(b[t],a[t]['best']))]
        print(f"N {des} {g} node-change: {nc}")

# ---- 1b.4: does the "meet period, then least area" pick change with period?
# python3 explore/results/phase1/verdict.py --period   (reads *_at<P>.json, not _B2)
import sys, glob, re
def period_verdict():
    D = collections.defaultdict(dict)   # (design,pdk,group) -> P -> [points]
    for f in sorted(glob.glob('explore/results/sweep/*_at*.json')):
        m = re.match(r'.*/(\w+?)_(sky130hd|asap7)_at(\d+)\.json$', f)
        if not m: continue
        d = json.load(open(f))
        for p in d['points']:
            g = p['group']
            if m[1] == 'axififo':   # DEPTH is a capacity requirement: group by it
                g = json.dumps({'DEPTH': p['choices']['DEPTH']})
                p = dict(p, group=g)
            D[(m[1], m[2], g)].setdefault(int(m[3]), []).append(p)
    capc = {}
    def cap(p):   # derived capability of the variant (1b.1)
        n = p['name']
        if n not in capc:
            capc[n] = json.load(open(f'examples/explore/rungs/designs/{n}/variant.json')).get('derived', {})
        return capc[n]
    # objectives besides "meet P, least area": 1b.2 targets restated per period
    bw = lambda lo: (lambda c, P: c['bits_per_cycle'] * 1000 / P >= lo)   # bits/ns
    lat = lambda hi: (lambda c, P: c['latency_cycles'] * P <= hi)          # ps
    OBJ = {('axireg', n): [('tp>=1', lambda c, P: c['throughput'] >= 1)] for n in ('sky130hd', 'asap7')}
    OBJ.update({('axififo', n): [('no AW/AR wait', lambda c, P: c['aw_wait_beats_max'] == 0 and c['ar_wait_beats_max'] == 0)] for n in ('sky130hd', 'asap7')})
    OBJ[('crcN', 'sky130hd')] = [('bw>=2b/ns', bw(2)), ('bw>=8b/ns', bw(8))]
    OBJ[('crcN', 'asap7')] = [('bw>=10b/ns', bw(10)), ('bw>=50b/ns', bw(50))]
    OBJ[('mulN', 'sky130hd')] = [('lat<=16ns', lat(16000))]
    OBJ[('mulN', 'asap7')] = [('lat<=2.5ns', lat(2500))]
    def lab(p):
        g = json.loads(p['group'])
        return ','.join(f'{k}={v}' for k, v in sorted(p['choices'].items()) if k not in g) or '-'
    def pick(pts, F, flt=lambda p: True, band=1.0):
        ok = [p for p in pts if p.get(F, {}).get('feasible') and flt(p)]
        if not ok: return None, set()
        a0 = min(p[F]['area'] for p in ok)
        best = min(ok, key=lambda p: p[F]['area'])
        return lab(best), {lab(p) for p in ok if p[F]['area'] <= a0 * (1 + band / 100)}
    print('| design | node | group | objective | F | pick per period, tight -> loose (ties) | differs | reranks |')
    print('|---|---|---|---|---|---|---|---|')
    summ = collections.Counter()
    for (des, pdk, g), byP in sorted(D.items()):
      for on, ob in [('area', None)] + OBJ.get((des, pdk), []):
        for F in ('F3', 'F2'):
            fl = (lambda P: (lambda p: True)) if ob is None else (lambda P, ob=ob: (lambda p: ob(cap(p), P)))
            seq = [(P,) + pick(byP[P], F, fl(P)) for P in sorted(byP)]
            # change: best at P1 is evaluated-feasible at P2 but not best/tie there
            ch = []
            for P1, b1, _ in seq:
                for P2, b2, t2 in seq:
                    if b1 and b2 and P1 != P2 and b1 not in t2:
                        feas2 = {lab(p) for p in byP[P2] if p.get(F, {}).get('feasible') and fl(P2)(p)}
                        if b1 in feas2: ch.append((P1, P2))
            # differs: two periods whose picks do not tie each other
            df = any(b1 and b2 and b1 not in t2 and b2 not in t1
                     for P1, b1, t1 in seq for P2, b2, t2 in seq)
            cells = ' ; '.join(f'{P}: ' + (f'{b}' + (f' (+{len(t)-1})' if len(t) > 1 else '') if b else 'none')
                               for P, b, t in seq)
            gg = ','.join(f'{k}={v}' for k, v in json.loads(g).items()) or '-'
            print(f'| {des} | {pdk} | {gg} | {on} | {F} | {cells} | {"yes" if df else "no"} | {"yes" if ch else "no"} |')
            summ[(des, pdk, on, F, 'differs', df)] += 1
            summ[(des, pdk, on, F, 'reranks', bool(ch))] += 1
    print()
    print('Groups (of n) whose pick differs across periods / whose earlier pick, still feasible, is beaten')
    print()
    print('| design | node | objective | F | n | differs | reranks |')
    print('|---|---|---|---|---|---|---|')
    for k in sorted({k[:4] for k in summ}):
        n = summ[k + ('differs', True)] + summ[k + ('differs', False)]
        print(f'| {k[0]} | {k[1]} | {k[2]} | {k[3]} | {n} | {summ[k + ("differs", True)]} | {summ[k + ("reranks", True)]} |')
if __name__ == '__main__' and '--period' in sys.argv:
    period_verdict()
