module leaf #(parameter W=4) (input logic clk, input [W-1:0] a, output reg [W-1:0] q, inout wire [1:0] io);
endmodule
module mid #(parameter W=2) (input clk, input [W-1:0] a, output [W-1:0] q);
  leaf #(.W(W*2)) u_leaf (.clk(clk), .a({a,a}), .q());
  leaf u_arr[1:0] (.clk(clk), .a(4'h0), .q(), .io());
  generate if (W>1) begin : g
    leaf #(.W(3)) u_g (.clk(clk), .a(3'h0), .q(), .io());
  end endgenerate
endmodule
module bb(input x); endmodule
module top; logic c; mid #(.W(3)) u_mid(.clk(c), .a(3'b0), .q()); bb u_bb(.x(c)); endmodule
