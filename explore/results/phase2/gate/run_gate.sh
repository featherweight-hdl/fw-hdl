#!/bin/bash
# Gate 2.0: synthesise one config at several periods, keep netlist/stat/log.
cd /packets/featherweight-hdl/fw-hdl-gpform/examples/explore/rungs
OUT=/packets/featherweight-hdl/fw-hdl-gpform/explore/results/phase2/gate
run() { d=$1; pdk=$2; p=$3; tag=${d}_${pdk}_${p}
  ov=""; [ $pdk = asap7 ] && ov="--override rungs.pdk=rungs.pdk_asap7"
  dfm run synth $ov -D rungs.design=$d -D rungs.clock_period_ps=$p > $OUT/$tag.dfm.log 2>&1
  R=rundir/rungs.synth
  cp $R/results/1_2_yosys.v $OUT/$tag.v; cp $R/reports/synth_stat.txt $OUT/$tag.stat
  cp $R/results/clock_period.txt $OUT/$tag.period; cp $R/1_2_synth.log $OUT/$tag.synth.log
  echo "$tag $(md5sum < $OUT/$tag.v | cut -c1-8) $(grep -i 'chip area' $OUT/$tag.stat | tail -1)"
}
for p in 1000 4000 25000; do run addN__v69e35bce sky130hd $p; done
for p in 100 315 2000; do run addN__v69e35bce asap7 $p; done
for p in 500 1600 10000; do run mulN__v649f4c1c sky130hd $p; done
for p in 80 200 1250; do run mulN__v649f4c1c asap7 $p; done
