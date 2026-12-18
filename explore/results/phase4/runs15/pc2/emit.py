# 15.4: emit pc2 (prod -> itm -> cons) with a --depth spelling; optional --list-ends file.
# python -I emit.py <out dir> [depth] [ends file]
import sys
from pathlib import Path
from fw.hdl.fe.sv.modtop import emit_module_top
S = Path("/tmp/b15/pc/src"); RV = Path("/packets/featherweight-ip/fw-verilog-axi/arch/elastic/rtl/rv_if.sv")
out = Path(sys.argv[1]); dep = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] else None
ENDS = {}
if len(sys.argv) > 3:
    import zuspec.synth.passes.guarded_to_task as g
    o = g.guarded_to_task
    def rec(comp, *a, **k):
        r = o(comp, *a, **k)
        for b in comp.proc_blocks:
            if getattr(b, "fw_put_action", None) is not None:
                for p, act in b.fw_put_action.items():
                    ENDS["%s.%s" % (comp.name, p)] = (act, b.fw_from_state[p] or "ACCEPT", b.fw_from_state_c[p] or "ACCEPT")
                for p, ct in b.fw_contract.items(): ENDS["contract %s.%s" % (comp.name, p)] = ct
        return r
    g.guarded_to_task = rec
r = emit_module_top([RV, S / "pc2_types_pkg.sv", S / "prod.sv", S / "cons.sv", S / "pc2.sv"], "pc2", out,
                    imports=["pc2_types_pkg"], work_dir=Path(str(out) + "-work"), run_port_depth=dep)
print("joins", [j[0] for j in r["joins"]], r["files"])
if len(sys.argv) > 3:
    with open(sys.argv[3], "w") as f:
        for k, v in sorted(ENDS.items()): print(k, v, file=f)
