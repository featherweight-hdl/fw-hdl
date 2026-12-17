#!/bin/bash
# 13.1: g124a / gr6c7c31 flags + fix 13c (chunked counters) at 2.5 ns -> /tmp/b13/t1/g131{a,b}_2p5
cd /packets/featherweight-hdl/fw-hdl-gpform
D='rd_data.cmd=0;wr_sts.ent=0;wr_eng.axis=0;wr_eng.w=2;rd_data.r=0;rd_data.axis=2;rd_addr.desc=0;rd_addr.ar=2'
F=(--bypass c --fix 9a --fix 10c --fix 10s --fix 11a --fix 13c --depth "$D")
bash explore/results/phase4/refine_axi_eval.sh g131a_2p5 "${F[@]}" --src explore/results/phase4/glib12
bash explore/results/phase4/refine_axi_eval.sh g131b_2p5 "${F[@]}"
touch /tmp/b13/r131.done
