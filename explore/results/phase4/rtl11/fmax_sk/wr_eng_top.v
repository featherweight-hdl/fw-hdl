`define HAND_UNAL 0
// fmax write engine top (hand): wr_eng (skid buffers on AXIS and W inside) hands each entry straight to wr_sts. NOTES.md F7.
module wr_eng_top(
  input logic clk,
  input logic rst,
  output logic e_aw_valid,
  input logic e_aw_ready,
  output wr_eng_top_types_pkg::wr_aw_t e_aw_data,
  input logic e_axis_valid,
  output logic e_axis_ready,
  input wr_eng_top_types_pkg::wr_axis_t e_axis_data,
  input logic e_desc_valid,
  output logic e_desc_ready,
  input wr_eng_top_types_pkg::wr_desc_t e_desc_data,
  output logic e_w_valid,
  input logic e_w_ready,
  output wr_eng_top_types_pkg::wr_w_t e_w_data,
  input logic s_b_valid,
  output logic s_b_ready,
  input wr_eng_top_types_pkg::wr_b_t s_b_data,
  output logic s_sts_valid,
  input logic s_sts_ready,
  output wr_eng_top_types_pkg::wr_sts_t s_sts_data
);

  logic ent_valid;
  logic ent_ready;
  wr_eng_top_types_pkg::wr_ent_t ent_data;

  wr_eng #(.UNAL(`HAND_UNAL)) e (
    .clk(clk), .rst(rst),
    .aw_valid(e_aw_valid), .aw_ready(e_aw_ready), .aw_data(e_aw_data),
    .axis_valid(e_axis_valid), .axis_ready(e_axis_ready), .axis_data(e_axis_data),
    .desc_valid(e_desc_valid), .desc_ready(e_desc_ready), .desc_data(e_desc_data),
    .ent_valid(ent_valid), .ent_ready(ent_ready), .ent_data(ent_data),
    .w_valid(e_w_valid), .w_ready(e_w_ready), .w_data(e_w_data)
  );

  wr_sts s (
    .clk(clk), .rst(rst),
    .b_valid(s_b_valid), .b_ready(s_b_ready), .b_data(s_b_data),
    .ent_valid(ent_valid), .ent_ready(ent_ready), .ent_data(ent_data),
    .sts_valid(s_sts_valid), .sts_ready(s_sts_ready), .sts_data(s_sts_data)
  );

endmodule
