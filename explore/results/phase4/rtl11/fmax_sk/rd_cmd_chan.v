// fmax (hand): 2-entry skid buffer, registered in_ready and out_valid (NOTES.md F1). Used on R and AXIS.
// The cmd slot itself lives in rd_data.
// H4 ablation (skids off): wire pass-through, ready and valid combinational.
module rd_fmax_skid #(parameter int W = 8) (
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
