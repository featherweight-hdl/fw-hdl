// recurrence near-misses: an 8-bit counter in one block, a plain pipeline register,
// a wide register that only holds its value (self-read through an enable mux), and a
// wide adder whose result is registered but never fed back.
module rec_neg(input clk, input rst, input en, input [31:0] a, input [31:0] b,
               output reg [7:0] cnt8, output reg [31:0] pipe, output reg [31:0] hold,
               output reg [31:0] sum);
  always @(posedge clk)
    if (rst) cnt8 <= 8'd0;
    else cnt8 <= cnt8 + 8'd1;
  always @(posedge clk) pipe <= a;
  always @(posedge clk)
    hold <= en ? a : hold;
  always @(posedge clk) sum <= a + b;
endmodule
