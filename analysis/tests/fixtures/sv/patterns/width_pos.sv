// width_conv positives: (1) a barrel shifter (shift by a variable amount); (2) a 32-bit
// word unpacked into a 16-bit half and re-packed with a narrower field (slices of differing
// widths); (3) a 4-bit byte enable fanned out to a 32-bit write mask.
module wp_shift(input clk, input [31:0] d, input [4:0] sh, output reg [31:0] q);
  always @(posedge clk) q <= d << sh;
endmodule

module wp_pack(input clk, input [31:0] w, input [7:0] tag, output reg [23:0] q);
  always @(posedge clk) q <= {w[31:16], tag};
endmodule

module wp_be(input clk, input [3:0] be, input [31:0] d, output reg [31:0] q);
  wire [31:0] m;
  assign m = {{8{be[3]}}, {8{be[2]}}, {8{be[1]}}, {8{be[0]}}};
  always @(posedge clk) q <= (q & ~m) | (d & m);
endmodule

module wp_top(input clk, input [31:0] d, input [4:0] sh, input [7:0] tag, input [3:0] be,
              output [31:0] q0, output [23:0] q1, output [31:0] q2);
  wp_shift us(.clk(clk), .d(d), .sh(sh), .q(q0));
  wp_pack  up(.clk(clk), .w(d), .tag(tag), .q(q1));
  wp_be    ub(.clk(clk), .be(be), .d(d), .q(q2));
endmodule
