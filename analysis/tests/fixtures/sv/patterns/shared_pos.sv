// replicated_logic + shared_state positives: (1) three copies of a stateful cell make up
// all of their parent (replicated_logic, bits measure); (2) a register written from two
// always blocks that both read a select (shared_state guarded); (3) a register file whose
// one write block takes a bus decode (register in sibling ubus) and, at lower priority, an
// engine's write-back strobe (register in sibling ueng) (shared_state cross_module).
module sp_cell(input clk, input [7:0] d, output reg [7:0] q);
  always @(posedge clk) q <= q + d;
endmodule

module sp_rep(input clk, input [7:0] d, output [7:0] y);
  wire [7:0] q0, q1, q2;
  sp_cell c0(.clk(clk), .d(d), .q(q0));
  sp_cell c1(.clk(clk), .d(q0), .q(q1));
  sp_cell c2(.clk(clk), .d(q1), .q(q2));
  assign y = q2;
endmodule

module sp_g(input clk, input sel, input b_we, input [7:0] a, input [7:0] b,
            output reg [7:0] st);
  always @(posedge clk) if (sel) st <= a;
  always @(posedge clk) if (!sel && b_we) st <= b;
endmodule

module sp_bus(input clk, input cyc, input [1:0] adr, output reg we_a);
  always @(posedge clk) we_a <= cyc && adr == 2'd1;
endmodule

module sp_eng(input clk, input done, output reg we_b);
  always @(posedge clk) we_b <= done;
endmodule

module sp_rf(input clk, input rst, input we_a, input we_b, input [7:0] da, input [7:0] db,
             output reg [7:0] r);
  always @(posedge clk or posedge rst)
    if (rst) r <= 8'd0;
    else if (we_a) r <= da;
    else if (we_b) r <= db;
endmodule

module sp_top(input clk, input rst, input [7:0] d, output [7:0] y, input sel, input b_we,
              input [7:0] a, input [7:0] b, output [7:0] st, input cyc, input [1:0] adr,
              input done, output [7:0] r);
  wire we_a, we_b;
  sp_rep urep(.clk(clk), .d(d), .y(y));
  sp_g   ug(.clk(clk), .sel(sel), .b_we(b_we), .a(a), .b(b), .st(st));
  sp_bus ubus(.clk(clk), .cyc(cyc), .adr(adr), .we_a(we_a));
  sp_eng ueng(.clk(clk), .done(done), .we_b(we_b));
  sp_rf  urf(.clk(clk), .rst(rst), .we_a(we_a), .we_b(we_b), .da(a), .db(b), .r(r));
endmodule
