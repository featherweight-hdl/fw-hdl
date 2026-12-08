// arbiter / wide_mux near misses.
module arb_neg(input clk, input rst_n, input start, input stop, input [1:0] flag,
               input [3:0] req, input [1:0] sel, input [1:0] rsel,
               input [31:0] d0, input [31:0] d1, input [31:0] d2, input [31:0] d3,
               input [7:0] b0, input [7:0] b1, input [7:0] b2, input [7:0] b3,
               output reg [1:0] st, output reg [7:0] cnt, output reg [1:0] penc,
               output reg [31:0] qa, output reg [31:0] qb, output reg [7:0] qc);
  // FSM on scalar inputs: no request vector
  always @(posedge clk or negedge rst_n)
    if (!rst_n) st <= 0;
    else if (start) st <= 2'd1;
    else if (stop) st <= 2'd0;
  // counter steered by two flag bits: 8 bits is too wide for a 2-request grant
  always @(posedge clk or negedge rst_n)
    if (!rst_n) cnt <= 0;
    else if (flag[0]) cnt <= cnt + 8'd1;
    else if (flag[1]) cnt <= 8'd0;
  // comb priority encoder with no grant register
  always @(*)
    if (req[0]) penc = 0; else if (req[1]) penc = 1; else if (req[2]) penc = 2; else penc = 3;
  // 4 x 32 mux selected straight from a port (no register behind the select)
  always @(*)
    case (sel) 2'd0: qa = d0; 2'd1: qa = d1; 2'd2: qa = d2; default: qa = d3; endcase
  // register-selected, but only 3 inputs
  reg [1:0] s_r;
  always @(posedge clk) s_r <= rsel;
  always @(*)
    case (s_r) 2'd0: qb = d0; 2'd1: qb = d1; default: qb = d2; endcase
  // register-selected 4 inputs, but 8 bits wide
  always @(*)
    case (s_r) 2'd0: qc = b0; 2'd1: qc = b1; 2'd2: qc = b2; default: qc = b3; endcase
endmodule
