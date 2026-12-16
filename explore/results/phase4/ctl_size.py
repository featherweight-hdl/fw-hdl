import sys; sys.path.insert(0, '.')
from test_proc_pipeline import ddesign, chain, _static
from zuspec.synth.proc import sched
from zuspec.synth.proc.pipeline import pipeline_loops
from zuspec.synth.proc.emit import emit_verilog
from zuspec.synth.proc.lower import lower, optimize
for st in (None, "valid", "none", "credit"):
    for lat in (1, 3):
        d = ddesign(chain, 1, lat, fw_stall=st)
        if st == "none": _static(d)
        v = emit_verilog(optimize(lower(sched.schedule(pipeline_loops(d)))))
        regs = sum(1 for l in v.splitlines() if l.strip().startswith("reg"))
        print(st or "global", lat, "reg decls", regs, "lines", len(v.splitlines()), "en refs", v.count("_pl_en"))
