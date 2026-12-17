#!/bin/bash
# 13.3c: r133e + fix 13s (left == 0 flags after range split) -> /tmp/b13/t1/g133f_2p5
cd /packets/featherweight-hdl/fw-hdl-gpform
D='rd_data.cmd=0;wr_sts.ent=0;wr_eng.axis=0;wr_eng.w=2;rd_data.r=0;rd_data.axis=2;rd_addr.desc=0;rd_addr.ar=2'
F=(--bypass c --fix 9a --fix 10c --fix 10s --fix 11a --fix 13c --fix 13a --fix 13s --depth "$D" --precompute rd_addr.issue_ar,wr_eng.issue_aw --compl wr_eng.beat)
bash explore/results/phase4/refine_axi_eval.sh g133f_2p5 "${F[@]}"
touch /tmp/b13/r133f.done
