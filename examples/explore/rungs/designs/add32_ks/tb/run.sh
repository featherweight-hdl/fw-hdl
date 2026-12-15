#!/bin/bash
# Run the self-checking testbench with iverilog. Usage: tb/run.sh (from anywhere)
set -e
d=$(cd "$(dirname "$0")/.." && pwd); n=$(basename "$d")
out=$(mktemp -d)
iverilog -g2012 -DDUT=$n -o "$out/sim" "$d/tb/tb.v" "$d/$n.v"
vvp -n "$out/sim" | tee "$out/log"
rm -rf "$out"
