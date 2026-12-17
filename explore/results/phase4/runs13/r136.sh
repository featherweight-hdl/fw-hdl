#!/bin/bash
# 13.6: option loop at 2.5 ns with the automatic moves (refine_axi.py --auto --speed-first), start = g133a opts.
# Each NEED -> refine_axi_eval.sh, then rerun; cycle.sh below automates that. Table -> runs13/loop136.txt
cd /packets/featherweight-hdl/fw-hdl-gpform
S="bypass:c depth:rd_data.cmd=0 depth:wr_sts.ent=0 fix:10c fix:10s fix:11a fix:13a fix:13c fix:9a norate:wr_sts rate:all"
direnv exec . python3 -I explore/results/phase4/refine_axi.py --target 2.5 --auto --speed-first $S > /tmp/b13/l6/loop.txt 2>&1
echo rc=$?; grep '^it \|^NEED' /tmp/b13/l6/loop.txt

# cycle.sh:
# # run the NEED of the last loop.txt, then replay; repeat up to $1 times
# cd /packets/featherweight-hdl/fw-hdl-gpform
# for k in $(seq 1 ${1:-1}); do
#   n=$(grep '^NEED' /tmp/b13/l6/loop.txt) || break
#   t=$(echo "$n" | awk '{print $2}'); a=$(echo "$n" | cut -d' ' -f3-)
#   eval "bash explore/results/phase4/refine_axi_eval.sh $t $a" > /dev/null 2>&1
#   grep '^FLOW\|^HELDOUT\|EMIT FAILED' /tmp/b10/r/$t.log | cut -c1-200
#   bash /tmp/b13/l6/loop.sh | tail -2
# done
