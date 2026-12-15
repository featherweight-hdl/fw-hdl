// 1b.1 cycle probe for axireg / axififo (same ports). All readies high.
// One AW (len 15 = 16 beats) and its 16 W beats offered with valid held high
// from the same edge. Reports edges from s-side accept to m-side valid for
// the first W beat and for AW, and W beats/cycle out over the burst.
// Then B: one m_b beat -> s_b. Compile with -DDUT=<module> + param defines.
`timescale 1ns/1ps
module tb;
  reg clk = 0, rst = 1; always #5 clk = ~clk;
  reg s_aw_valid = 0, s_w_valid = 0, s_ar_valid = 0, m_b_valid = 0, m_r_valid = 0;
  reg [48:0] s_aw = 0, s_ar = 0; reg [36:0] s_w = 0; reg [5:0] m_b = 0; reg [38:0] m_r = 0;
  wire [48:0] m_aw, m_ar; wire [36:0] m_w; wire [5:0] s_b; wire [38:0] s_r;
  wire s_aw_ready, s_w_ready, s_ar_ready, m_b_ready, m_r_ready;
  wire s_b_valid, s_r_valid, m_aw_valid, m_w_valid, m_ar_valid;
  `DUT `PARAMS dut (.clk(clk), .rst(rst),
    .s_aw(s_aw), .s_aw_valid(s_aw_valid), .s_aw_ready(s_aw_ready),
    .s_w(s_w), .s_w_valid(s_w_valid), .s_w_ready(s_w_ready),
    .s_b(s_b), .s_b_valid(s_b_valid), .s_b_ready(1'b1),
    .s_ar(s_ar), .s_ar_valid(s_ar_valid), .s_ar_ready(s_ar_ready),
    .s_r(s_r), .s_r_valid(s_r_valid), .s_r_ready(1'b1),
    .m_aw(m_aw), .m_aw_valid(m_aw_valid), .m_aw_ready(1'b1),
    .m_w(m_w), .m_w_valid(m_w_valid), .m_w_ready(1'b1),
    .m_b(m_b), .m_b_valid(m_b_valid), .m_b_ready(m_b_ready),
    .m_ar(m_ar), .m_ar_valid(m_ar_valid), .m_ar_ready(1'b1),
    .m_r(m_r), .m_r_valid(m_r_valid), .m_r_ready(m_r_ready));
  localparam NB = 16;
  integer cyc = 0, sw = 0, mw = 0, w_in0 = -1, w_out0 = -1, w_outN = -1;
  integer aw_in = -1, aw_out = -1, b_in = -1, b_out = -1;
  always @(posedge clk) begin
    cyc <= cyc + 1;
    if (!rst) begin
      if (s_aw_valid && s_aw_ready) begin aw_in = cyc; s_aw_valid <= 0; end
      if (s_w_valid && s_w_ready) begin
        if (w_in0 < 0) w_in0 = cyc;
        sw = sw + 1; s_w <= {35'd0, sw == NB - 1 ? 1'b1 : 1'b0} | ((sw + 1) << 1);
        if (sw == NB) s_w_valid <= 0;
      end
      if (m_aw_valid && aw_out < 0) aw_out = cyc;
      if (m_w_valid) begin if (w_out0 < 0) w_out0 = cyc; mw = mw + 1; if (mw == NB) w_outN = cyc; end
      if (m_b_valid && m_b_ready) begin b_in = cyc; m_b_valid <= 0; end
      if (s_b_valid && b_out < 0) b_out = cyc;
    end
  end
  initial begin
    repeat (4) @(negedge clk); rst = 0; repeat (4) @(negedge clk);
    s_aw = 0; s_aw[7:0] = NB - 1; s_aw_valid = 1;
    s_w = 0; s_w[0] = (NB == 1); s_w_valid = 1;
    repeat (80) @(negedge clk);
    m_b_valid = 1;
    repeat (20) @(negedge clk);
    // latency: edges from the accepting edge to valid seen at an edge (+0: same-cycle bypass)
    $display("MEASURE w_latency=%0d aw_latency=%0d b_latency=%0d w_beats_per_cycle=%0.3f w_beats_out=%0d w_in=%0d",
      w_out0 - w_in0, aw_out - aw_in, b_out - b_in, NB * 1.0 / (w_outN - w_out0 + 1), mw, sw);
    $finish;
  end
endmodule
