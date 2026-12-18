#!/bin/bash
# 15.0: attribute the tight end. Rescore the T*4.4 point gr9ee96b and the rejected-move candidates; paths + area.
export T1_CAP=400
G=/packets/featherweight-hdl/fw-hdl-gpform; R=$G/explore/results/phase4/runs15
cd /packets/featherweight-ip/fw-verilog-axi
for a in 3.4 3.3 3.2 3.1; do tg=gr9ee96b_$(echo $a|tr . p)
  bash logs/t1/tool/score.sh /tmp/b13/t1 $tg /tmp/b13/t1/gr9ee96b_3p75/p $a > /tmp/b15_$tg.log 2>&1; done
bash logs/t1/tool/score.sh /tmp/b13/t1 gr96dbbd_3p3 /tmp/b13/t1/gr96dbbd_3p4/p 3.3 > /tmp/b15_gr96dbbd_3p3.log 2>&1
grep -h " gr9ee96b_3p[1-4] gate \| gr96dbbd_3p[34]5* gate " /tmp/b13/t1/flow.txt > $R/r150_flow.txt
cd $G
for t in gre07530_3p4 g133f_3p4 gr96dbbd_3p4 gra554e3_3p4 gr3a8fff_3p4 gr788ef1_3p4 gr9ee96b_3p4; do
  direnv exec . python3 -I explore/results/phase4/gpaths.py /tmp/b13/t1/$t 40 $G/explore/results/phase4/glib12 > $R/gpaths_$t.txt 2>/dev/null; done
direnv exec . python3 -I explore/results/phase4/garea.py /tmp/b13/t1/gre07530_3p4 g > $R/garea_gre07530_3p4.txt 2>&1
# A2gr: /tmp/b14/hand/A2gr_3p30/sta/{ff_map.txt,eng_paths.txt,area.log}; RTL rtl_def/rd_eng_top.v, wr_eng_top.v
