// held_read near-misses: (1) the owner's writes are gated by the engine's busy flag;
// (2) an ungated bundle that is only 16 bits wide.
module hn_regs(input clk, input rst, input we, input busy, input [31:0] wdata,
               output reg [31:0] base, output reg [15:0] len);
  always @(posedge clk)
    if (rst) begin base <= 32'd0; len <= 16'd0; end
    else if (we && !busy) begin base <= wdata; len <= wdata[15:0]; end
endmodule

module hn_small(input clk, input rst, input we, input [15:0] wdata, output reg [15:0] len);
  always @(posedge clk)
    if (rst) len <= 16'd0;
    else if (we) len <= wdata;
endmodule

module hn_eng(input clk, input rst, input go, input [31:0] base, input [15:0] len,
              output reg busy, output reg [31:0] adr);
  reg [15:0] n;
  always @(posedge clk)
    if (rst) begin busy <= 1'b0; n <= 16'd0; adr <= 32'd0; end
    else if (!busy && go) begin busy <= 1'b1; n <= 16'd0; end
    else if (busy) begin
      adr <= base + {16'd0, n};
      n <= n + 16'd1;
      if (n == len) busy <= 1'b0;
    end
endmodule

module hr_neg(input clk, input rst, input we, input [31:0] wdata, input go,
              output busy_a, output busy_b, output [31:0] adr_a, output [31:0] adr_b);
  wire [31:0] base; wire [15:0] len, len_b;
  hn_regs  regs(.clk(clk), .rst(rst), .we(we), .busy(busy_a), .wdata(wdata), .base(base), .len(len));
  hn_eng   ea(.clk(clk), .rst(rst), .go(go), .base(base), .len(len), .busy(busy_a), .adr(adr_a));
  hn_small sm(.clk(clk), .rst(rst), .we(we), .wdata(wdata[15:0]), .len(len_b));
  hn_eng   eb(.clk(clk), .rst(rst), .go(go), .base(wdata), .len(len_b), .busy(busy_b), .adr(adr_b));
endmodule
