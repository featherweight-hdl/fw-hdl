# ctl_des.py <work dir> <period ns> [stall ...]: batch 9.3d. fw-des (DES_RPC 0) with run()'s forever loop pipelined at
# ii 1, stages cut for <period ns> under the sky130hd-tt-f2 delay model (fewest stages), the 16 rounds unrolled, under each stall controller
# (global, valid, none, credit). `none` needs fw_static=1: the caller's word (the put is a design boundary, so
# handshake.mark_static cannot prove it). Emits <work dir>/<stall>-k<K>/ (SV per module).
# Run from repo root: direnv exec . python -I explore/results/phase4/ctl_des.py /tmp/b9/ctl 4 global valid none credit
import sys, time
from pathlib import Path
from fw.hdl.fe.sv import elaborate
from fw.hdl.fe.sv.emit import emit_sv
# (10.4: the timed get/put regions are unwrapped by zuspec-synth proc.pipeline.pipeline_loops; no hook here)
DES = Path("/packets/featherweight-ip/fw-des/src")
SRCS = [DES / "ref/des_rv_pkg.sv", DES / "spl/fw_des_spl_pkg.sv", DES / "rtl/fw_des_rtl_pkg.sv"]
W = Path(sys.argv[1]); PER = float(sys.argv[2]); sel = sys.argv[3:] or ["global", "valid", "none", "credit"]
for st in sel:
    la = f"0:fw_ii=1,fw_stall={st}" + (",fw_static=1" if st == "none" else "") + ";0.0:fw_unroll"
    t0 = time.time()
    r = elaborate([str(f) for f in SRCS], top="fw_des_rtl_pkg::fw_des_rtl_c", incdirs=[str(DES / "spl")],
                  defines={"DES_RPC": "0"}, lower=True)
    ctxt, top = r.to_ir(lower_run=True)
    out = W / f"{st}-p{PER:g}"
    emit_sv(ctxt, top, out, top_module="fw_des_lowered", run_loop_attrs=la, run_optimize_budget_s=120,
           run_timing_model="sky130hd-tt-f2", run_timing_period_ns=PER)
    print(st, PER, la, f"{time.time()-t0:.0f}s", sorted(p.name for p in out.iterdir()), flush=True)
