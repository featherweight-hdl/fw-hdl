"""11.0: summarize seeds_axi.sh runs -> seeds_axi.json + table. Usage: seeds_sum.py <seeds dir> <out json>"""
import json, re, sys, os, glob, statistics as st
D, OUT = sys.argv[1], sys.argv[2]; rows = []
for l in open(os.path.join(D, 'rows.txt')):
    d, ns, rep, _, pm, _, _ = l.split()
    t = open(os.path.join(D, f'{d}_{ns}_{rep}', 'buf.log')).read()
    a = float(re.search(r'Design area ([0-9.]+)', t).group(1))
    rows.append(dict(design=d, target=float(ns), rep=rep, period=float(pm), area=a))
json.dump(rows, open(OUT, 'w'), indent=0)
print('| design | @4.0 period/area | 3.8-4.2: period med [min,max] | area med [min,max] | best period (target) | 3.0-5.0 area [min,max] |')
print('|---|---|---|---|---|---|')
for d in dict.fromkeys(r['design'] for r in rows):
    R = [r for r in rows if r['design'] == d]; a4 = [r for r in R if r['target'] == 4.0]
    W = [r for r in R if 3.75 <= r['target'] <= 4.25 and r['rep'] == 'a']
    p = [r['period'] for r in W]; a = [r['area'] for r in W]; b = min(R, key=lambda r: r['period'])
    rep = 'same' if len({(r['period'], r['area']) for r in a4}) == 1 else 'DIFF'
    print(f"| {d} | {a4[0]['period']:.2f}/{a4[0]['area']:.0f} ({rep}) | {st.median(p):.2f} [{min(p):.2f},{max(p):.2f}] | "
          f"{st.median(a):.0f} [{min(a):.0f},{max(a):.0f}] | {b['period']:.2f} ({b['target']}) | "
          f"[{min(r['area'] for r in R):.0f},{max(r['area'] for r in R):.0f}] |")
