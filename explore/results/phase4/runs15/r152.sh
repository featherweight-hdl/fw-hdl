#!/bin/bash
# 15.2: conditional from-state put (`=0c`) on the T* 4.8 point (gr07eebe / gre192fa flags).
# Run from the repo root. Verdicts: probe152.py -> verdicts152.txt.
export T1_CAP=400
B="rd_data.cmd=0;wr_eng.desc=0;wr_sts.b=0;wr_sts.ent=0;wr_eng.axis=0;wr_eng.w=2;rd_data.r=0;rd_data.axis=2;rd_addr.desc=0;rd_addr.ar=2"
F="--src explore/results/phase4/glib12 --bypass c --fix 10c --fix 10s --fix 11a --fix 13a --fix 13c --fix 13s --fix 9a --precompute rd_addr.issue_ar,wr_eng.issue_aw --compl wr_eng.beat"
# verdicts on every put port (0s and 0c)
direnv exec . python -I explore/results/phase4/runs15/probe152.py explore/results/phase4/gform_emit.py /tmp/b15/pr $F \
  --depth "$B;rd_data.axis=1p;wr_eng.w=1p;rd_addr.ar=0s;wr_eng.aw=0s" 2>&1 | grep FROMSTATE | sort -u
# gc152a: + wr_sts.sts=0c (rd_data.sts=0c with axis=1p is refused at emission: valid reads axis_ready)
bash explore/results/phase4/refine_axi_eval.sh gc152a_4p05 $F --depth "$B;rd_data.axis=1p;wr_eng.w=1p;rd_addr.ar=0s;wr_eng.aw=0s;wr_sts.sts=0c"
# gc152b: rd_data.axis plain 2-slot so rd_data.sts=0c is allowed too
bash explore/results/phase4/refine_axi_eval.sh gc152b_4p05 $F --depth "$B;wr_eng.w=1p;rd_addr.ar=0s;wr_eng.aw=0s;wr_sts.sts=0c;rd_data.sts=0c"
# gc152a rescored at gr07eebe's ask
(cd /packets/featherweight-ip/fw-verilog-axi && bash logs/t1/tool/score.sh /tmp/b13/t1 gc152a_3p9 /tmp/b10/r/g/gc152a_4p05 3.9)
