`define HAND_UNAL 0
// fmax read engine top (hand): rd_addr (desc slot, pipelined burst maths) puts precomputed commands into rd_data's
// cmd slot; every port is registered (NOTES.md F1).
module rd_eng_top(
  input logic clk,
  input logic rst,
  output logic a_ar_valid,
  input logic a_ar_ready,
  output rd_eng_top_types_pkg::rd_ar_t a_ar_data,
  input logic a_desc_valid,
  output logic a_desc_ready,
  input rd_eng_top_types_pkg::rd_desc_t a_desc_data,
  output logic d_axis_valid,
  input logic d_axis_ready,
  output rd_eng_top_types_pkg::rd_axis_t d_axis_data,
  input logic d_r_valid,
  output logic d_r_ready,
  input rd_eng_top_types_pkg::rd_r_t d_r_data,
  output logic d_sts_valid,
  input logic d_sts_ready,
  output rd_eng_top_types_pkg::rd_sts_t d_sts_data
);
  localparam int DW = $bits(rd_eng_top_types_pkg::rd_r_t) - 2;
  localparam int STRB = DW / 8;
  localparam int BS = $clog2(STRB);
  localparam int CCW = 20 - BS + 1;

  logic                 go, cmd_free;
  logic [CCW-1:0]       c_cnt;
  logic                 c_l0, c_nor, c_pre;
  logic [STRB-1:0]      c_sel, c_keep;
  rd_eng_top_types_pkg::rd_desc_t c_desc;

  rd_addr #(.UNAL(`HAND_UNAL)) a (
    .clk(clk), .rst(rst),
    .ar_valid(a_ar_valid), .ar_ready(a_ar_ready), .ar_data(a_ar_data),
    .desc_valid(a_desc_valid), .desc_ready(a_desc_ready), .desc_data(a_desc_data),
    .cmd_free(cmd_free), .go(go), .c_cnt(c_cnt), .c_l0(c_l0), .c_nor(c_nor), .c_pre(c_pre),
    .c_sel(c_sel), .c_keep(c_keep), .c_desc(c_desc)
  );

  rd_data #(.UNAL(`HAND_UNAL)) d (
    .clk(clk), .rst(rst),
    .go(go), .cmd_free(cmd_free), .c_cnt(c_cnt), .c_l0(c_l0), .c_nor(c_nor), .c_pre(c_pre),
    .c_sel(c_sel), .c_keep(c_keep), .c_desc(c_desc),
    .axis_valid(d_axis_valid), .axis_ready(d_axis_ready), .axis_data(d_axis_data),
    .r_valid(d_r_valid), .r_ready(d_r_ready), .r_data(d_r_data),
    .sts_valid(d_sts_valid), .sts_ready(d_sts_ready), .sts_data(d_sts_data)
  );
endmodule
