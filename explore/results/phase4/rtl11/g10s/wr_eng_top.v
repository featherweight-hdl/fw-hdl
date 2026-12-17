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

  logic ent_e_valid;
  wr_eng_top_types_pkg::wr_ent_t ent_e_data;
  logic ent_e_ready;

  wr_eng_top_pins u (
    .clk(clk),
    .rst(rst),
    .e_aw_valid(e_aw_valid),
    .e_aw_ready(e_aw_ready),
    .e_aw_data(e_aw_data),
    .e_axis_valid(e_axis_valid),
    .e_axis_ready(e_axis_ready),
    .e_axis_data(e_axis_data),
    .e_desc_valid(e_desc_valid),
    .e_desc_ready(e_desc_ready),
    .e_desc_data(e_desc_data),
    .e_ent_valid(ent_e_valid),
    .e_ent_ready(ent_e_ready),
    .e_ent_data(ent_e_data),
    .e_w_valid(e_w_valid),
    .e_w_ready(e_w_ready),
    .e_w_data(e_w_data),
    .c_i_valid(1'b0),
    .c_i_ready(),
    .c_i_data('0),
    .c_o_valid(),
    .c_o_ready(1'b0),
    .c_o_data(),
    .s_b_valid(s_b_valid),
    .s_b_ready(s_b_ready),
    .s_b_data(s_b_data),
    .s_ent_valid(ent_e_valid),
    .s_ent_ready(ent_e_ready),
    .s_ent_data(ent_e_data),
    .s_sts_valid(s_sts_valid),
    .s_sts_ready(s_sts_ready),
    .s_sts_data(s_sts_data)
  );
endmodule

module wr_eng_top_pins(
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
  output logic e_ent_valid,
  input logic e_ent_ready,
  output wr_eng_top_types_pkg::wr_ent_t e_ent_data,
  output logic e_w_valid,
  input logic e_w_ready,
  output wr_eng_top_types_pkg::wr_w_t e_w_data,
  input logic c_i_valid,
  output logic c_i_ready,
  input wr_eng_top_types_pkg::wr_ent_t c_i_data,
  output logic c_o_valid,
  input logic c_o_ready,
  output wr_eng_top_types_pkg::wr_ent_t c_o_data,
  input logic s_b_valid,
  output logic s_b_ready,
  input wr_eng_top_types_pkg::wr_b_t s_b_data,
  input logic s_ent_valid,
  output logic s_ent_ready,
  input wr_eng_top_types_pkg::wr_ent_t s_ent_data,
  output logic s_sts_valid,
  input logic s_sts_ready,
  output wr_eng_top_types_pkg::wr_sts_t s_sts_data
);

  wr_eng e (
    .clk(clk),
    .rst(rst),
    .aw_valid(e_aw_valid),
    .aw_ready(e_aw_ready),
    .aw_data(e_aw_data),
    .axis_valid(e_axis_valid),
    .axis_ready(e_axis_ready),
    .axis_data(e_axis_data),
    .desc_valid(e_desc_valid),
    .desc_ready(e_desc_ready),
    .desc_data(e_desc_data),
    .ent_valid(e_ent_valid),
    .ent_ready(e_ent_ready),
    .ent_data(e_ent_data),
    .w_valid(e_w_valid),
    .w_ready(e_w_ready),
    .w_data(e_w_data)
  );

  wr_sts_chan c (
    .clk(clk),
    .rst(rst),
    .i_valid(c_i_valid),
    .i_ready(c_i_ready),
    .i_data(c_i_data),
    .o_valid(c_o_valid),
    .o_ready(c_o_ready),
    .o_data(c_o_data)
  );

  wr_sts s (
    .clk(clk),
    .rst(rst),
    .b_valid(s_b_valid),
    .b_ready(s_b_ready),
    .b_data(s_b_data),
    .ent_valid(s_ent_valid),
    .ent_ready(s_ent_ready),
    .ent_data(s_ent_data),
    .sts_valid(s_sts_valid),
    .sts_ready(s_sts_ready),
    .sts_data(s_sts_data)
  );

endmodule
