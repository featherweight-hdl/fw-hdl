#!/bin/bash
# 15.3a: T* 4.8 loop with channel realization as one move class (refine_axi.py REAL / realize_moves),
# incl. 0c moves (cstate:<mod>.<port>).  Run from the repo root in chunks; log /tmp/b14/l1b.txt.
export T1_CAP=400
TS=4.8 MI=110 timeout 580 bash explore/results/phase4/runs14/cyc141b.sh 3
