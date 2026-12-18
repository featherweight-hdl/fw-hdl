#!/bin/bash
# 14.1b: replay the T* loop; run its RESCORE (or fresh NEED eval) and replay, up to $1 times
cd /packets/featherweight-hdl/fw-hdl-gpform
S="bypass:c depth:rd_data.cmd=0 depth:wr_sts.ent=0 fix:10c fix:10s fix:11a fix:13a fix:13c fix:9a norate:wr_sts rate:all"
L=/tmp/b14/l1b.txt
for k in $(seq 1 ${1:-1}); do
  direnv exec . python3 -I explore/results/phase4/refine_axi.py --target 2.5 --auto --speed-first --t70-max ${TS:-4.8} ${MI:+--max-iter $MI} ${NEAR:+--near} ${F155:+--f155} $S > $L 2>&1
  rc=$?; [ $rc = 2 ] || { echo "loop rc=$rc"; break; }
  r=$(grep '^RESCORE' $L)
  if [ -n "$r" ]; then t=$(echo "$r" | awk '{print $2}'); c=$(echo "$r" | cut -d' ' -f3-); echo "rescore $t"
    (eval "$c") > /tmp/b14/$t.log 2>&1; grep -h " $t gate " /tmp/b13/t1/flow.txt | cut -c1-160
  else n=$(grep '^NEED' $L); t=$(echo "$n" | awk '{print $2}'); a=$(echo "$n" | cut -d' ' -f3-); echo "fresh $t"
    # 15.5: a timeout-killed eval leaves its run dir without a FLOW row -> "tag exists" forever; clear it first
    for d in /tmp/b13/t1 /tmp/b9/t1; do [ -d $d/$t ] && ! grep -q " $t gate " $d/flow.txt 2>/dev/null && \
      { echo "stale $d/$t: removed"; rm -rf $d/$t /tmp/b10/r/$t.log /tmp/b10/r/$t.done; }; done
    eval "bash explore/results/phase4/refine_axi_eval.sh $t $a" > /dev/null 2>&1
    grep '^FLOW\|^HELDOUT\|EMIT FAILED' /tmp/b10/r/$t.log | cut -c1-160; fi
done
grep '^it \|^ask\|^NEED' $L
