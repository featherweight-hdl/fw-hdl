"""Trim the wb_dma reference VCD (ref_vcd.sh) to a fixture.

Keeps the clock and reset, every signal of the model's handshakes (fw.hdl.analysis
find_handshakes on wb_dma at the bench's parameters) and the Wishbone/DMA/irq
control ports of the DUT; drops every other variable and the timestamps left empty.
  python trim_vcd.py IN.vcd OUT.vcd.gz [--scope wb_dma_ref_tb.u0] [--end TIME]
"""
import argparse
import gzip
import os
import re
import sys

# The S5 bench's wb_dma_top parameters (tests/ref/wb_dma_ref_tb.sv u0), as in
# analysis/tests/unit/test_frontend_load.py WB_DMA_PARAMS.
PARAMS = {"rf_addr": "4'hb", "pri_sel": "2'd1", "ch_count": 4,
          **{f"ch{i}_conf": "4'hf" for i in range(4)}}
PORTS = re.compile(r"^(clk_i|rst_i|wb[01]_(cyc|stb|ack|we|err|rty)_[io]|"
                   r"dma_(req|ack|nd|rest)_[io]|int[ab]_o)$")


def handshake_signals(scope: str) -> set[str]:
    from fw.hdl.analysis.frontend.load import load
    from fw.hdl.analysis.model import build_design
    from fw.hdl.analysis.traces.handshakes import vcd_name
    rtl = os.path.join(os.environ["IVPM_PACKAGES"], "wb_dma", "rtl", "verilog")
    files = sorted(os.path.join(rtl, f) for f in os.listdir(rtl)
                   if f.startswith("wb_dma_") and f.endswith(".v") and f != "wb_dma_defines.v")
    ld = load(files, incdirs=[rtl], top="wb_dma_top", params=PARAMS, keyword_shim="1364-2001")
    d = build_design(ld)
    out = set()
    for h in d.handshakes:
        for s in (h.valid, h.ready, *h.data):
            out.add(vcd_name(f"{h.instance}.{s}", "wb_dma_top", scope))
    return out


def trim(src, dst, keep_name, end=None) -> tuple[int, int]:
    """Copy src to dst keeping vars for which keep_name(full_name) is true."""
    header, scope, codes = [], [], set()
    with open(src) as f:
        for line in f:
            t = line.split()
            if t[:1] == ["$scope"]:
                scope.append(t[2])
            elif t[:1] == ["$upscope"]:
                scope.pop()
            elif t[:1] == ["$var"]:
                if t[-1] != "$end":
                    raise SystemExit(f"multi-line $var not supported: {line!r}")
                if not keep_name(".".join(scope + [t[4]])):
                    continue
                codes.add(t[3])
            header.append(line)
            if t[:1] == ["$enddefinitions"]:
                break
        # drop scopes with no kept var
        changed = True
        while changed:
            changed = False
            for i in range(len(header) - 1):
                if header[i].split()[:1] == ["$scope"] and header[i + 1].split()[:1] == ["$upscope"]:
                    del header[i:i + 2]
                    changed = True
                    break
        n = 0
        with gzip.open(dst, "wt", compresslevel=9) as o:
            o.writelines(header)
            stamp, pending, in_dump = None, [], False
            for line in f:
                c = line[0] if line else ""
                if c == "#":
                    if pending:
                        o.write(stamp)
                        o.writelines(pending)
                        pending = []
                    if end is not None and int(line[1:]) > end:
                        stamp = None
                        break
                    stamp = line
                    continue
                if c == "$":
                    if line.startswith("$dumpvars") or line.startswith("$end"):
                        pending.append(line)
                    continue
                if c in "bBrR":
                    code = line.split()[1]
                elif c in "01xXzZ":
                    code = line[1:].strip()
                else:
                    continue
                if code in codes:
                    pending.append(line)
                    n += 1
            if pending and stamp is not None:
                o.write(stamp)
                o.writelines(pending)
    return len(codes), n


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--scope", default="wb_dma_ref_tb.u0")
    ap.add_argument("--end", type=int, help="last timestamp to keep (VCD time units)")
    a = ap.parse_args(argv)
    hs = handshake_signals(a.scope)
    pre = a.scope + "."

    def keep(name):
        return name in hs or (name.startswith(pre) and PORTS.match(name[len(pre):]) is not None)

    nvars, nchg = trim(a.src, a.dst, keep, a.end)
    print(f"trim_vcd: {nvars} vars ({len(hs)} handshake signals), {nchg} changes -> "
          f"{a.dst} ({os.path.getsize(a.dst)} bytes)")


if __name__ == "__main__":
    sys.exit(main())
