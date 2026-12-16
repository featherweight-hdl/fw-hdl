#!/bin/bash
# ctl_des_f2.sh: batch 9.3d. F2 (synth + STA) of cdes_{global,valid,none,credit} on sky130hd @4000 ps and
# asap7 @1000 ps; qor.json of each copied to explore/results/phase4/ctl_des/<stall>_<pdk>.json (~20 s/run).
# Run under direnv from the repo root. Shared rundir: no other tool job at the same time.
cd /packets/featherweight-hdl/fw-hdl-gpform
O=explore/results/phase4/ctl_des; mkdir -p $O
for job in "sky130hd 4000" "asap7 1000"; do
  set -- $job; pdk=$1; p=$2
  ov=; [ $pdk = asap7 ] && ov="--override rungs.pdk=rungs.pdk_asap7"
  for st in global valid none credit; do
    (cd examples/explore/rungs && dfm run f2 $ov -D design=cdes_$st -D rungs.clock_period_ps=$p) > $O/${st}_$pdk.log 2>&1
    cp examples/explore/rungs/rundir/rungs.f2/qor.json $O/${st}_$pdk.json
    echo "$st $pdk exit $?"
  done
done
