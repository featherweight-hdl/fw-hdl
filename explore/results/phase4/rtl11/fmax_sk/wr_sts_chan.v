// fmax (hand): wr_sts_chan is not used (entry handed straight to wr_sts, as lp L7). This file holds the write
// side's copy of the 2-entry skid buffer (= rd_fmax_skid, NOTES.md F1), used on AXIS and W.
// H4 ablation (skids off): wire pass-through, ready and valid combinational.
module wr_fmax_skid #(parameter int W = 8) (
  input  logic         clk,
  input  logic         rst,
  input  logic         in_valid,
  output logic         in_ready,
  input  logic [W-1:0] in_data,
  output logic         out_valid,
  input  logic         out_ready,
  output logic [W-1:0] out_data
);
  assign in_ready  = out_ready;
  assign out_valid = in_valid;
  assign out_data  = in_data;
endmodule
