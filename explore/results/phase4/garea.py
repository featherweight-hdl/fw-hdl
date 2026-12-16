"""10.0: area of a scored axi_dma run by G-form name (G-form emit) or by register (hand SV).
usage: garea.py <run dir with sta/axi_dma.v> [gform]   -> per-instance and per-register tables"""
import sys, re, collections
from zuspec.synth.explore.gnames import liberty_areas, area_by_register, load_emit, gname
LIB = "/packets/featherweight-ip/fw-verilog-axi/packages/openroad-pdk-sky130/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib"
D = sys.argv[1]; G = len(sys.argv) > 2
r = area_by_register(open(D + "/sta/axi_dma.v").read(), liberty_areas(open(LIB).read()))
def short(k): return k.replace("axi_dma_", "").replace("_inst.u_eng", "").replace(".u.", ".")
inst = collections.defaultdict(lambda: [0.0, 0.0]); reg = []
if G:
    mods, structs = load_emit(D + "/p.eng-emit", D + "/p.wr-emit")
    roots = {"axi_dma_rd_inst.u_eng": "rd_eng_top", "axi_dma_wr_inst.u_eng": "wr_eng_top"}
for k, v in r.items():
    if G and not k.startswith(("out:", "(")):
        g = gname(k, mods, structs, roots)
        i = short(g.inst) or "?"; what = {"slot": "port %s m%s" % (g.name, g.slot), "rp": "port %s rp" % g.name,
              "wp": "port %s wp" % g.name, "state": "state " + g.name, "loop-state": "loop state"}.get(g.kind, k)
        cat = {"slot": "FIFO slots", "rp": "FIFO ptrs", "wp": "FIFO ptrs", "state": "state", "loop-state": "loop state"}.get(g.kind, "?")
    else:
        i = short(".".join(k.split(".")[:3])) if not k.startswith(("out:", "(")) else "out"
        what = short(k); cat = "?"
    inst[i][0] += v[0]; inst[i][1] += v[1]; reg.append((i, what, cat, v[0], v[1]))
print("| instance | seq um2 | comb um2 | total |"); print("|---|---|---|---|")
for i, v in sorted(inst.items(), key=lambda x: -sum(x[1])):
    print("| %s | %.0f | %.0f | %.0f |" % (i, v[0], v[1], sum(v)))
cats = collections.defaultdict(lambda: [0.0, 0.0])
for i, w, c, s, cm in reg: cats[c][0] += s; cats[c][1] += cm
print("\n| kind | seq | comb |"); print("|---|---|---|")
for c, v in sorted(cats.items(), key=lambda x: -sum(x[1])): print("| %s | %.0f | %.0f |" % (c, v[0], v[1]))
print("\n| instance | register | kind | seq | comb |"); print("|---|---|---|---|---|")
for i, w, c, s, cm in sorted(reg, key=lambda x: -(x[3] + x[4])):
    print("| %s | %s | %s | %.0f | %.0f |" % (i, w, c, s, cm))
