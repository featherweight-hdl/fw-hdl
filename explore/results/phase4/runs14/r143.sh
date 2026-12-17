#!/bin/bash
# 14.3 (b): 1-slot full-rate put (`<mod>.<put>=1p`, zuspec-synth run_lower port_pipes / from_core pipes;
# room = not full or ready).  Fresh evals (emit + score + held-out); T1_CAP raised: /tmp/b13/t1 had 60 rows.
cd /packets/featherweight-hdl/fw-hdl-gpform; export T1_CAP=400
D='rd_data.cmd=0;wr_sts.ent=0;wr_eng.axis=0;wr_eng.w=2;rd_data.r=0;rd_data.axis=2;rd_addr.desc=0;rd_addr.ar=2'
B=(--bypass c --fix 10c --fix 11a --fix 13a --fix 9a --precompute rd_addr.issue_ar,wr_eng.issue_aw)   # gr99bc50 (T* 5.3 best)
E=explore/results/phase4/refine_axi_eval.sh
bash $E g143a_4p55 "${B[@]}" --depth "$D;rd_data.axis=1p"
bash $E g143b_4p55 "${B[@]}" --depth "$D;rd_data.axis=1p;wr_eng.w=1p"
bash $E g143c_4p55 "${B[@]}" --depth "$D;rd_data.axis=1p;rd_addr.ar=1p"
# g133f (T* 4.8 best) + the two slots
bash $E g143d_4p1 --bypass c --fix 9a --fix 10c --fix 10s --fix 11a --fix 13c --fix 13a --fix 13s \
  --depth "$D;rd_data.axis=1p;rd_addr.ar=1p" --precompute rd_addr.issue_ar,wr_eng.issue_aw --compl wr_eng.beat
# g143b at the ask its cyc_p70 needs (5.3 / 1.203)
(cd /packets/featherweight-ip/fw-verilog-axi && bash logs/t1/tool/score.sh /tmp/b13/t1 g143b_4p4 /tmp/b10/r/g/g143b_4p55 4.4)
# 14.3b: AR/AW driven from state, no slot (`<mod>.<put>=0s`, zuspec-synth loans.put_from_state); vs g143c
bash $E g143e_4p55 "${B[@]}" --depth "$D;rd_data.axis=1p;rd_addr.ar=0s;wr_eng.aw=0s"
(cd /packets/featherweight-ip/fw-verilog-axi && bash logs/t1/tool/score.sh /tmp/b13/t1 g143e_4p5 /tmp/b10/r/g/g143e_4p55 4.5)
# 14.3c: wr_eng.desc pin get at depth 0 (garea: desc slot 1.27k um2): on glib it puts the desc pin on d.len - left
# (g143f, period 5.71, misses); with --src glib12 (status length a counter) it closes (g143g); g143h = control.
bash $E g143f_4p5 "${B[@]}" --depth "$D;rd_data.axis=1p;rd_addr.ar=0s;wr_eng.aw=0s;wr_eng.desc=0"
bash $E g143g_4p5 --src explore/results/phase4/glib12 "${B[@]}" --depth "$D;rd_data.axis=1p;rd_addr.ar=0s;wr_eng.aw=0s;wr_eng.desc=0"
bash $E g143h_4p5 --src explore/results/phase4/glib12 "${B[@]}" --depth "$D;rd_data.axis=1p;rd_addr.ar=0s;wr_eng.aw=0s"
