#!/bin/bash
# 13.3b: r133b with A_pre guarded only by conjuncts on the precomputed inputs (may overlap beats) -> /tmp/b13/t1/g133d_2p5
cd /packets/featherweight-hdl/fw-hdl-gpform
D='rd_data.cmd=0;wr_sts.ent=0;wr_eng.axis=0;wr_eng.w=2;rd_data.r=0;rd_data.axis=2;rd_addr.desc=0;rd_addr.ar=2'
F=(--bypass c --fix 9a --fix 10c --fix 10s --fix 11a --fix 13c --fix 13a --depth "$D" --precompute rd_addr.issue_ar,wr_eng.issue_aw)
bash explore/results/phase4/refine_axi_eval.sh g133d_2p5 "${F[@]}"
touch /tmp/b13/r133d.done
