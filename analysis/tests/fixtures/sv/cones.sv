module child(input clk, input [7:0] a, input [7:0] b, output [7:0] y, output [7:0] z);
  wire [7:0] t;
  reg [7:0] r;
  assign t = a + b;
  assign y = t ^ a;
  always @(posedge clk) r <= a;
  assign z = r;
endmodule

module cones(input clk, input [7:0] i0, input [7:0] i1, output [7:0] o);
  reg [7:0] q0, q1, q2;
  wire [7:0] cy, cz, m;
  always @(posedge clk) begin q0 <= i0; q1 <= i1; end
  child u(.clk(clk), .a(q0), .b(q1 & i0), .y(cy), .z(cz));
  assign m = cy | cz;
  always @(posedge clk) q2 <= m + 8'd1;
  assign o = q2;
endmodule
