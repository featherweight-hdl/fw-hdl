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
  logic run_axis_wp;
  logic run_axis_rp;
  logic [21:0] run_axis_m0;
  logic run_cmd_wp;
  logic run_cmd_rp;
  logic [64:0] run_cmd_m0;
  logic run_r_wp;
  logic run_r_rp;
  logic [33:0] run_r_m0;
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
    logic run_t9;
    logic run_t10;
    if (rst) begin
      run__state <= 1'd0;
      run_run <= 1'd0;
      run_in_left <= 19'd0;
      run_in_act <= 1'd0;
      run_out_left <= 19'd0;
      run_rresp <= 2'd0;
      run_rd <= 32'd0;
      run_axis_wp <= 1'd0;
      run_axis_rp <= 1'd0;
      run_cmd_wp <= 1'd0;
      run_cmd_rp <= 1'd0;
      run_r_wp <= 1'd0;
      run_r_rp <= 1'd0;
      run_sts_rp <= 1'd0;
    end else begin
      run_t0 = run_out_left == 19'd0;
      run_t1 = ~(run_axis_rp ^ run_axis_wp);
      run_t2 = ~run_t0;
      run_t3 = run_t2 | ~(run_sts_rp ^ run_cmd_rp);
      run_t4 = ~run_in_act | ~(run_r_wp == run_r_rp);
      run_t5 = ((((run_t4 & run_run) & run__state) & ~run_in_act) & run_t3) & run_t1;
      run_t6 = run_t5 | (((((run_t4 & run_run) & run__state) & run_in_act) & run_t3) & run_t1);
      run_t7 = run_t6 & run_t0;
      run_t8 = run_cmd_wp ^ run_cmd_rp;
      run_t9 = ~(run_cmd_wp == run_cmd_rp) & ~run_run;
      run_t10 = ~run_t6;
      run__state <= 1'd1;
      run_run <= run_t8 & ~run_t7;
      run_in_left <= (run_t5 | run_t10) ? (run_t9 ? run_cmd_m0[62:44] : run_in_left) : (run_in_left - 19'd1);
      run_in_act <= (run_t10 | ((((((run_t4 & run_run) & run__state) & run_t6) & ~run_in_act) & run_t3) & run_t1)) ? (run_t9 | run_in_act) : ~(run_in_left == 19'd0);
      run_out_left <= (run_t6 & run_t2) ? (run_out_left - 19'd1) : (run_t9 ? run_cmd_m0[43:25] : run_out_left);
      run_rresp <= run_t9 ? 2'd0 : (((run_in_act & run_t6) & run_r_m0[1]) ? run_r_m0[1:0] : run_rresp);
      run_rd <= (run_t10 | ~run_in_act) ? run_rd : run_r_m0[33:2];
      run_axis_wp <= run_t6 ? (1'd1 + run_axis_wp) : run_axis_wp;
      run_axis_rp <= (~(run_axis_rp == run_axis_wp) & axis_ready) ? (1'd1 + run_axis_rp) : run_axis_rp;
      run_cmd_wp <= (~run_t8 & cmd_valid) ? (run_cmd_wp + 1'd1) : run_cmd_wp;
      run_cmd_rp <= run_t7 ? (1'd1 + run_cmd_rp) : run_cmd_rp;
      run_r_wp <= (~(run_r_wp ^ run_r_rp) & r_valid) ? (run_r_wp + 1'd1) : run_r_wp;
      run_r_rp <= (~run_t5 & run_t6) ? (1'd1 + run_r_rp) : run_r_rp;
      run_sts_rp <= (sts_ready & ~(run_sts_rp == run_cmd_rp)) ? (1'd1 + run_sts_rp) : run_sts_rp;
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
    logic run_dt6;
    logic run_dt7;
    logic run_dt8;
    run_dt0 = ~(run_axis_rp ^ run_axis_wp);
    run_dt1 = run_out_left == 19'd0;
    run_dt2 = ~run_dt1 | ~(run_sts_rp ^ run_cmd_rp);
    run_dt3 = ~run_in_act | ~(run_r_wp == run_r_rp);
    run_dt4 = (((((run_dt3 & run_run) & run__state) & ~run_in_act) & run_dt2) & run_dt0) | (((((run_dt3 & run_run) & run__state) & run_in_act) & run_dt2) & run_dt0);
    run_dt5 = ~(run_cmd_wp ^ run_cmd_rp) & cmd_valid;
    run_dt6 = run_in_act & run_r_m0[1];
    run_dt7 = run_dt6 ? run_r_m0[1] : run_rresp[1];
    run_dt8 = run_dt4 & run_dt1;
    run_axis_m0 <= {run_dt4 ? (4'd15 >> {1'd0, run_dt1 ? (2'd0 - run_cmd_m0[64:63]) : 2'd0}) : run_axis_m0[21:18], run_dt4 ? run_dt1 : run_axis_m0[17], run_dt4 ? run_cmd_m0[16:0] : run_axis_m0[16:0]};
    run_cmd_m0 <= {run_dt5 ? cmd_data[65:26] : run_cmd_m0[64:25], run_dt5 ? cmd_data[24:0] : run_cmd_m0[24:0]};
    run_r_m0 <= (~(run_r_wp ^ run_r_rp) & r_valid) ? r_data : run_r_m0;
    run_sts_m0 <= {run_dt8 ? run_cmd_m0[24:17] : run_sts_m0[9:2], run_dt8 ? run_dt7 : run_sts_m0[1], run_dt8 ? (run_dt7 & (run_dt6 ? run_r_m0[0] : run_rresp[0])) : run_sts_m0[0]};
  end

  // run_xing
  always_comb begin
    axis_valid = ~(run_axis_rp == run_axis_wp);
    axis_data = {run_rd, run_axis_m0};
    cmd_ready = ~(run_cmd_wp ^ run_cmd_rp);
    r_ready = ~(run_r_wp ^ run_r_rp);
    sts_valid = ~(run_sts_rp == run_cmd_rp);
    sts_data = {run_sts_m0[9:2], 1'd0, run_sts_m0[1], 1'd0, run_sts_m0[0]};
  end

endmodule
