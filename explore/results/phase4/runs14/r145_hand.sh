#!/bin/bash
# 14.4 close-out: score the hand designs at the target each T* asks for (target = floor_0.05(T* / own cyc_p70)),
# so the front compares at equal synthesis effort.  AX is read-only: outputs go to /tmp/b14/hand only.
#   A2gr (logs/t1/A2gr_4_1/c02, cyc_p70 1.199): full score.sh (gate + cycles + STA) at 4.40 / 3.65 / 3.30.
#   fmax_sk (logs/h4/fmax_sk/rtl_def, cyc_p70 1.334 = seed 1 p70 77985/58447 in logs/h4/fmax_sk/cycles.txt, the
#   score.sh metric): its RTL is a 13-file dir that score.sh's flat mode cannot take (copies 3 files), so STA only
#   (arch/axi_dma/hand/sta.sh, the same STA score.sh runs) at 3.95 / 3.60 / 3.30; the 3.0 point is logs/h4 sta_def.
AX=/packets/featherweight-ip/fw-verilog-axi; R=/tmp/b14/hand; mkdir -p $R
cd $AX
for t in 4.40 3.65 3.30; do
  T1_CAP=400 bash logs/t1/tool/score.sh $R A2gr_${t/./p} $AX/logs/t1/A2gr_4_1/c02/p $t &
done
for t in 3.95 3.60 3.30; do
  ( direnv exec . bash -c "arch/axi_dma/hand/sta.sh logs/h4/fmax_sk/rtl_def $R/fsk_${t/./p} $t" > $R/fsk_${t/./p}.log 2>&1 ) &
done
wait
grep -h '^FLOW' $R/flow.txt
for t in 3.95 3.60 3.30; do echo "fmax_sk $t: $(grep -m1 'period_min =' $R/fsk_${t/./p}.log)"; done
# added after the first pass (A2gr closed 3.30, so find its end): same score.sh at 3.00 / 2.75
#   for t in 3.00 2.75; do T1_CAP=400 bash logs/t1/tool/score.sh $R A2gr_${t/./p} $AX/logs/t1/A2gr_4_1/c02/p $t & done; wait
