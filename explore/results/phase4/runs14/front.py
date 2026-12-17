#!/usr/bin/env python3
"""14.4 area/T70 front: every gate-passing point in points.jsonl (T70 = period_min x cyc_p70, the loop's measure),
the automatic front (non-dominated), and the hand designs scored at matched targets (hand.txt rows:
`<name> <target> <period_min> <cyc_p70> <area>`).  Writes front.svg (no matplotlib in the env) and prints the front.
  python3 front.py [points.jsonl] [hand.txt] [front.svg]"""
import json, sys

pts_f = sys.argv[1] if len(sys.argv) > 1 else 'points.jsonl'
hand_f = sys.argv[2] if len(sys.argv) > 2 else 'hand.txt'
out_f = sys.argv[3] if len(sys.argv) > 3 else 'front.svg'

pts = {}
for l in open(pts_f):
    p = json.loads(l)
    if p.get('check') != 'pass' or not p.get('t70') or p['t70'] != p['t70']:
        continue
    pts.setdefault(p['tag'], (p['t70'], p['area'], p['tag']))
pts = list(pts.values())

def front(ps):
    f, best = [], float('inf')
    for t, a, tag in sorted(ps):
        if a < best:
            f.append((t, a, tag)); best = a
    return f

auto = front(pts)
hand = []
for l in open(hand_f):
    if l.strip() and not l.startswith('#'):
        n, tgt, pm, cyc, area = l.split()[:5]
        hand.append((n, float(tgt), float(pm) * float(cyc), float(area)))

print('automatic front (T70 = period_min x cyc_p70):')
for t, a, tag in auto:
    print(f'  {tag:20s} T70 {t:.3f} area {a:.0f}')
print('hand:')
for n, tgt, t, a in hand:
    print(f'  {n:8s} target {tgt:.2f} T70 {t:.3f} area {a:.0f}')

# --- SVG ---
W, H, L, R, T, B = 720, 460, 70, 20, 30, 50
xs = [p[0] for p in pts] + [h[2] for h in hand]
ys = [p[1] for p in pts] + [h[3] for h in hand]
x0, x1 = min(xs) - 0.1, min(max(xs), 7.0) + 0.1
y0, y1 = min(ys) * 0.95, max(ys) * 1.03
X = lambda t: L + (t - x0) / (x1 - x0) * (W - L - R)
Y = lambda a: H - B - (a - y0) / (y1 - y0) * (H - T - B)
s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" font-family="sans-serif" font-size="11">',
     f'<rect width="{W}" height="{H}" fill="white"/>',
     f'<text x="{W/2}" y="18" text-anchor="middle" font-size="13">G-form axi_dma, sky130hd: area vs T70 '
     f'(batch 14; lower-left is better)</text>']
for i in range(7):
    t = x0 + i * (x1 - x0) / 6; s.append(f'<line x1="{X(t)}" y1="{H-B}" x2="{X(t)}" y2="{T}" stroke="#eee"/>'
                                         f'<text x="{X(t)}" y="{H-B+15}" text-anchor="middle">{t:.2f}</text>')
    a = y0 + i * (y1 - y0) / 6; s.append(f'<line x1="{L}" y1="{Y(a)}" x2="{W-R}" y2="{Y(a)}" stroke="#eee"/>'
                                         f'<text x="{L-5}" y="{Y(a)+4}" text-anchor="end">{a/1000:.1f}k</text>')
s.append(f'<text x="{W/2}" y="{H-12}" text-anchor="middle">T70 = period_min x cyc_p70 (ns per item)</text>')
s.append(f'<text x="16" y="{H/2}" transform="rotate(-90 16 {H/2})" text-anchor="middle">area (um2, synth)</text>')
for t, a, _ in pts:
    if t <= x1:
        s.append(f'<circle cx="{X(t):.1f}" cy="{Y(a):.1f}" r="2.5" fill="#9bb7d4"/>')
d = ' '.join(f'{"M" if i == 0 else "L"}{X(t):.1f},{Y(a):.1f}' for i, (t, a, _) in enumerate(auto) if t <= x1)
s.append(f'<path d="{d}" fill="none" stroke="#1f5fa8" stroke-width="2"/>')
for t, a, tag in auto:
    if t <= x1:
        s.append(f'<circle cx="{X(t):.1f}" cy="{Y(a):.1f}" r="4" fill="#1f5fa8"/>')
col = {'A2gr': '#c0392b', 'fmax_sk': '#e67e22'}
for n, tgt, t, a in hand:
    c = col.get(n, '#555')
    s.append(f'<rect x="{X(t)-4:.1f}" y="{Y(a)-4:.1f}" width="8" height="8" fill="{c}"/>'
             f'<text x="{X(t)+6:.1f}" y="{Y(a)-6:.1f}" fill="{c}">{n} @{tgt:.2f}</text>')
s.append(f'<circle cx="{W-200}" cy="{T+12}" r="4" fill="#1f5fa8"/><text x="{W-192}" y="{T+16}">automatic front</text>')
s.append(f'<circle cx="{W-200}" cy="{T+28}" r="2.5" fill="#9bb7d4"/><text x="{W-192}" y="{T+32}">evaluated points</text>')
s.append(f'<rect x="{W-204}" y="{T+40}" width="8" height="8" fill="#c0392b"/><text x="{W-192}" y="{T+48}">hand RTL</text>')
s.append('</svg>')
open(out_f, 'w').write('\n'.join(s))
print('wrote', out_f)
