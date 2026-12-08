// fixed_delay + multi_writer positives: (1) a start pulse copied through three registers
// with no taps, the last sampled by a done flag (fixed_delay, N=3); (2) a register assigned
// from two always blocks and a memory written from two blocks, no common guard (multi_writer).
module fp_dly(input clk, input rst, input go, input [7:0] din, output reg done,
              output reg [7:0] q);
  reg start, s1, s2, s3;
  always @(posedge clk) start <= go & !done;
  always @(posedge clk) s1 <= start;
  always @(posedge clk) s2 <= s1;
  always @(posedge clk) s3 <= s2;
  always @(posedge clk or posedge rst)
    if (rst) done <= 1'b0; else if (s3) done <= 1'b1; else if (start) done <= 1'b0;
  always @(posedge clk) if (start) q <= din;
endmodule

module fp_mw(input clk, input a_we, input b_we, input [1:0] a_adr, input [1:0] b_adr,
             input [7:0] a_d, input [7:0] b_d, output [7:0] y);
  reg [7:0] st;
  reg [7:0] mem [0:3];
  always @(posedge clk) if (a_we) st <= a_d;
  always @(posedge clk) if (b_we) st <= b_d;
  always @(posedge clk) if (a_we) mem[a_adr] <= a_d;
  always @(posedge clk) if (b_we) mem[b_adr] <= b_d;
  assign y = st ^ mem[a_adr];
endmodule

module fp_top(input clk, input rst, input go, input [7:0] din, output done, output [7:0] q,
              input a_we, input b_we, input [1:0] a_adr, input [1:0] b_adr, input [7:0] a_d,
              input [7:0] b_d, output [7:0] y);
  fp_dly ud(.clk(clk), .rst(rst), .go(go), .din(din), .done(done), .q(q));
  fp_mw  um(.clk(clk), .a_we(a_we), .b_we(b_we), .a_adr(a_adr), .b_adr(b_adr), .a_d(a_d),
            .b_d(b_d), .y(y));
endmodule
