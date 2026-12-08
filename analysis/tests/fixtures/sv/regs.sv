module regs(input clk, input rst_n, input srst, input [3:0] d, input en, input [1:0] sel,
            output reg [3:0] q, output reg [3:0] s, output [3:0] w, output reg [3:0] c,
            output reg l, output reg [3:0] m, output reg [3:0] k, output reg bad);
  // async active-low reset
  always @(posedge clk or negedge rst_n) if (!rst_n) q <= 0; else if (en) q <= d;
  // sync active-high reset
  always @(posedge clk) if (srst) s <= 4'h0; else s[1:0] <= d[1:0];
  assign w = q ^ s;
  // comb with default first: no latch
  always @(*) begin c = 4'h0; if (en) c = d; end
  // incomplete if: latch
  always @* if (en) l = d[0];
  // full case with default: comb
  always @* case (sel) 2'd0: m = d; 2'd1: m = ~d; default: m = 4'h0; endcase
  // no reset
  always_ff @(posedge clk) k <= d;
  // driven from seq and comb: error
  always @(posedge clk) bad <= en;
  always @* bad = en;
endmodule
