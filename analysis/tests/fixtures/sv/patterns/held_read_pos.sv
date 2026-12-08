// held_read positive: a register file (cfg) owned by `regs`, written by a bus whenever
// `we` is high, read combinationally by `eng`, which runs a multi-cycle busy FSM.
module hr_regs(input clk, input rst, input we, input [1:0] sel, input [31:0] wdata,
               output reg [31:0] base, output reg [15:0] len);
  always @(posedge clk)
    if (rst) begin base <= 32'd0; len <= 16'd0; end
    else if (we) begin
      if (sel == 2'd0) base <= wdata;
      if (sel == 2'd1) len <= wdata[15:0];
    end
endmodule

module hr_eng(input clk, input rst, input go, input [31:0] base, input [15:0] len,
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

module hr_pos(input clk, input rst, input we, input [1:0] sel, input [31:0] wdata,
              input go, output busy, output [31:0] adr);
  wire [31:0] base; wire [15:0] len;
  hr_regs regs(.clk(clk), .rst(rst), .we(we), .sel(sel), .wdata(wdata), .base(base), .len(len));
  hr_eng  eng(.clk(clk), .rst(rst), .go(go), .base(base), .len(len), .busy(busy), .adr(adr));
endmodule
