# refine_des_emit.py <out dir> [--fix X]... [--depth "m.p=N;..."]: 11.3b. fw-des (DES_RPC 0) as in ctl_des.py
# (ii 1, stall global, 16 rounds unrolled, stages cut for 4 ns under sky130hd-tt-f2) with the loop's lowering
# options: q3 fixes (run_q3_fix_on) and port depths (run_port_depth). Run from repo root under direnv, python -I.
import sys, shutil
from pathlib import Path
from fw.hdl.fe.sv import elaborate
from fw.hdl.fe.sv.emit import emit_sv
DES = Path("/packets/featherweight-ip/fw-des/src")
SRCS = [DES / "ref/des_rv_pkg.sv", DES / "spl/fw_des_spl_pkg.sv", DES / "rtl/fw_des_rtl_pkg.sv"]
a = sys.argv[1:]; fix = []; dep = None
while "--fix" in a: i = a.index("--fix"); fix.append(a[i + 1]); del a[i:i + 2]
if "--depth" in a: i = a.index("--depth"); dep = a[i + 1]; del a[i:i + 2]
out = Path(a[0]); shutil.rmtree(out, ignore_errors=True)
r = elaborate([str(f) for f in SRCS], top="fw_des_rtl_pkg::fw_des_rtl_c", incdirs=[str(DES / "spl")],
              defines={"DES_RPC": "0"}, lower=True)
ctxt, top = r.to_ir(lower_run=True)
emit_sv(ctxt, top, out, top_module="fw_des_lowered", run_loop_attrs="0:fw_ii=1,fw_stall=global;0.0:fw_unroll",
        run_optimize_budget_s=120, run_timing_model="sky130hd-tt-f2", run_timing_period_ns=4.0,
        run_q3_fix_on=fix, run_port_depth=dep)
print("emit ok", out, sorted(p.name for p in out.iterdir()), flush=True)
