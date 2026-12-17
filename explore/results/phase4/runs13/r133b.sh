#!/bin/bash
# 13.3b: r133a + precompute (g133b = first, buggy P; gate 0/12) move on rd_addr.issue_ar, wr_eng.issue_aw -> /tmp/b13/t1/g133c_2p5
cd /packets/featherweight-hdl/fw-hdl-gpform
D='rd_data.cmd=0;wr_sts.ent=0;wr_eng.axis=0;wr_eng.w=2;rd_data.r=0;rd_data.axis=2;rd_addr.desc=0;rd_addr.ar=2'
F=(--bypass c --fix 9a --fix 10c --fix 10s --fix 11a --fix 13c --fix 13a --depth "$D" --precompute rd_addr.issue_ar,wr_eng.issue_aw)
bash explore/results/phase4/refine_axi_eval.sh g133c_2p5 "${F[@]}"
touch /tmp/b13/r133b.done
