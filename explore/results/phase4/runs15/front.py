#!/usr/bin/env python3
"""15.6 area/T70 front after batch 15 (hand-written SVG; no matplotlib in the env).
Points are the cited results of phase4.md "## 14.4c", "## 15.0", "## 15.1", "## 15.5" (T70 = period_min x cyc_p70).
  python3 front.py [front.svg]"""
import sys

out_f = sys.argv[1] if len(sys.argv) > 1 else 'front.svg'
S = {  # series: (colour, marker, [(T70, area, label)])
    'batch 14 front': ('#9bb7d4', 'o', [(4.73, 20102, 'gr07eebe'), (4.37, 22958, 'gr9ee96b'), (3.93, 30726, 'gre07530')]),
    '15.0 front (gr9ee96b rescored)': ('#7f8c8d', 'o', [(3.995, 23010, '@3.4'), (3.877, 23066, '@3.3'), (3.77, 23162, 'fmax')]),
    'batch 15 loops (best per T*)': ('#1f5fa8', 'o', [(4.758, 16048, 'T*4.8'), (4.39, 18466, 'T*4.4'),
                                                       (3.94, 18704, 'T*4.0'), (3.894, 18745, 'T*3.94')]),
    'A2gr (hand)': ('#c0392b', 's', [(4.80, 19123, '@4.0'), (4.35, 19148, '@3.65'), (3.95, 19261, '@3.3'), (3.86, 19380, 'fmax')]),
    'fmax_sk (hand)': ('#e67e22', 's', [(5.00, 23978, ''), (4.62, 23983, ''), (4.34, 24012, ''), (3.99, 24087, 'fmax')]),
}

def front(ps):
    f, best = [], float('inf')
    for p in sorted(ps):
        if p[1] < best:
            f.append(p); best = p[1]
    return f

W, H, L, R, T, B = 760, 480, 70, 20, 30, 50
allp = [p for _, _, ps in S.values() for p in ps]
x0, x1 = 3.7, 5.1
y0, y1 = 15000, 31500
X = lambda t: L + (t - x0) / (x1 - x0) * (W - L - R)
Y = lambda a: H - B - (a - y0) / (y1 - y0) * (H - T - B)
s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" font-family="sans-serif" font-size="11">',
     f'<rect width="{W}" height="{H}" fill="white"/>',
     f'<text x="{W/2}" y="18" text-anchor="middle" font-size="13">G-form axi_dma, sky130hd: area vs T70 '
     f'after batch 15 (lower-left is better)</text>']
for i in range(8):
    t = x0 + i * (x1 - x0) / 7
    s.append(f'<line x1="{X(t):.1f}" y1="{H-B}" x2="{X(t):.1f}" y2="{T}" stroke="#eee"/>'
             f'<text x="{X(t):.1f}" y="{H-B+15}" text-anchor="middle">{t:.2f}</text>')
for i in range(7):
    a = y0 + i * (y1 - y0) / 6
    s.append(f'<line x1="{L}" y1="{Y(a):.1f}" x2="{W-R}" y2="{Y(a):.1f}" stroke="#eee"/>'
             f'<text x="{L-5}" y="{Y(a)+4:.1f}" text-anchor="end">{a/1000:.1f}k</text>')
s.append(f'<text x="{W/2}" y="{H-12}" text-anchor="middle">T70 = period_min x cyc_p70 (ns per item)</text>')
s.append(f'<text x="16" y="{H/2}" transform="rotate(-90 16 {H/2})" text-anchor="middle">area (um2, synth)</text>')
for k, (c, m, ps) in S.items():
    f = front(ps)
    d = ' '.join(f'{"M" if i == 0 else "L"}{X(t):.1f},{Y(a):.1f}' for i, (t, a, _) in enumerate(f))
    s.append(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="1.5"/>')
    for t, a, lab in ps:
        if m == 's':
            s.append(f'<rect x="{X(t)-4:.1f}" y="{Y(a)-4:.1f}" width="8" height="8" fill="{c}"/>')
        else:
            s.append(f'<circle cx="{X(t):.1f}" cy="{Y(a):.1f}" r="4" fill="{c}"/>')
        if lab:
            s.append(f'<text x="{X(t)+6:.1f}" y="{Y(a)-6:.1f}" fill="{c}">{lab}</text>')
for i, (k, (c, m, _)) in enumerate(S.items()):
    y = T + 12 + 16 * i
    s.append(f'<circle cx="{W-250}" cy="{y}" r="4" fill="{c}"/><text x="{W-242}" y="{y+4}">{k}</text>')
s.append('</svg>')
open(out_f, 'w').write('\n'.join(s))
for k, (_, _, ps) in S.items():
    print(k + ':', ', '.join(f'{a:.0f}@{t:.3f}' for t, a, _ in front(ps)))
print('wrote', out_f)
