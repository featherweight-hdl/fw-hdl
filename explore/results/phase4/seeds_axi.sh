#!/bin/bash
# 11.0 noise floor: sta.sh (yosys synth+abc -D, OpenROAD repair; no placement, so no seed) on fixed RTL at
# perturbed targets. Usage: seeds_axi.sh [out dir=/tmp/b11/seeds]. Resumable: skips runs with a row in rows.txt.
# Rows: <design> <target ns> <rep> period_min <ns> area <um2>. Writes <out>.done at the end.
R=$(cd "$(dirname "$0")" && pwd)/rtl11; AX=/packets/featherweight-ip/fw-verilog-axi
O=${1:-/tmp/b11/seeds}; mkdir -p "$O"; touch "$O/rows.txt"; rm -f "$O.done"
cd $AX
for d in g10s fmax_sk glib4 g10abc; do
  GP=""; grep -q '^interface rv_if' $R/$d/*_types_pkg.v && GP="-D RV_IF_NO_ASSERT"
  for run in "4.0 b" ${TGTS:-3.0 3.1 3.2 3.3 3.4 3.5 3.6 3.7 3.8 3.9 4.0 4.1 4.2 4.3 4.4 4.5 4.6 4.7 4.8 4.9 5.0}; do
    ns=${run% *}; rep=a; [ "$run" != "$ns" ] && rep=${run#* }
    grep -q "^$d $ns $rep " "$O/rows.txt" && continue
    S="$O/${d}_${ns}_$rep"; rm -rf "$S"
    PLATFORM=sky130hd GPARAMS="$GP" direnv exec . bash -c "arch/axi_dma/hand/sta.sh $R/$d $S $ns" > "$S.log" 2>&1
    PM=$(grep -m1 'period_min =' "$S.log" | sed 's/.*period_min = \([^ ]*\).*/\1/')
    DA=$(grep -m1 'Design area' "$S/buf.log" 2>/dev/null | sed 's/.*Design area \([0-9.]*\).*/\1/')
    echo "$d $ns $rep period_min ${PM:-nan} area ${DA:-nan}" >> "$O/rows.txt"
  done
done
touch "$O.done"
