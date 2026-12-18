#!/bin/bash
# 15.1: T* loops with the near-miss rule (--near: a "misses T*" move within 0.25 ns of its ask whose port is on none
# of its run's 40 worst STA paths is held and retried combined with the next such move, own ask if cycles drift).
# Run in chunks (each ~10 min); before the final clean replay restore runs14/points.jsonl from runs15/points_pre151.jsonl.
export T1_CAP=400
cd /packets/featherweight-hdl/fw-hdl-gpform
TS=${TS:-4.0} NEAR=1 MI=${MI:-60} timeout 590 bash explore/results/phase4/runs14/cyc141b.sh ${1:-3}
