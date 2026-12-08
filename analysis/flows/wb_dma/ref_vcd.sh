#!/bin/bash
# VCD of wb_dma (u0) from the S5 reference bench, built outside S5 with Verilator
# (docs/design/rtl-analysis-plan.md section 6 step 5). S5 is only read.
#   ref_vcd.sh <outdir> [test]          (IVPM_PACKAGES set; test default pt01_wr)
#   FW_WB_DMA_ROOT=<S5 checkout>        (default /packets/featherweight-ip/fw-wb-dma-s5)
# Same files and options as S5 tests/ref/flow.yaml ref-bench-img (+ --trace-vcd and
# +define+WB_DMA_TB_VCD). Build ~2-3 min, pt01_wr run ~20 s, 12 MB VCD.
# Then: python3 trim_vcd.py <outdir>/wb_dma_ref.vcd <fixture>.vcd.gz
set -euo pipefail
OUT=$(mkdir -p "$1" && cd "$1" && pwd)
TEST=${2:-pt01_wr}
S5=${FW_WB_DMA_ROOT:-/packets/featherweight-ip/fw-wb-dma-s5}
R=$IVPM_PACKAGES/wb_dma/rtl/verilog
B=$IVPM_PACKAGES/wb_dma/bench/verilog
T=$S5/tests/ref
cd "$OUT"
"$IVPM_PACKAGES/verilator/bin/verilator" --binary --timing +1364-2001ext+v --no-assert \
  -Wno-fatal -Wno-lint -Wno-style --top-module wb_dma_ref_tb --trace-vcd -j 8 \
  -I"$R" -I"$B" -I"$T" "+define+WB_DMA_TB_VCD=\"$OUT/wb_dma_ref.vcd\"" \
  $(ls "$R"/wb_dma_*.v | grep -v wb_dma_defines.v) "$B/wb_mast_model.v" \
  "$T/wb_mem_tgt.sv" "$T/wb_dma_bench_mon.sv" "$T/wb_dma_trace.sv" "$T/wb_dma_ref_tb.sv" \
  > build.log 2>&1
obj_dir/Vwb_dma_ref_tb "+test=$TEST" > run.log 2>&1
grep -q "PASS: $TEST" run.log
( cd "$S5" && git rev-parse --short HEAD ) > s5_commit.txt
echo "ref_vcd: $OUT/wb_dma_ref.vcd ($TEST, S5 $(cat s5_commit.txt))"
