// fixed_delay + multi_writer near misses: a valid pipeline (each stage's valid gates its
// data: a tap), an edge detector (one stage), a 2-flop synchronizer on a top input; a
// register with two writers in one block (if/else priority owns it) and a memory written
// from two blocks that one select orders.
module fn_dly(input clk, input go, input v_in, input [7:0] din, output reg [7:0] q,
              output edge_o);
  reg start, start_r, v1, v2;
  reg [7:0] d1, d2;
  always @(posedge clk) start <= go & !start;
  always @(posedge clk) start_r <= start;
  assign edge_o = start & !start_r;
  always @(posedge clk) v1 <= start;
  always @(posedge clk) v2 <= v1;
  always @(posedge clk) if (v1) d1 <= din;
  always @(posedge clk) if (v2) d2 <= d1;
  always @(posedge clk) if (v2) q <= d2;
endmodule

module fn_sync(input clk, input async_i, output reg flag);
  reg m1, m2;
  always @(posedge clk) m1 <= async_i;
  always @(posedge clk) m2 <= m1;
  always @(posedge clk) flag <= m2;
endmodule

module fn_mw(input clk, input sel, input a_we, input b_we, input [1:0] a_adr,
             input [1:0] b_adr, input [7:0] a_d, input [7:0] b_d, output [7:0] y);
  reg [7:0] st;
  reg [7:0] mem [0:3];
  always @(posedge clk) if (a_we) st <= a_d; else if (b_we) st <= b_d;
  always @(posedge clk) if (sel & a_we) mem[a_adr] <= a_d;
  always @(posedge clk) if (!sel & b_we) mem[b_adr] <= b_d;
  assign y = st ^ mem[a_adr];
endmodule

module fn_top(input clk, input go, input v_in, input [7:0] din, output [7:0] q,
              output edge_o, input async_i, output flag, input sel, input a_we, input b_we,
              input [1:0] a_adr, input [1:0] b_adr, input [7:0] a_d, input [7:0] b_d,
              output [7:0] y);
  fn_dly  ud(.clk(clk), .go(go), .v_in(v_in), .din(din), .q(q), .edge_o(edge_o));
  fn_sync us(.clk(clk), .async_i(async_i), .flag(flag));
  fn_mw   um(.clk(clk), .sel(sel), .a_we(a_we), .b_we(b_we), .a_adr(a_adr), .b_adr(b_adr),
             .a_d(a_d), .b_d(b_d), .y(y));
endmodule
