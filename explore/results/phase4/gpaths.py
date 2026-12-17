"""9.1b: worst STA paths of a scored G-form axi_dma run, named in G-form terms.
usage: python3 gpaths.py <score run dir, e.g. /tmp/b8/t1/g_all> [n] [source dir (default glib; 11.3: mod/spec)]   (writes <dir>/sta/gpaths.txt too)"""
import os, sys
from zuspec.synth.explore.refine import parse_paths
from zuspec.synth.explore.gnames import load_emit, flop_q_map, name_paths, no_flop, gform_channels, gform_actions
AX = "/packets/featherweight-ip/fw-verilog-axi/arch/axi_dma/mod/glib/src"
if len(sys.argv) > 3: AX = sys.argv[3]
D = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 20
mods, structs = load_emit(D + "/p.eng-emit", D + "/p.wr-emit")
roots = {"axi_dma_rd_inst.u_eng": "rd_eng_top", "axi_dma_wr_inst.u_eng": "wr_eng_top"}
chans = {}
for f in ("rd_eng_top.sv", "wr_eng_top.sv"):
    chans[f[:2]] = gform_channels(open(os.path.join(AX, f)).read())
cells = flop_q_map(open(D + "/sta/axi_dma.v").read())
paths = name_paths(parse_paths(open(D + "/sta/buf_sta.txt").read(), N), cells, mods, structs, roots)
out = []
def gf(g):
    s = str(g)
    if g.kind in ("slot", "rp", "wp"):
        leaf = g.inst.rsplit(".", 1)[-1]; eng = "rd" if "_rd_" in g.inst else "wr"
        ch = chans[eng].get((leaf, g.name))
        if ch: s = s.replace("ch %s" % g.channel, "ch %s" % ch) if g.channel else s + " ch " + ch
    f = os.path.join(AX, g.module + ".sv")
    if g.kind in ("slot", "state") and os.path.exists(f):
        acts = gform_actions(open(f).read()).get(g.name)
        if acts: s += " {" + ",".join(acts) + "}"
    return ("rd " if "_rd_" in g.net else "wr " if "_wr_" in g.net else "") + s
out.append("| # | slack ns | arrival ns | start (G-form) | end (G-form) |")
out.append("|---|---|---|---|---|")
for i, p in enumerate(paths):
    out.append("| %d | %.3f | %.3f | %s | %s |" % (i + 1, p["slack"], p["arrival"], gf(p["start_g"]), gf(p["end_g"])))
nf = no_flop(cells, mods, roots)
out.append("\nno flop (merged / constant / unused): %d\n  " % len(nf) + "\n  ".join(nf))
txt = "\n".join(out); print(txt); open(D + "/sta/gpaths.txt", "w").write(txt + "\n")
