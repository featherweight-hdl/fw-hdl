module rd_data(
  input logic clk,
  input logic rst,
  output logic axis_valid,
  input logic axis_ready,
  output rd_eng_top_types_pkg::rd_axis_t axis_data,
  input logic cmd_valid,
  output logic cmd_ready,
  input rd_eng_top_types_pkg::rd_cmd_t cmd_data,
  input logic r_valid,
  output logic r_ready,
  input rd_eng_top_types_pkg::rd_r_t r_data,
  output logic sts_valid,
  input logic sts_ready,
  output rd_eng_top_types_pkg::rd_sts_t sts_data
);

  logic run__state;
  logic run_run;
  logic [18:0] run_in_left;
  logic run_in_act;
  logic [18:0] run_out_left;
  logic [1:0] run_rresp;
  logic [31:0] run_rd;
  logic [1:0] run_axis_wp;
  logic [1:0] run_axis_rp;
  logic [53:0] run_axis_m0;
  logic [53:0] run_axis_m1;
  logic run_sts_wp;
  logic run_sts_rp;
  logic [9:0] run_sts_m0;

  // run
  always_ff @(posedge clk) begin
    logic run_t0;
    logic run_t1;
    logic run_t2;
    logic run_t3;
    logic run_t4;
    logic run_t5;
    logic run_t6;
    logic run_t7;
    logic run_t8;
    if (rst) begin
      run__state <= 1'd0;
      run_run <= 1'd0;
      run_in_left <= 19'd0;
      run_in_act <= 1'd0;
      run_out_left <= 19'd0;
      run_rresp <= 2'd0;
      run_rd <= 32'd0;
      run_axis_wp <= 2'd0;
      run_axis_rp <= 2'd0;
      run_sts_wp <= 1'd0;
      run_sts_rp <= 1'd0;
    end else begin
      run_t0 = ~run_run & cmd_valid;
      run_t1 = run_out_left == 19'd0;
      run_t2 = ~run_t1;
      run_t3 = run_t2 | ~(run_sts_rp ^ run_sts_wp);
      run_t4 = ~(2'd2 == (run_axis_rp ^ run_axis_wp));
      run_t5 = r_valid | ~run_in_act;
      run_t6 = ((((run_t5 & run_run) & run__state) & run_in_act) & run_t4) & run_t3;
      run_t7 = run_t6 | (((((run_t5 & run_run) & run__state) & ~run_in_act) & run_t4) & run_t3);
      run_t8 = run_t7 & run_t1;
      run__state <= 1'd1;
      run_run <= ~run_t8 & (run_run | run_t0);
      run_in_left <= run_t0 ? cmd_data[63:45] : (run_t6 ? (run_in_left - 19'd1) : run_in_left);
      run_in_act <= run_t6 ? ~(run_in_left == 19'd0) : (run_in_act | run_t0);
      run_out_left <= (run_t2 & run_t7) ? (run_out_left - 19'd1) : (run_t0 ? cmd_data[44:26] : run_out_left);
      run_rresp <= run_t0 ? 2'd0 : (((r_data[1] & run_in_act) & run_t7) ? r_data[1:0] : run_rresp);
      run_rd <= (run_in_act & run_t7) ? r_data[33:2] : run_rd;
      run_axis_wp <= run_t7 ? (run_axis_wp + 2'd1) : run_axis_wp;
      run_axis_rp <= (axis_ready & ~(run_axis_rp == run_axis_wp)) ? (run_axis_rp + 2'd1) : run_axis_rp;
      run_sts_wp <= run_t8 ? (1'd1 + run_sts_wp) : run_sts_wp;
      run_sts_rp <= (~(run_sts_rp == run_sts_wp) & sts_ready) ? (1'd1 + run_sts_rp) : run_sts_rp;
    end
  end

  // run_d
  always_ff @(posedge clk) begin
    logic run_dt0;
    logic run_dt1;
    logic run_dt2;
    logic run_dt3;
    logic run_dt4;
    logic run_dt5;
    logic [3:0] run_dt6;
    logic [31:0] run_dt7;
    logic run_dt8;
    logic run_dt9;
    logic run_dt10;
    logic run_dt11;
    run_dt0 = run_out_left == 19'd0;
    run_dt1 = ~run_dt0 | ~(run_sts_rp ^ run_sts_wp);
    run_dt2 = ~(2'd2 == (run_axis_rp ^ run_axis_wp));
    run_dt3 = r_valid | ~run_in_act;
    run_dt4 = (((((run_dt3 & run_run) & run__state) & run_in_act) & run_dt2) & run_dt1) | (((((run_dt3 & run_run) & run__state) & ~run_in_act) & run_dt2) & run_dt1);
    run_dt5 = ~run_axis_wp[0] & run_dt4;
    run_dt6 = 4'd15 >> {1'd0, run_dt0 ? (2'd0 - cmd_data[65:64]) : 2'd0};
    run_dt7 = run_in_act ? r_data[33:2] : run_rd;
    run_dt8 = run_axis_wp[0] & run_dt4;
    run_dt9 = r_data[1] & run_in_act;
    run_dt10 = run_dt9 ? r_data[1] : run_rresp[1];
    run_dt11 = run_dt4 & run_dt0;
    run_axis_m0 <= {run_dt5 ? run_dt7 : run_axis_m0[53:22], run_dt5 ? run_dt6 : run_axis_m0[21:18], run_dt5 ? run_dt0 : run_axis_m0[17], run_dt5 ? cmd_data[16:0] : run_axis_m0[16:0]};
    run_axis_m1 <= {run_dt8 ? run_dt7 : run_axis_m1[53:22], run_dt8 ? run_dt6 : run_axis_m1[21:18], run_dt8 ? run_dt0 : run_axis_m1[17], run_dt8 ? cmd_data[16:0] : run_axis_m1[16:0]};
    run_sts_m0 <= {run_dt11 ? cmd_data[24:17] : run_sts_m0[9:2], run_dt11 ? run_dt10 : run_sts_m0[1], run_dt11 ? (run_dt10 & (run_dt9 ? r_data[0] : run_rresp[0])) : run_sts_m0[0]};
  end

  // run_xing
  always_comb begin
    logic run_c0;
    logic run_c1;
    logic run_c2;
    logic run_c3;
    logic run_c4;
    run_c0 = run_out_left == 19'd0;
    run_c1 = ~run_c0 | ~(run_sts_rp ^ run_sts_wp);
    run_c2 = ~(2'd2 == (run_axis_rp ^ run_axis_wp));
    run_c3 = r_valid | ~run_in_act;
    run_c4 = ((((run_c3 & run_run) & run__state) & run_in_act) & run_c2) & run_c1;
    axis_valid = ~(run_axis_rp == run_axis_wp);
    axis_data = run_axis_rp[0] ? run_axis_m1 : run_axis_m0;
    cmd_ready = (run_c4 | (((((run_c3 & run_run) & run__state) & ~run_in_act) & run_c2) & run_c1)) & run_c0;
    r_ready = run_c4;
    sts_valid = ~(run_sts_rp == run_sts_wp);
    sts_data = {run_sts_m0[9:2], 1'd0, run_sts_m0[1], 1'd0, run_sts_m0[0]};
  end

endmodule
