# gform_emit.py <out prefix P> [--src glib|spec] [cfg ...]: the axi_dma G-form (or P-form) engine configs
# -> P.<cfg>-emit dirs for fw-verilog-axi score.sh, through fw.hdl.fe.sv.modtop (batch 9.0b; replaces
# batch-8 state/notes/8.7/mk.py). Cfgs not listed: the hand base dirs are copied.
# Run from repo root: direnv exec . python -I explore/results/phase4/gform_emit.py /tmp/b9/g/p
import sys, shutil
from pathlib import Path
from fw.hdl.fe.sv.modtop import emit_module_top
AX = Path("/packets/featherweight-ip/fw-verilog-axi/arch/axi_dma")
RV = AX.parent / "elastic/rtl/rv_if.sv"; BASE = AX / "hand/base/p"
CFGS = {"eng": "0", "eng-u": "1", "eng-a64": "0", "eng-w": "1", "wr": "0", "wr-u": "1", "wr-a64": "0", "wr-w": "1"}
SIDE = {"rd": ("rd_eng_top", ["rd_addr", "rd_cmd_chan", "rd_data"]), "wr": ("wr_eng_top", ["wr_eng", "wr_sts_chan", "wr_sts"])}
args = sys.argv[1:]
src = "glib"
if "--src" in args:
    i = args.index("--src"); src = args[i + 1]; del args[i:i + 2]
fix_on = []
while "--fix" in args:                      # batch 9.1c: extra from_core fixes/moves (e.g. 9a)
    i = args.index("--fix"); fix_on.append(args[i + 1]); del args[i:i + 2]
bypass = []
if "--bypass" in args:                      # batch 10.1a: cut the pass-through stage c out of its channel
    i = args.index("--bypass"); bypass = args[i + 1].split(","); del args[i:i + 2]
pdepth = None
if "--depth" in args:                       # batch 10.1b: RunLowerOptions.port_depth, e.g. rd_data.cmd=0;wr_sts.ent=0
    i = args.index("--depth"); pdepth = args[i + 1]; del args[i:i + 2]
SPEC = AX / f"mod/{src}/src"
if not SPEC.is_dir(): SPEC = AX / f"mod/{src}"   # 11.3: batch-8 P-form sources sit in mod/spec
P = args[0]; sel = args[1:] or list(CFGS)
for cfg in sel:
    TOP, MODS = SIDE["wr" if cfg.startswith("wr") else "rd"]
    d = Path(f"{P}.{cfg}-emit"); w = Path(f"{P}.{cfg}-work")
    shutil.rmtree(d, ignore_errors=True); shutil.rmtree(w, ignore_errors=True)
    types = Path(f"{BASE}.{cfg}-emit/{TOP}_types_pkg.sv")
    srcs = [RV, types] + [SPEC / f"{m}.sv" for m in MODS] + [SPEC / f"{TOP}.sv"]
    r = emit_module_top(srcs, TOP, d, defines={"HAND_UNAL": CFGS[cfg]}, imports=[f"{TOP}_types_pkg"],
                        work_dir=w, bypass=bypass, run_q3_fix_on=fix_on,
                        run_port_depth=pdepth)
    print(cfg, "->", d, "joins", [j[0] for j in r["joins"]], r["files"], flush=True)
for cfg in [c for c in CFGS if c not in sel]:
    d = Path(f"{P}.{cfg}-emit"); shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(f"{BASE}.{cfg}-emit", d)
print("done", P)
