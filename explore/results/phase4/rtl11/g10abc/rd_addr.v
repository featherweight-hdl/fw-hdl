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
  logic run_ar_wp;
  logic run_ar_rp;
  logic [23:0] run_ar_m0;
  logic run_cmd_wp;
  logic run_cmd_rp;
  logic [45:0] run_cmd_m0;
  logic run_desc_wp;
  logic run_desc_rp;
  logic [60:0] run_desc_m0;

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
    logic run_t7;
    logic [12:0] run_t8;
    logic run_t9;
    logic [12:0] run_t10;
    logic run_t11;
    logic run_t12;
    if (rst) begin
      run__state <= 1'd0;
      run_cmd_done <= 1'd0;
      run_run <= 1'd0;
      run_addr <= 16'd0;
      run_left <= 20'd0;
      run_ar_wp <= 1'd0;
      run_ar_rp <= 1'd0;
      run_cmd_wp <= 1'd0;
      run_cmd_rp <= 1'd0;
      run_desc_wp <= 1'd0;
      run_desc_rp <= 1'd0;
    end else begin
      run_t0 = 20'd0 == run_left;
      run_t1 = ((run_t0 & run_cmd_done) & run_run) & run__state;
      run_t2 = ~run_t1;
      run_t3 = ~(run_desc_wp == run_desc_rp);
      run_t4 = (~(run_cmd_wp ^ run_cmd_rp) & run_t3) & ~run_cmd_done;
      run_t5 = run_desc_wp ^ run_desc_rp;
      run_t6 = ~run_run & run_t3;
      run_t7 = run_left < 20'd64;
      run_t8 = 13'd4096 - {1'd0, run_addr[11:0]};
      run_t9 = {7'd0, run_t8} < (run_t7 ? run_left : 20'd64);
      run_t10 = run_t9 ? run_t8 : (run_t7 ? run_left[12:0] : 13'd64);
      run_t11 = ~run_t7 | run_t9;
      run_t12 = ((run_run & ~run_t0) & ~(run_ar_wp ^ run_ar_rp)) & run__state;
      run__state <= 1'd1;
      run_cmd_done <= (run_cmd_done | run_t4) & run_t2;
      run_run <= run_t5 & run_t2;
      run_addr <= run_t12 ? (run_addr + {run_t11 ? 3'd0 : run_left[15:13], run_t10}) : (run_t6 ? (run_desc_m0[60:45] & 16'd65532) : run_addr);
      run_left <= run_t12 ? (run_left - {run_t11 ? 7'd0 : run_left[19:13], run_t10}) : (run_t6 ? run_desc_m0[44:25] : run_left);
      run_ar_wp <= run_t12 ? (run_ar_wp + 1'd1) : run_ar_wp;
      run_ar_rp <= (~(run_ar_wp == run_ar_rp) & ar_ready) ? (1'd1 + run_ar_rp) : run_ar_rp;
      run_cmd_wp <= run_t4 ? (run_cmd_wp + 1'd1) : run_cmd_wp;
      run_cmd_rp <= (~(run_cmd_wp == run_cmd_rp) & cmd_ready) ? (1'd1 + run_cmd_rp) : run_cmd_rp;
      run_desc_wp <= (desc_valid & ~run_t5) ? (1'd1 + run_desc_wp) : run_desc_wp;
      run_desc_rp <= run_t1 ? (1'd1 + run_desc_rp) : run_desc_rp;
    end
  end

  // run_d
  always_ff @(posedge clk) begin
    logic run_dt0;
    logic [12:0] run_dt1;
    logic run_dt2;
    logic run_dt3;
    logic run_dt4;
    run_dt0 = run_left < 20'd64;
    run_dt1 = 13'd4096 - {1'd0, run_addr[11:0]};
    run_dt2 = {7'd0, run_dt1} < (run_dt0 ? run_left : 20'd64);
    run_dt3 = ((run_run & ~(20'd0 == run_left)) & ~(run_ar_wp ^ run_ar_rp)) & run__state;
    run_dt4 = (~(run_cmd_wp ^ run_cmd_rp) & ~(run_desc_wp == run_desc_rp)) & ~run_cmd_done;
    run_ar_m0 <= {run_dt3 ? run_addr : run_ar_m0[23:8], run_dt3 ? 8'(({2'd0, (~run_dt0 | run_dt2) ? 7'd0 : run_left[19:13], run_dt2 ? run_dt1 : (run_dt0 ? run_left[12:0] : 13'd64)} - 22'd1) >> 2) : run_ar_m0[7:0]};
    run_cmd_m0 <= {run_dt4 ? run_desc_m0[26:25] : run_cmd_m0[45:44], run_dt4 ? 19'(({2'd0, run_desc_m0[44:25]} - 22'd1) >> 2) : run_cmd_m0[43:25], run_dt4 ? run_desc_m0[24:0] : run_cmd_m0[24:0]};
    run_desc_m0 <= (desc_valid & ~(run_desc_wp ^ run_desc_rp)) ? desc_data : run_desc_m0;
  end

  // run_xing
  always_comb begin
    ar_valid = ~(run_ar_wp == run_ar_rp);
    ar_data = run_ar_m0;
    cmd_valid = ~(run_cmd_wp == run_cmd_rp);
    cmd_data = {2'd0, run_cmd_m0[45:25], run_cmd_m0[43:25], 1'd0, run_cmd_m0[24:0]};
    desc_ready = ~(run_desc_wp ^ run_desc_rp);
  end

endmodule
