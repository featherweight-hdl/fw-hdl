# handshake_axi.py <work dir> [cfg ...]: batch 9.2 handshake labels for the G-form axi_dma engines.
# Emits each cfg through fw.hdl.fe.sv.modtop (as gform_emit.py) with run_lower's task_design hooked, so each
# engine's proc design is kept; sides joined by modtop.channel_joins; engine ports off the joins are the
# design boundary. Prints one row per channel; writes <work dir>/handshake.json.
# Run from repo root: direnv exec . python -I explore/results/phase4/handshake_axi.py /tmp/b9/hs eng wr
import copy, json, sys
from pathlib import Path
import pyslang
import zuspec.synth.passes.run_lower as RL
from zuspec.synth.proc.handshake import channel_graph, endpoints_of, side_facts
from fw.hdl.fe.sv.modtop import emit_module_top, channel_joins
from fw.hdl.fe.sv.pform import children, top_instance
AX = Path("/packets/featherweight-ip/fw-verilog-axi/arch/axi_dma")
RV = AX.parent / "elastic/rtl/rv_if.sv"; BASE = AX / "hand/base/p"
CFGS = {"eng": "0", "eng-u": "1", "wr": "0", "wr-u": "1"}
SIDE = {"rd": ("rd_eng_top", ["rd_addr", "rd_cmd_chan", "rd_data"]), "wr": ("wr_eng_top", ["wr_eng", "wr_sts_chan", "wr_sts"])}
W = Path(sys.argv[1]); sel = sys.argv[2:] or ["eng", "wr"]
TDS = {}
_orig = RL.task_design
def _hook(t, *a, **k):
    td = _orig(t, *a, **k)
    TDS[t.name] = copy.deepcopy(td.design)
    return td
RL.task_design = _hook
out = {}
for cfg in sel:
    TOP, MODS = SIDE["wr" if cfg.startswith("wr") else "rd"]
    SPEC = AX / "mod/glib/src"
    srcs = [RV, BASE.parent / f"p.{cfg}-emit/{TOP}_types_pkg.sv"] + [SPEC / f"{m}.sv" for m in MODS] + [SPEC / f"{TOP}.sv"]
    TDS.clear()
    r = emit_module_top(srcs, TOP, W / f"{cfg}-emit", defines={"HAND_UNAL": CFGS[cfg]},
                        imports=[f"{TOP}_types_pkg"], work_dir=W / f"{cfg}-work")
    c = pyslang.ast.Compilation()
    head = f"`define HAND_UNAL {CFGS[cfg]}\n"
    for f in srcs:
        c.addSyntaxTree(pyslang.syntax.SyntaxTree.fromText(head + Path(f).read_text(), str(f)))
    eng, _ = children(top_instance(c, TOP))
    inst_type = {n: i.definition.name for n, i in eng.items()}
    def side(ref):   # "<inst>_<port>" -> (inst, SideFacts)
        inst = max((n for n in eng if ref.startswith(n + "_")), key=len)
        d = next(v for k, v in TDS.items() if k.endswith(inst_type[inst]) or k == inst)
        return inst, side_facts(d, ref[len(inst) + 1:])
    chans, bound = {}, set()
    for net, p, q in r["joins"]:
        chans[net] = (side(p), side(q)); bound |= {p, q}
    for inst, ty in inst_type.items():
        d = next(v for k, v in TDS.items() if k.endswith(ty) or k == inst)
        for ep in endpoints_of(d):
            if f"{inst}_{ep}" in bound:
                continue
            s = (inst, side_facts(d, ep))
            chans[f"{inst}.{ep}"] = (s, None) if s[1].dir == "put" else (None, s)
    labs = channel_graph(chans)
    out[cfg] = {}
    for ch, lab in labs.items():
        p, q = chans[ch]
        print(f"{cfg:5} {ch:22} {lab.kind:10} " + " | ".join(lab.reasons), flush=True)
        out[cfg][ch] = {"kind": lab.kind, "prod": p and f"{p[0]}.{p[1].name}", "cons": q and f"{q[0]}.{q[1].name}",
                        "reasons": lab.reasons,
                        "ops": {s[0] + "." + s[1].name: [o.op for o in s[1].ops] for s in (p, q) if s}}
(W / "handshake.json").write_text(json.dumps(out, indent=1))
print("done", W / "handshake.json")
