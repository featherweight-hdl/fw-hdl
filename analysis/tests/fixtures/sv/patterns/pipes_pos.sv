// Positive fixtures: valid_pipeline, credit_counter (plan section 5, M3).

// 3-stage valid pipeline: a 1-bit valid and 16-bit data advance together, no ready; data
// loads under the valid, stage 2 adds a constant; a consumer accumulates on the last valid.
module pp_vpipe(input clk, input rst, input i_valid, input [15:0] i_data,
                output reg [31:0] sum);
  reg v1, v2, v3;
  reg [15:0] d1, d2, d3;
  always @(posedge clk or posedge rst)
    if (rst) begin v1 <= 1'b0; v2 <= 1'b0; v3 <= 1'b0; end
    else begin v1 <= i_valid; v2 <= v1; v3 <= v2; end
  always @(posedge clk) if (i_valid) d1 <= i_data;
  always @(posedge clk) if (v1) d2 <= d1 + 16'd3;
  always @(posedge clk) if (v2) d3 <= d2;
  always @(posedge clk or posedge rst)
    if (rst) sum <= 32'd0; else if (v3) sum <= sum + {16'd0, d3};
endmodule

// 2-stage valid pipeline with ungated data (plain copies): fixed_delay must stay quiet.
module pp_vcopy(input clk, input rst, input in_vld, input [7:0] in_d,
                output reg out_vld, output reg [7:0] out_d);
  reg v1;
  reg [7:0] d1;
  always @(posedge clk or posedge rst)
    if (rst) begin v1 <= 1'b0; out_vld <= 1'b0; end
    else begin v1 <= in_vld; out_vld <= v1; end
  always @(posedge clk) begin d1 <= in_d; out_d <= d1; end
endmodule

// Credit counter: send fires on valid & ready (ready = credits left), a returned credit
// adds one.
module pp_credit(input clk, input rst, input tx_valid, output tx_ready, input credit_ret);
  reg [3:0] credits;
  wire send = tx_valid & tx_ready;
  assign tx_ready = credits != 4'd0;
  always @(posedge clk or posedge rst)
    if (rst) credits <= 4'd8;
    else if (send && !credit_ret) credits <= credits - 4'd1;
    else if (credit_ret && !send) credits <= credits + 4'd1;
endmodule

module pp_top(input clk, input rst, input i_valid, input [15:0] i_data, output [31:0] sum,
              input in_vld, input [7:0] in_d, output out_vld, output [7:0] out_d,
              input tx_valid, output tx_ready, input credit_ret, output reg [7:0] last,
              input [7:0] in_k);
  reg [7:0] src_d;
  always @(posedge clk) src_d <= in_d + in_k;
  always @(posedge clk) if (out_vld) last <= out_d;
  pp_vpipe uv(.clk(clk), .rst(rst), .i_valid(i_valid), .i_data(i_data), .sum(sum));
  pp_vcopy uc(.clk(clk), .rst(rst), .in_vld(in_vld), .in_d(src_d), .out_vld(out_vld),
              .out_d(out_d));
  pp_credit ucr(.clk(clk), .rst(rst), .tx_valid(tx_valid), .tx_ready(tx_ready),
                .credit_ret(credit_ret));
endmodule
