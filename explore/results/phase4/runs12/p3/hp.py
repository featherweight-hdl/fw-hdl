"""12.3: worst paths of a hand axi_dma STA run, named via ff_map.txt; usage hp.py <sta dir> [n]"""
import sys, re
D = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 12
fm = {}
for l in open(D + "/ff_map.txt"):
    p = l.split()
    if len(p) >= 2: fm[p[0]] = p[1]
txt = open(D + "/buf_sta.txt").read()
seen = {}; 
for blk in txt.split("Startpoint: ")[1:]:
    s = blk.split()[0]; e = re.search(r"Endpoint: (\S+)", blk).group(1)
    m = re.search(r"(-?[\d.]+)\s+slack", blk); a = re.search(r"([\d.]+)\s+data arrival time", blk)
    if not m or not a: continue
    stages = re.findall(r"^\s+(?:(\d+)\s+)?[\d.]+\s+[\d.]+\s+[v^]\s+(\S+)\s+\((\S+)\)", blk, re.M)
    fo = max([int(x[0]) for x in stages if x[0]] or [0])
    k = (fm.get(s, s), fm.get(e, e))
    sl = float(m.group(1))
    if k not in seen or sl < seen[k][0]:
        seen[k] = (sl, float(a.group(1)), len(stages) - 1, fo)
r = sorted(seen.items(), key=lambda x: x[1][0])[:N]
print("| slack | arrival | cells | max fo | start | end |\n|---|---|---|---|---|---|")
for (s, e), (sl, ar, n, fo) in r:
    print("| %.3f | %.3f | %d | %d | %s | %s |" % (sl, ar, n, fo, s, e))
