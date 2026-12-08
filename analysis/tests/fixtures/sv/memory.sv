// M1f fixture: a memory written from two always blocks, a black box, and a
// parameter override that changes a width.
module bbox (input clk, input [7:0] d, output [7:0] q);
endmodule

module mem2w #(parameter W = 8, parameter D = 16) (
  input clk, input we_a, input we_b,
  input [3:0] addr_a, input [3:0] addr_b, input [3:0] raddr,
  input [W-1:0] din_a, input [W-1:0] din_b,
  output [W-1:0] dout_c, output reg [W-1:0] dout_s);
  reg [W-1:0] mem [0:D-1];
  always @(posedge clk) if (we_a) mem[addr_a] <= din_a;
  always @(posedge clk) if (we_b) mem[addr_b] <= din_b;
  assign dout_c = mem[raddr];
  always @(posedge clk) dout_s <= mem[raddr];
endmodule

module memtop (input clk, input we_a, input we_b, input [3:0] aa, input [3:0] ab,
               input [3:0] ra, input [11:0] da, input [11:0] db,
               output [11:0] qc, output [11:0] qs, output [7:0] bq);
  mem2w #(.W(12)) m (.clk(clk), .we_a(we_a), .we_b(we_b), .addr_a(aa), .addr_b(ab),
                     .raddr(ra), .din_a(da), .din_b(db), .dout_c(qc), .dout_s(qs));
  bbox b (.clk(clk), .d(da[7:0]), .q(bq));
endmodule
