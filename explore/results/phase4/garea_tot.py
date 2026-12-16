"""10.0 check: area_by_register totals vs yosys chip area, top-2 hierarchy split. usage: garea_tot.py <axi_dma.v>.."""
import sys, re, collections
from zuspec.synth.explore.gnames import liberty_areas, area_by_register
LIB = "/packets/featherweight-ip/fw-verilog-axi/packages/openroad-pdk-sky130/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib"
A = liberty_areas(open(LIB).read())
for f in sys.argv[1:]:
    r = area_by_register(open(f).read(), A)
    s = sum(v[0] for v in r.values()); c = sum(v[1] for v in r.values())
    print("==", f, "seq %.0f comb %.0f total %.0f groups %d" % (s, c, s + c, len(r)))
    h = collections.defaultdict(lambda: [0.0, 0.0])
    for k, v in r.items():
        kk = ".".join(k.split(".")[:3]) if not k.startswith("out:") else "out"
        h[kk][0] += v[0]; h[kk][1] += v[1]
    for k, v in sorted(h.items(), key=lambda x: -sum(x[1]))[:25]:
        print("  %-50s seq %7.0f comb %7.0f" % (k, v[0], v[1]))
