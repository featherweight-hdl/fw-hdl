// recurrence positives: accumulator, 16-bit counter, feedback through two comb blocks.
module acc16(input clk, input rst, input en, input [15:0] din, output reg [15:0] acc);
  always @(posedge clk)
    if (rst) acc <= 16'd0;
    else if (en) acc <= acc + din;
endmodule

module cnt16(input clk, input rst, input inc, output [15:0] q);
  reg  [15:0] count;
  wire [15:0] nxt;
  assign nxt = count + 16'd1;
  always @(posedge clk)
    if (rst) count <= 16'd0;
    else if (inc) count <= nxt;
  assign q = count;
endmodule

// 4-bit LFSR-like feedback through two comb blocks (no arithmetic).
module fb2(input clk, input rst, output reg [3:0] s);
  wire t1, t2;
  assign t1 = s[3] ^ s[2];
  assign t2 = t1 ^ s[0];
  always @(posedge clk)
    if (rst) s <= 4'd1;
    else s <= {s[2:0], t2};
endmodule

module rec_pos(input clk, input rst, input en, input [15:0] din,
               output [15:0] acc, output [15:0] q, output [3:0] s);
  acc16 a(.clk(clk), .rst(rst), .en(en), .din(din), .acc(acc));
  cnt16 c(.clk(clk), .rst(rst), .inc(en), .q(q));
  fb2   f(.clk(clk), .rst(rst), .s(s));
endmodule
