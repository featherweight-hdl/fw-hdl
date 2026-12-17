#!/bin/bash
# 13.3a: g132e flags without the glib12 source fix (what the 12.4 hand fix still buys) -> /tmp/b13/t1/g133a_2p5
cd /packets/featherweight-hdl/fw-hdl-gpform
D='rd_data.cmd=0;wr_sts.ent=0;wr_eng.axis=0;wr_eng.w=2;rd_data.r=0;rd_data.axis=2;rd_addr.desc=0;rd_addr.ar=2'
F=(--bypass c --fix 9a --fix 10c --fix 10s --fix 11a --fix 13c --fix 13a --depth "$D")
bash explore/results/phase4/refine_axi_eval.sh g133a_2p5 "${F[@]}"
touch /tmp/b13/r133a.done
