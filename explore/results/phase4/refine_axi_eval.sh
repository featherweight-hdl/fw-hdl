#!/bin/bash
# 10.3b fresh evaluation: emit -> AX score.sh -> heldout.sh.  nohup bash refine_axi_eval.sh <tag> [gform_emit flags..]
# (~10 min; log /tmp/b10/r/<tag>.log, flag /tmp/b10/r/<tag>.done).  Run dir /tmp/b9/t1/<tag>.
T=$1; shift
R=/packets/featherweight-hdl/fw-hdl-gpform; AX=/packets/featherweight-ip/fw-verilog-axi
mkdir -p /tmp/b10/r/g; L=/tmp/b10/r/$T.log; rm -f /tmp/b10/r/$T.done
cd $R && direnv exec . python -I explore/results/phase4/gform_emit.py /tmp/b10/r/g/$T "$@" > $L 2>&1 || echo "EMIT FAILED" >> $L
if ! grep -q "EMIT FAILED" $L; then
  cd $AX && bash logs/t1/tool/score.sh /tmp/b9/t1 $T /tmp/b10/r/g/$T 4.0 >> $L 2>&1
  bash logs/t1/tool/heldout.sh /tmp/b9/t1 $T >> $L 2>&1
fi
touch /tmp/b10/r/$T.done
