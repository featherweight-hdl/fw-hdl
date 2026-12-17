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

  logic cmd_a_valid;
  rd_eng_top_types_pkg::rd_cmd_t cmd_a_data;
  logic cmd_a_ready;

  rd_eng_top_pins u (
    .clk(clk),
    .rst(rst),
    .a_ar_valid(a_ar_valid),
    .a_ar_ready(a_ar_ready),
    .a_ar_data(a_ar_data),
    .a_cmd_valid(cmd_a_valid),
    .a_cmd_ready(cmd_a_ready),
    .a_cmd_data(cmd_a_data),
    .a_desc_valid(a_desc_valid),
    .a_desc_ready(a_desc_ready),
    .a_desc_data(a_desc_data),
    .c_i_valid(1'b0),
    .c_i_ready(),
    .c_i_data('0),
    .c_o_valid(),
    .c_o_ready(1'b0),
    .c_o_data(),
    .d_axis_valid(d_axis_valid),
    .d_axis_ready(d_axis_ready),
    .d_axis_data(d_axis_data),
    .d_cmd_valid(cmd_a_valid),
    .d_cmd_ready(cmd_a_ready),
    .d_cmd_data(cmd_a_data),
    .d_r_valid(d_r_valid),
    .d_r_ready(d_r_ready),
    .d_r_data(d_r_data),
    .d_sts_valid(d_sts_valid),
    .d_sts_ready(d_sts_ready),
    .d_sts_data(d_sts_data)
  );
endmodule

module rd_eng_top_pins(
  input logic clk,
  input logic rst,
  output logic a_ar_valid,
  input logic a_ar_ready,
  output rd_eng_top_types_pkg::rd_ar_t a_ar_data,
  output logic a_cmd_valid,
  input logic a_cmd_ready,
  output rd_eng_top_types_pkg::rd_cmd_t a_cmd_data,
  input logic a_desc_valid,
  output logic a_desc_ready,
  input rd_eng_top_types_pkg::rd_desc_t a_desc_data,
  input logic c_i_valid,
  output logic c_i_ready,
  input rd_eng_top_types_pkg::rd_cmd_t c_i_data,
  output logic c_o_valid,
  input logic c_o_ready,
  output rd_eng_top_types_pkg::rd_cmd_t c_o_data,
  output logic d_axis_valid,
  input logic d_axis_ready,
  output rd_eng_top_types_pkg::rd_axis_t d_axis_data,
  input logic d_cmd_valid,
  output logic d_cmd_ready,
  input rd_eng_top_types_pkg::rd_cmd_t d_cmd_data,
  input logic d_r_valid,
  output logic d_r_ready,
  input rd_eng_top_types_pkg::rd_r_t d_r_data,
  output logic d_sts_valid,
  input logic d_sts_ready,
  output rd_eng_top_types_pkg::rd_sts_t d_sts_data
);

  rd_addr a (
    .clk(clk),
    .rst(rst),
    .ar_valid(a_ar_valid),
    .ar_ready(a_ar_ready),
    .ar_data(a_ar_data),
    .cmd_valid(a_cmd_valid),
    .cmd_ready(a_cmd_ready),
    .cmd_data(a_cmd_data),
    .desc_valid(a_desc_valid),
    .desc_ready(a_desc_ready),
    .desc_data(a_desc_data)
  );

  rd_cmd_chan c (
    .clk(clk),
    .rst(rst),
    .i_valid(c_i_valid),
    .i_ready(c_i_ready),
    .i_data(c_i_data),
    .o_valid(c_o_valid),
    .o_ready(c_o_ready),
    .o_data(c_o_data)
  );

  rd_data d (
    .clk(clk),
    .rst(rst),
    .axis_valid(d_axis_valid),
    .axis_ready(d_axis_ready),
    .axis_data(d_axis_data),
    .cmd_valid(d_cmd_valid),
    .cmd_ready(d_cmd_ready),
    .cmd_data(d_cmd_data),
    .r_valid(d_r_valid),
    .r_ready(d_r_ready),
    .r_data(d_r_data),
    .sts_valid(d_sts_valid),
    .sts_ready(d_sts_ready),
    .sts_data(d_sts_data)
  );

endmodule
