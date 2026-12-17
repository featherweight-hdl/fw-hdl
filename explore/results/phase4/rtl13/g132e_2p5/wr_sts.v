module wr_sts(
  input logic clk,
  input logic rst,
  input logic b_valid,
  output logic b_ready,
  input wr_eng_top_types_pkg::wr_b_t b_data,
  input logic ent_valid,
  output logic ent_ready,
  input wr_eng_top_types_pkg::wr_ent_t ent_data,
  output logic sts_valid,
  input logic sts_ready,
  output wr_eng_top_types_pkg::wr_sts_t sts_data
);

  logic run__state;
  logic [1:0] run_bresp;
  logic run_b_wp;
  logic run_b_rp;
  logic [1:0] run_b_m0;
  logic run_sts_wp;
  logic run_sts_rp;
  logic [46:0] run_sts_m0;

  // run
  always_ff @(posedge clk) begin
    logic run_t0;
    logic run_t1;
    logic run_t2;
    logic run_t3;
    if (rst) begin
      run__state <= 1'd0;
      run_bresp <= 2'd0;
      run_b_wp <= 1'd0;
      run_b_rp <= 1'd0;
      run_sts_wp <= 1'd0;
      run_sts_rp <= 1'd0;
    end else begin
      run_t0 = ~ent_data[0];
      run_t1 = run_t0 | ~(run_sts_rp ^ run_sts_wp);
      run_t2 = ~(run_b_wp == run_b_rp);
      run_t3 = ((run_t2 & run_t1) & ~(((run_t2 & run_t1) & run_t0) & ent_valid)) & ent_valid;
      run__state <= 1'd1;
      run_bresp <= (~run__state | run_t3) ? 2'd0 : (((((run_t2 & run_t1) & run_t0) & run_b_m0[1]) & ent_valid) ? run_b_m0 : run_bresp);
      run_b_wp <= (b_valid & ~(run_b_wp ^ run_b_rp)) ? (1'd1 + run_b_wp) : run_b_wp;
      run_b_rp <= ((run_t2 & run_t1) & ent_valid) ? (1'd1 + run_b_rp) : run_b_rp;
      run_sts_wp <= run_t3 ? (1'd1 + run_sts_wp) : run_sts_wp;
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
    run_dt0 = ~ent_data[0];
    run_dt1 = run_dt0 | ~(run_sts_rp ^ run_sts_wp);
    run_dt2 = ~(run_b_wp == run_b_rp);
    run_dt3 = ((run_dt2 & run_dt1) & run_dt0) & ent_valid;
    run_dt4 = ~run_dt3;
    run_b_m0 <= (b_valid & ~(run_b_wp ^ run_b_rp)) ? b_data : run_b_m0;
    run_sts_m0 <= {(run_dt3 | ~((run_dt2 & run_dt1) & ent_valid)) ? run_sts_m0[46:2] : ent_data[45:1], ((((run_dt2 & run_dt1) & run_dt4) & run_b_m0[1]) & ent_valid) ? run_b_m0[1] : (((((run_dt2 & ~run_b_m0[1]) & run_dt1) & run_dt4) & ent_valid) ? run_bresp[1] : run_sts_m0[1]), (((run_dt2 & run_dt1) & run_dt4) & ent_valid) ? ((run_b_m0[1] ? run_b_m0[0] : run_bresp[0]) & (run_b_m0[1] ? run_b_m0[1] : run_bresp[1])) : run_sts_m0[0]};
  end

  // run_xing
  always_comb begin
    b_ready = ~(run_b_wp ^ run_b_rp);
    ent_ready = (~(run_b_wp == run_b_rp) & (~ent_data[0] | ~(run_sts_rp ^ run_sts_wp))) & ent_valid;
    sts_valid = ~(run_sts_rp == run_sts_wp);
    sts_data = {run_sts_m0[46:2], 1'd0, run_sts_m0[1], run_sts_m0[1:0]};
  end

endmodule
