# Trace fixtures

## handshake.vcd

Icarus Verilog run of `handshake_tb.sv` (this directory) around `../sv/handshake.sv`:
40 cycles, 10 ns clock; p0/c0 (registered producer, holds data) and p1/c1 (producer that
overwrites data under stall). Regenerate from this directory:

    ../../../../packages/iverilog/bin/iverilog -g2012 -o /tmp/hs.vvp handshake_tb.sv ../sv/handshake.sv
    ../../../../packages/iverilog/bin/vvp -n /tmp/hs.vvp

Expected counts (`test_traces.py`): p0 41 edges, 19 fires, 16 stalls in 16 episodes, data held
on every stall; p1 14 stalls, 13 with data changed. The `$date` line differs per run.

## wb_dma_ref_smoke.vcd.gz

wb_dma (`u0` of the S5 reference bench `tests/ref/wb_dma_ref_tb.sv`, parameters as
`test_frontend_load.py` `WB_DMA_PARAMS`) running `+test=pt01_wr`, built outside S5 with
Verilator 5.055 by `analysis/flows/wb_dma/ref_vcd.sh` (same files and options as S5
`tests/ref/flow.yaml` `ref-bench-img`, plus `--trace-vcd` and `+define+WB_DMA_TB_VCD`).
S5 `/packets/featherweight-ip/fw-wb-dma-s5` at commit c8b9067; wb_dma package 5612633.
Whole run (754 us, 10ps timescale, 75384 clock edges), 12 MB raw, trimmed by
`analysis/flows/wb_dma/trim_vcd.py` to clock, reset, the Wishbone/DMA/irq control ports
and every signal of the model's 5 handshakes (446 KB gzipped). Regenerate from the repo
root with IVPM_PACKAGES set:

    analysis/flows/wb_dma/ref_vcd.sh /tmp/wbvcd pt01_wr
    python analysis/flows/wb_dma/trim_vcd.py /tmp/wbvcd/wb_dma_ref.vcd \
        analysis/tests/fixtures/traces/wb_dma_ref_smoke.vcd.gz

Expected (`test_traces.py`): 75384 cycles, no X; the 5 handshakes are register-file write
enables whose `valid` (pause_req, channel int) never rises in pt01_wr, so none is observed.
