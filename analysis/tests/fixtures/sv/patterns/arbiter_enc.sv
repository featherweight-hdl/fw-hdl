// registered priority encoders: `top` takes the highest of 4 request bits and does not hold
// its value (a match, priority). Near-misses: `dec` is a constant decode as wide as its
// conditions (2 bits from 2 bits), and `pick` registers data chosen by the request bits.
module arb_enc(input clk, input [3:0] req, input [7:0] a, input [7:0] b,
               output reg [1:0] top, output reg [1:0] dec, output reg [7:0] pick);
  always @(posedge clk)
    if (req[3]) top <= 2'd3;
    else if (req[2]) top <= 2'd2;
    else if (req[1]) top <= 2'd1;
    else top <= 2'd0;
  always @(posedge clk)
    if (req[1]) dec <= 2'd2;
    else if (req[0]) dec <= 2'd1;
    else dec <= 2'd0;
  always @(posedge clk)
    if (req[3]) pick <= a;
    else if (req[2]) pick <= b;
    else if (req[1]) pick <= a ^ b;
    else pick <= 8'd0;
endmodule
