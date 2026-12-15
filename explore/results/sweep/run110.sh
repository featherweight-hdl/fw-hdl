#!/bin/bash
# 1.10 held-out widths: F2 only (fit uses F2 medians). Resumable (DB cache).
# mulN 24 dropped: one sky130 synth of a 24-bit multiplier took >10 min (stop rule ~1 h).
cd "$(dirname "$0")/../../.."
S=explore/results/sweep
for pdk in sky130hd:1500 asap7:400; do
  p=${pdk%%:*}; ps=${pdk##*:}
  for dw in addN:24 addN:48 mulN:12; do
    d=${dw%%:*}; w=${dw##*:}
    out=$S/${d}_${p}_${ps}_w${w}
    [ -f $out.json ] && continue
    python -m zuspec.synth.explore.sweep --db explore/db/explore.sqlite --flow examples/explore/rungs \
      --design $d --pdk $p --period $ps --no-f3 --fix WIDTH=$w --json $out.json > $out.log 2>&1
  done
done
