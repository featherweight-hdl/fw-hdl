// arbiter positive: a 4-request round-robin arbiter (encoded 2-bit grant held in `gnt`),
// instantiated twice under one parent (folded into one match), and a wide mux steered by it.
module rr_arb(input clk, input rst_n, input [3:0] req, input advance, output reg [1:0] gnt);
  reg [1:0] nxt;
  always @(*) begin
    nxt = gnt;
    case (gnt)
      2'd0: if (!req[0] | advance) begin
              if (req[1]) nxt = 2'd1; else if (req[2]) nxt = 2'd2;
              else if (req[3]) nxt = 2'd3; end
      2'd1: if (!req[1] | advance) begin
              if (req[2]) nxt = 2'd2; else if (req[3]) nxt = 2'd3;
              else if (req[0]) nxt = 2'd0; end
      2'd2: if (!req[2] | advance) begin
              if (req[3]) nxt = 2'd3; else if (req[0]) nxt = 2'd0;
              else if (req[1]) nxt = 2'd1; end
      default: if (!req[3] | advance) begin
              if (req[0]) nxt = 2'd0; else if (req[1]) nxt = 2'd1;
              else if (req[2]) nxt = 2'd2; end
    endcase
  end
  always @(posedge clk or negedge rst_n)
    if (!rst_n) gnt <= 2'd0; else gnt <= nxt;
endmodule

module arb_pos(input clk, input rst_n, input [3:0] req_a, input [3:0] req_b, input adv,
               input [31:0] d0, input [31:0] d1, input [31:0] d2, input [31:0] d3,
               output reg [31:0] q, output [1:0] gb);
  wire [1:0] ga;
  rr_arb ua(.clk(clk), .rst_n(rst_n), .req(req_a), .advance(adv), .gnt(ga));
  rr_arb ub(.clk(clk), .rst_n(rst_n), .req(req_b), .advance(adv), .gnt(gb));
  always @(*)
    case (ga)
      2'd0: q = d0;
      2'd1: q = d1;
      2'd2: q = d2;
      default: q = d3;
    endcase
endmodule
