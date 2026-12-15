// T1 benchmark: 16x16 unsigned multiplier (behavioural '*', the synthesis
// tool picks the structure) in the registered-I/O harness: a, b and p are
// registered on clk.
module mul16 (
  input  wire        clk,
  input  wire [15:0] a,
  input  wire [15:0] b,
  output reg  [31:0] p
);
  reg [15:0] a_q, b_q;
  always @(posedge clk) begin
    a_q <= a; b_q <= b;
    p   <= a_q * b_q;
  end
endmodule
