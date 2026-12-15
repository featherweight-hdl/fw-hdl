"""1b.3: axireg constrained pick ADDR0/DATA0/B2 per period: F2 met/feasible,
F2 wns/area, F3 (k=5) met/wns/area when the pick was near-front."""
import glob, json, re
print('| node | period ps | F2 met/k | F2 wns ps | F2 area um2 | F3 met/k | F3 wns ps | F3 area um2 |')
print('|---|---|---|---|---|---|---|---|')
fs = []
for f in glob.glob('explore/results/sweep/axireg_*_at*_B2.json'):
    m = re.match(r'.*/axireg_(sky130hd|asap7)_at(\d+)_B2\.json$', f)
    fs.append((m[1], int(m[2]), f))
for pdk, per, f in sorted(fs):
    p = json.load(open(f))['points'][0]
    a, b = p.get('F2', {}), p.get('F3') or {}
    g = lambda d, k: '-' if d.get(k) is None else (f'{d[k]:.0f}' if isinstance(d[k], float) else str(d[k]))
    print(f"| {pdk} | {per} | {a.get('met')}/{a.get('k')} | {g(a,'wns')} | {g(a,'area')} | "
          + (f"{b.get('met')}/{b.get('k')} | {g(b,'wns')} | {g(b,'area')} |" if b else '- | - | - |'))
