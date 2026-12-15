#!/bin/bash
# 2.4 live study; resumable: rerun the same command.
cd /packets/featherweight-hdl/fw-hdl-gpform
direnv exec . python -m zuspec.synth.explore.study --db explore/db/explore.sqlite run --name live24 --design mulN --pdk sky130hd --period 3200 --fix WIDTH=16 --algorithm descent --seed 0 -k 3
echo "exit $?" 
