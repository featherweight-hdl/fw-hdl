// replicated_logic + shared_state near misses: (1) one copy of a cell (no group), and two
// small copies under a parent whose own state is much wider (below MIN_FRACTION); (2) a
// register written from two always blocks with no common guard (multi_writer, not shared);
// (3) a register file whose two write enables both come from one agent (sibling ubus).
module sn_cell(input clk, input d, output reg q);
  always @(posedge clk) q <= d;
endmodule

module sn_one(input clk, input d, output q);
  sn_cell c0(.clk(clk), .d(d), .q(q));
endmodule

module sn_big(input clk, input [31:0] d, output [31:0] y);
  reg [31:0] w0, w1;
  wire q0, q1;
  always @(posedge clk) begin w0 <= d; w1 <= w0; end
  sn_cell c0(.clk(clk), .d(d[0]), .q(q0));
  sn_cell c1(.clk(clk), .d(q0), .q(q1));
  assign y = w1 ^ {31'd0, q1};
endmodule

module sn_mw(input clk, input a_we, input b_we, input [7:0] a, input [7:0] b,
             output reg [7:0] st);
  always @(posedge clk) if (a_we) st <= a;
  always @(posedge clk) if (b_we) st <= b;
endmodule

module sn_bus(input clk, input cyc, input [1:0] adr, output reg we_a, output reg we_b);
  always @(posedge clk) begin
    we_a <= cyc && adr == 2'd1;
    we_b <= cyc && adr == 2'd2;
  end
endmodule

module sn_rf(input clk, input rst, input we_a, input we_b, input [7:0] da, input [7:0] db,
             output reg [7:0] r);
  always @(posedge clk or posedge rst)
    if (rst) r <= 8'd0;
    else if (we_a) r <= da;
    else if (we_b) r <= db;
endmodule

module sn_top(input clk, input rst, input d, output q, input [31:0] dw, output [31:0] y,
              input a_we, input b_we, input [7:0] a, input [7:0] b, output [7:0] st,
              input cyc, input [1:0] adr, output [7:0] r);
  wire we_a, we_b;
  sn_one  uone(.clk(clk), .d(d), .q(q));
  sn_big  ubig(.clk(clk), .d(dw), .y(y));
  sn_mw   umw(.clk(clk), .a_we(a_we), .b_we(b_we), .a(a), .b(b), .st(st));
  sn_bus  ubus(.clk(clk), .cyc(cyc), .adr(adr), .we_a(we_a), .we_b(we_b));
  sn_rf   urf(.clk(clk), .rst(rst), .we_a(we_a), .we_b(we_b), .da(a), .db(b), .r(r));
endmodule
