// width_conv near misses: (1) a shift by a constant (wiring, not a converter); (2) a
// concatenation of whole signals (no slice); (3) equal-width byte swap (slices of one width);
// (4) a single replication of one bit (sign extension, not a lane fan-out).
module wn_top(input clk, input [31:0] d, input [7:0] a, input [7:0] b, input s,
              output reg [31:0] q0, output reg [15:0] q1, output reg [31:0] q2,
              output reg [15:0] q3);
  always @(posedge clk) q0 <= d << 4;
  always @(posedge clk) q1 <= {a, b};
  always @(posedge clk) q2 <= {d[7:0], d[15:8], d[23:16], d[31:24]};
  always @(posedge clk) q3 <= {{8{a[7]}}, a};
endmodule
