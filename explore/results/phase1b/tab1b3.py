"""1b.3 period-sweep summary: per design/node, per period: evaluated, skipped,
feasible, timeouts, F3 points, tool time (sum of row runtimes, incl. cached)."""
import glob, json, re, sys, collections
rows = collections.defaultdict(list)
for f in sorted(glob.glob('explore/results/sweep/*_at*.json')):
    m = re.match(r'.*/(\w+?)_(sky130hd|asap7)_at(\d+)(_B2)?\.json$', f)
    if not m: continue
    d = json.load(open(f)); key = (m[1] + (m[4] or ''), m[2])
    pts = d['points']
    rt = sum(r.get('runtime_s') or 0 for p in pts for k in ('F2_rows', 'F3_rows') for r in p.get(k, []))
    rows[key].append((int(m[3]), d['evaluated'], len(d['skipped']),
        sum(1 for p in pts if p.get('F2', {}).get('feasible')),
        sum(p.get('F2', {}).get('timeouts', 0) for p in pts),
        sum(1 for p in pts if p.get('F3')), rt / 60))
print('| design | node | period ps | evaluated | skipped | feasible | timeouts | F3 pts | tool min |')
print('|---|---|---|---|---|---|---|---|---|')
for (d, pdk), rs in sorted(rows.items()):
    for r in sorted(rs):
        print(f'| {d} | {pdk} | ' + ' | '.join(f'{x:.0f}' if isinstance(x, float) else str(x) for x in r) + ' |')
    t = [sum(r[i] for r in rs) for i in range(1, 7)]
    print(f'| **{d}** | **{pdk}** | all ({len(rs)}) | ' + ' | '.join(f'{x:.0f}' for x in t) + ' |')
