#!/bin/bash
# 10.3b fresh evaluation: emit -> AX score.sh -> heldout.sh.  nohup bash refine_axi_eval.sh <tag> [gform_emit flags..]
# (~10 min; log /tmp/b10/r/<tag>.log, flag /tmp/b10/r/<tag>.done).  Run dir /tmp/b9/t1/<tag>.
# 13.0: a tag ending _<N>p<M> (refine_axi.py --target N.M) scores at N.M ns into /tmp/b13/t1 instead.
T=$1; shift
R=/packets/featherweight-hdl/fw-hdl-gpform; AX=/packets/featherweight-ip/fw-verilog-axi
NS=4.0; RDIR=/tmp/b9/t1
if [[ $T =~ _([0-9]+)p([0-9]+)$ ]]; then NS=${BASH_REMATCH[1]}.${BASH_REMATCH[2]}; RDIR=/tmp/b13/t1; fi
mkdir -p /tmp/b10/r/g; L=/tmp/b10/r/$T.log; rm -f /tmp/b10/r/$T.done
cd $R && direnv exec . python -I explore/results/phase4/gform_emit.py /tmp/b10/r/g/$T "$@" > $L 2>&1 || echo "EMIT FAILED" >> $L
if ! grep -q "EMIT FAILED" $L; then
  cd $AX && bash logs/t1/tool/score.sh $RDIR $T /tmp/b10/r/g/$T $NS >> $L 2>&1
  bash logs/t1/tool/heldout.sh $RDIR $T >> $L 2>&1
fi
touch /tmp/b10/r/$T.done
