// Verilog-2001 source with a port named `int` (a SystemVerilog keyword).
module old_kw #(parameter W = 4) (input clk, input [W-1:0] int, output reg [W-1:0] q);
  always @(posedge clk) q <= int;
endmodule
