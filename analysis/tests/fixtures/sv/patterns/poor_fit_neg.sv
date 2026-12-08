// mmio_regfile + glue near-misses: (1) four registers loaded from din, each by its own 1-bit
// load strobe (no address decode); (2) three address-decoded registers and no read mux;
// (3) a stateless helper that writes 64 bits (too big for glue); (4) a 1-bit flop.
module pn_ld(input clk, input [3:0] ld, input [31:0] din,
             output reg [31:0] a, output reg [31:0] b, output reg [31:0] c, output reg [31:0] e);
  always @(posedge clk) if (ld[0]) a <= din;
  always @(posedge clk) if (ld[1]) b <= din;
  always @(posedge clk) if (ld[2]) c <= din;
  always @(posedge clk) if (ld[3]) e <= din;
endmodule

module pn_rf3(input clk, input we, input [3:0] adr, input [31:0] din,
              output reg [31:0] a, output reg [31:0] b, output reg [31:0] c);
  always @(posedge clk) if (we && adr == 4'h0) a <= din;
  always @(posedge clk) if (we && adr == 4'h1) b <= din;
  always @(posedge clk) if (we && adr == 4'h2) c <= din;
endmodule

module pn_wide(input [63:0] x, output [63:0] y);
  assign y = ~x;
endmodule

module pn_flop(input clk, input d, output reg q);
  always @(posedge clk) q <= d;
endmodule

module pf_neg(input clk, input we, input [3:0] ld, input [3:0] adr, input [31:0] din,
              output [31:0] a, output [31:0] b, output [31:0] c, output [31:0] e,
              output [31:0] f, output [31:0] g, output [31:0] h, output [63:0] y, output q);
  pn_ld   ul(.clk(clk), .ld(ld), .din(din), .a(a), .b(b), .c(c), .e(e));
  pn_rf3  ur(.clk(clk), .we(we), .adr(adr), .din(din), .a(f), .b(g), .c(h));
  pn_wide uw(.x({a, b}), .y(y));
  pn_flop uf(.clk(clk), .d(we), .q(q));
endmodule
