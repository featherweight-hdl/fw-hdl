# handshake_des.py <work dir> [rpc ...]: batch 9.2b handshake labels for fw-des (fw_des::run() lowered as written,
# fw-des src/rtl/flow.yaml rtl-elab-rpc{0,1} + rtl-emit). run_lower.task_design hooked as in handshake_axi.py;
# every endpoint is a design boundary. Writes <work dir>/handshake_des.json.
# Run from repo root: direnv exec . python -I explore/results/phase4/handshake_des.py /tmp/b9/hsd 0 1
import copy, json, sys
from pathlib import Path
import zuspec.synth.passes.run_lower as RL
from zuspec.synth.proc.handshake import channel_graph, endpoints_of, side_facts
from fw.hdl.fe.sv import elaborate
from fw.hdl.fe.sv.emit import emit_sv
DES = Path("/packets/featherweight-ip/fw-des/src")
SRCS = [DES / "ref/des_rv_pkg.sv", DES / "spl/fw_des_spl_pkg.sv", DES / "rtl/fw_des_rtl_pkg.sv"]
W = Path(sys.argv[1]); sel = sys.argv[2:] or ["1"]
TDS = {}
_orig = RL.task_design
def _hook(t, *a, **k):
    td = _orig(t, *a, **k)
    TDS[t.name] = copy.deepcopy(td.design)
    return td
RL.task_design = _hook
out = {}
for rpc in sel:
    TDS.clear()
    r = elaborate([str(f) for f in SRCS], top="fw_des_rtl_pkg::fw_des_rtl_c", incdirs=[str(DES / "spl")],
                  defines={"DES_RPC": rpc}, lower=True)
    ctxt, top = r.to_ir(lower_run=True)
    emit_sv(ctxt, top, W / f"rpc{rpc}-emit", top_module="fw_des_lowered")
    chans = {}
    for tn, d in TDS.items():
        for ep in endpoints_of(d):
            s = (tn, side_facts(d, ep))
            chans[f"{tn}.{ep}"] = (s, None) if s[1].dir == "put" else (None, s)
    labs = channel_graph(chans)
    out[rpc] = {}
    for ch, lab in labs.items():
        p, q = chans[ch]
        s = p or q
        print(f"rpc{rpc} {ch:40} {lab.kind:10} " + " | ".join(lab.reasons), flush=True)
        out[rpc][ch] = {"kind": lab.kind, "dir": s[1].dir, "reasons": lab.reasons,
                        "own": s[1].own_reasons(), "ops": [o.op for o in s[1].ops]}
W.mkdir(parents=True, exist_ok=True)
(W / "handshake_des.json").write_text(json.dumps(out, indent=1))
print("done", W / "handshake_des.json")
