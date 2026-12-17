module rd_addr(
  input logic clk,
  input logic rst,
  output logic ar_valid,
  input logic ar_ready,
  output rd_eng_top_types_pkg::rd_ar_t ar_data,
  output logic cmd_valid,
  input logic cmd_ready,
  output rd_eng_top_types_pkg::rd_cmd_t cmd_data,
  input logic desc_valid,
  output logic desc_ready,
  input rd_eng_top_types_pkg::rd_desc_t desc_data
);

  logic run__state;
  logic run_cmd_done;
  logic run_run;
  logic [15:0] run_addr;
  logic [19:0] run_left;
  logic run_bv;
  logic [6:0] run_bq;
  logic [3:0] run_lq;
  logic [1:0] run_ar_wp;
  logic [1:0] run_ar_rp;
  logic [19:0] run_ar_m0;
  logic [19:0] run_ar_m1;
  logic run_cmd_wp;
  logic run_cmd_rp;
  logic [45:0] run_cmd_m0;

  function automatic logic [19:0] burst_of(input logic [15:0] a, input logic [19:0] left);
    logic [19:0] off;
    logic [19:0] to_4k;
    logic [19:0] b;
    off = '0;
    to_4k = '0;
    b = '0;
    off = 20'(a) & 20'd0;
    to_4k = 20'(13'd4096 - {1'd0, a[11:0]});
    b = 20'(32'd64) - off;
    if (left < b) begin
      b = left;
    end
    if (to_4k < b) begin
      b = to_4k;
    end
    return b;
  endfunction

  // run
  always_ff @(posedge clk) begin
    logic run_t0;
    logic run_t1;
    logic run_t2;
    logic run_t3;
    logic run_t4;
    logic run_t5;
    logic run_t6;
    logic [7:0] run_t7;
    logic run_t8;
    logic [11:0] run_t9;
    logic run_t10;
    logic [6:0] run_t11;
    logic run_t12;
    logic run_t13;
    logic run_t14;
    if (rst) begin
      run__state <= 1'd0;
      run_cmd_done <= 1'd0;
      run_run <= 1'd0;
      run_addr <= 16'd0;
      run_left <= 20'd0;
      run_bv <= 1'd0;
      run_bq <= 7'd0;
      run_lq <= 4'd0;
      run_ar_wp <= 2'd0;
      run_ar_rp <= 2'd0;
      run_cmd_wp <= 1'd0;
      run_cmd_rp <= 1'd0;
    end else begin
      run_t0 = run_left[6:0] == 7'd0;
      run_t1 = 13'd0 == run_left[19:7];
      run_t2 = ~((((run_cmd_done & run_t1) & run_run) & run__state) & run_t0);
      run_t3 = (~(run_cmd_wp ^ run_cmd_rp) & desc_valid) & ~run_cmd_done;
      run_t4 = ~run_run & desc_valid;
      run_t5 = ~(2'd2 == (run_ar_rp ^ run_ar_wp));
      run_t6 = ((run_bv & run_run) & run__state) & run_t5;
      run_t7 = {1'd0, run_bq};
      run_t8 = ~(run_t1 & run_t0);
      run_t9 = 12'd0 - run_addr[11:0];
      run_t10 = {~1'((13'd0 - {1'd0, run_addr[11:0]}) >> 12), run_t9} < 13'd64;
      run_t11 = run_t10 ? (7'd0 - run_addr[6:0]) : 7'd64;
      run_t12 = run_left[6:0] < run_t11;
      run_t13 = (((run_run & ~(run_t1 & run_t12)) & run__state) & ~run_bv) & run_t8;
      run_t14 = ((((run_t1 & run_run) & run__state) & ~run_bv) & run_t8) & run_t12;
      run__state <= 1'd1;
      run_cmd_done <= (run_cmd_done | run_t3) & run_t2;
      run_run <= (run_run | run_t4) & run_t2;
      run_addr <= {run_t4 ? desc_data[60:52] : (((((run_bv & 1'((run_t7 + {1'd0, run_addr[6:0]}) >> 7)) & run_run) & run__state) & run_t5) ? (run_addr[15:7] + 9'd1) : run_addr[15:7]), run_t6 ? (run_bq + run_addr[6:0]) : (run_t4 ? (7'd124 & desc_data[51:45]) : run_addr[6:0])};
      run_left <= {run_t4 ? desc_data[44:32] : (((((run_bv & run_run) & run__state) & run_t5) & 1'(({1'd0, run_left[6:0]} - run_t7) >> 7)) ? (run_left[19:7] - 13'd1) : run_left[19:7]), run_t6 ? (run_left[6:0] - run_bq) : (run_t4 ? desc_data[31:25] : run_left[6:0])};
      run_bv <= ~run_t6 & run_t8;
      run_bq <= run_t14 ? run_left[6:0] : (run_t13 ? run_t11 : run_bq);
      run_lq <= run_t14 ? 4'(({2'd0, run_left} - 22'd1) >> 2) : (run_t13 ? 4'(({2'd0, run_t10 ? run_t9 : 12'd64} - 14'd1) >> 2) : run_lq);
      run_ar_wp <= run_t6 ? (run_ar_wp + 2'd1) : run_ar_wp;
      run_ar_rp <= (~(run_ar_rp == run_ar_wp) & ar_ready) ? (run_ar_rp + 2'd1) : run_ar_rp;
      run_cmd_wp <= run_t3 ? (run_cmd_wp + 1'd1) : run_cmd_wp;
      run_cmd_rp <= (~(run_cmd_wp == run_cmd_rp) & cmd_ready) ? (1'd1 + run_cmd_rp) : run_cmd_rp;
    end
  end

  // run_d
  always_ff @(posedge clk) begin
    logic run_dt0;
    logic run_dt1;
    logic run_dt2;
    logic run_dt3;
    run_dt0 = ~(2'd2 == (run_ar_rp ^ run_ar_wp));
    run_dt1 = (((run_bv & run_run) & run__state) & run_dt0) & ~run_ar_wp[0];
    run_dt2 = run_dt1 | ~(((run_bv & run_run) & run__state) & run_dt0);
    run_dt3 = (~(run_cmd_wp ^ run_cmd_rp) & desc_valid) & ~run_cmd_done;
    run_ar_m0 <= {run_dt1 ? run_addr : run_ar_m0[19:4], run_dt1 ? run_lq : run_ar_m0[3:0]};
    run_ar_m1 <= {run_dt2 ? run_ar_m1[19:4] : run_addr, run_dt2 ? run_ar_m1[3:0] : run_lq};
    run_cmd_m0 <= {run_dt3 ? desc_data[26:25] : run_cmd_m0[45:44], run_dt3 ? 19'(({2'd0, desc_data[44:25]} - 22'd1) >> 2) : run_cmd_m0[43:25], run_dt3 ? desc_data[24:0] : run_cmd_m0[24:0]};
  end

  // run_xing
  always_comb begin
    ar_valid = ~(run_ar_rp == run_ar_wp);
    ar_data = {run_ar_rp[0] ? run_ar_m1[19:4] : run_ar_m0[19:4], 4'd0, run_ar_rp[0] ? run_ar_m1[3:0] : run_ar_m0[3:0]};
    cmd_valid = ~(run_cmd_wp == run_cmd_rp);
    cmd_data = {2'd0, run_cmd_m0[45:25], run_cmd_m0[43:25], 1'd0, run_cmd_m0[24:0]};
    desc_ready = (((run_cmd_done & (13'd0 == run_left[19:7])) & run_run) & run__state) & (run_left[6:0] == 7'd0);
  end

endmodule
