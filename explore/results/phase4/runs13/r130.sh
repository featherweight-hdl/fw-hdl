#!/bin/bash
# 13.0: rescore g124a/gr6c7c31/g11d emits at tighter targets into /tmp/b13/t1 (tag <d>_<ns>)
AX=/packets/featherweight-ip/fw-verilog-axi; cd $AX
for ns in 3.0 2.5; do for d in g124a gr6c7c31 g11d; do
  t=${d}_${ns/./p}; [ -d /tmp/b13/t1/$t ] && continue
  bash logs/t1/tool/score.sh /tmp/b13/t1 $t /tmp/b9/t1/$d/p $ns > /tmp/b13/$t.log 2>&1
done; done
touch /tmp/b13/r130.done
