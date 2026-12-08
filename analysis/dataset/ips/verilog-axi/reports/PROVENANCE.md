# verilog-axi reports

Produced 2026-12-08 by `analysis/flows/verilog_axi/ref_reports.sh axi_dma <outdir>`
(`AXI_RTL=<verilog-axi>/rtl`, commit 516bd5d), then `gzip -9n`. Not trimmed.

- Yosys `read_slang -D SYNTHESIS --ignore-timing`, all of `rtl/*.v`, top `axi_dma`, default
  parameters; `synth -flatten`, `dfflibmap`, `abc -D 10000 -liberty`, sky130hd
  `sky130_fd_sc_hd__tt_025C_1v80.lib`. No buffering or resizing, so high-fanout nets
  dominate the absolute slack.
- OpenSTA 3.2.0: `ref.sdc` (10 ns on `clk`, I/O delays 2 ns on a virtual clock),
  `report_checks -path_delay max -group_path_count 100 -endpoint_path_count 1`,
  `report_wns`, `report_tns`, `report_clock_min_period`; `ref_regs.txt` maps each flop to
  its RTL register net.
- Area: hierarchy kept, `stat -liberty`.
- `axi_crossbar` and `axi_adapter` do not elaborate in yosys-slang (initial-block parameter
  checks), so they have no reports.
