#!/bin/bash
# Sim-check mulN configs directly (no variant copies). Usage:
#   mulN_tb_all.sh WIDTH [PPG..] ; prints one line per config, PASS/FAIL.
# Runs 8 in parallel. Uses designs/mulN/tb/tb.v with a wrapper DUT.
W=${1:-16}
d=/packets/featherweight-hdl/fw-hdl-gpform/examples/explore/rungs/designs/mulN
run1() {
  W=$1 P=$2 R=$3 F=$4 S=$5 d=$6
  t=$(mktemp -d)
  cat > $t/w.v <<V
module mulT(input clk, input [$W-1:0] a, input [$W-1:0] b, output [2*$W-1:0] p);
  mulN #(.WIDTH($W), .PPG("$P"), .RED("$R"), .FINAL("$F"), .STAGES($S)) u(.clk(clk), .a(a), .b(b), .p(p));
endmodule
V
  if iverilog -g2012 -DDUT=mulT -DP_WIDTH=$W -DP_STAGES=$S -o $t/sim $d/tb/tb.v $d/mulN.v $t/w.v 2>$t/err; then
    r=$(vvp -n $t/sim | grep -E '^(PASS|FAIL)')
  else r="ELAB $(head -c 200 $t/err | tr '\n' ' ')"; fi
  echo "W=$W $P $R $F S=$S $r"; rm -rf $t
}
export -f run1
for P in and booth4; do for R in array wallace dadda; do for F in ripple ks bk sklansky; do for S in 0 1 2 3 4 5; do
  echo $W $P $R $F $S $d; done; done; done; done | xargs -P 8 -L1 bash -c 'run1 "$@"' _
