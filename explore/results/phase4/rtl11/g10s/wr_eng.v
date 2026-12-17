module wr_eng(
  input logic clk,
  input logic rst,
  output logic aw_valid,
  input logic aw_ready,
  output wr_eng_top_types_pkg::wr_aw_t aw_data,
  input logic axis_valid,
  output logic axis_ready,
  input wr_eng_top_types_pkg::wr_axis_t axis_data,
  input logic desc_valid,
  output logic desc_ready,
  input wr_eng_top_types_pkg::wr_desc_t desc_data,
  output logic ent_valid,
  input logic ent_ready,
  output wr_eng_top_types_pkg::wr_ent_t ent_data,
  output logic w_valid,
  input logic w_ready,
  output wr_eng_top_types_pkg::wr_w_t w_data
);

  logic run__state;
  logic run_run;
  logic [15:0] run_addr;
  logic [19:0] run_left;
  logic [17:0] run_in_left;
  logic run_ended;
  logic run_fin;
  logic run_bon;
  logic [3:0] run_out_left;
  logic run_fmask;
  logic [31:0] run_rd;
  logic [7:0] run_e_id;
  logic [7:0] run_e_dest;
  logic run_e_user;
  logic run_aw_wp;
  logic run_aw_rp;
  logic [23:0] run_aw_m0;
  logic run_axis_wp;
  logic run_axis_rp;
  logic [53:0] run_axis_m0;
  logic run_desc_wp;
  logic run_desc_rp;
  logic [43:0] run_desc_m0;
  logic run_ent_wp;
  logic run_ent_rp;
  logic [45:0] run_ent_m0;
  logic run_w_wp;
  logic run_w_rp;
  logic [4:0] run_w_m0;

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
    logic [12:0] run_t6;
    logic [19:0] run_t7;
    logic run_t8;
    logic [12:0] run_t9;
    logic run_t10;
    logic run_t11;
    logic run_t12;
    logic run_t13;
    logic run_t14;
    logic run_t15;
    logic run_t16;
    logic run_t17;
    logic run_t18;
    logic run_t19;
    logic run_t20;
    logic run_t21;
    logic run_t22;
    logic run_t23;
    logic run_t24;
    logic run_t25;
    logic run_t26;
    logic run_t27;
    logic run_t28;
    if (rst) begin
      run__state <= 1'd0;
      run_run <= 1'd0;
      run_addr <= 16'd0;
      run_left <= 20'd0;
      run_in_left <= 18'd0;
      run_ended <= 1'd0;
      run_fin <= 1'd0;
      run_bon <= 1'd0;
      run_out_left <= 4'd0;
      run_fmask <= 1'd0;
      run_rd <= 32'd0;
      run_e_id <= 8'd0;
      run_e_dest <= 8'd0;
      run_e_user <= 1'd0;
      run_aw_wp <= 1'd0;
      run_aw_rp <= 1'd0;
      run_axis_wp <= 1'd0;
      run_axis_rp <= 1'd0;
      run_desc_wp <= 1'd0;
      run_desc_rp <= 1'd0;
      run_ent_wp <= 1'd0;
      run_ent_rp <= 1'd0;
      run_w_wp <= 1'd0;
      run_w_rp <= 1'd0;
    end else begin
      run_t0 = 20'd0 == run_left;
      run_t1 = run_fin | run_t0;
      run_t2 = (((run_ended & run_run) & ~run_bon) & run__state) & run_t1;
      run_t3 = run_desc_wp ^ run_desc_rp;
      run_t4 = ~run_run & ~(run_desc_wp == run_desc_rp);
      run_t5 = run_left < 20'd64;
      run_t6 = 13'd4096 - {1'd0, run_addr[11:0]};
      run_t7 = {7'd0, run_t6};
      run_t8 = run_t7 < (run_t5 ? run_left : 20'd64);
      run_t9 = run_t8 ? run_t6 : (run_t5 ? run_left[12:0] : 13'd64);
      run_t10 = ~run_t5 | run_t8;
      run_t11 = ((((~run_fin & run_run) & ~run_t0) & ~run_bon) & run__state) & ~(run_aw_rp ^ run_aw_wp);
      run_t12 = ~(run_w_wp ^ run_w_rp);
      run_t13 = ~(run_in_left == 18'd0);
      run_t14 = run_out_left == 4'd0;
      run_t15 = ~run_t14;
      run_t16 = run_t15 | ~(run_ent_wp ^ run_ent_rp);
      run_t17 = ~(run_axis_rp == run_axis_wp);
      run_t18 = run_t13 & ~run_ended;
      run_t19 = ~run_t18;
      run_t20 = run_t19 | run_t17;
      run_t21 = (((((run_t20 & run__state) & run_t16) & run_t13) & run_t12) & run_bon) & ~run_ended;
      run_t22 = ~run_t4;
      run_t23 = run_t18 ? run_axis_m0[17] : run_ended;
      run_t24 = ((((run_t20 & run__state) & run_t16) & run_t19) & run_t12) & run_bon;
      run_t25 = run_t24 | run_t21;
      run_t26 = ((((run_run & ~run_bon) & run__state) & run_t17) & run_t1) & ~run_ended;
      run_t27 = run_t14 & run_t25;
      run_t28 = run_t25 ? (run_t24 ? run_axis_rp : (1'd1 + run_axis_rp)) : run_axis_rp;
      run__state <= 1'd1;
      run_run <= run_t3 & ~run_t2;
      run_addr <= run_t11 ? (run_addr + {run_t10 ? 3'd0 : run_left[15:13], run_t9}) : (run_t4 ? (16'd65532 & run_desc_m0[43:28]) : run_addr);
      run_left <= run_t11 ? (run_t8 ? (run_left - run_t7) : (run_t5 ? 20'd0 : (run_left - 20'd64))) : (run_t4 ? run_desc_m0[27:8] : run_left);
      run_in_left <= run_t21 ? (run_in_left - 18'd1) : (run_t4 ? 18'((run_desc_m0[27:8] + 20'd3) >> 2) : run_in_left);
      run_ended <= run_t26 ? run_axis_m0[17] : (run_t25 ? run_t23 : (run_t22 & run_ended));
      run_fin <= run_t25 ? run_t23 : (run_fin & run_t22);
      run_bon <= (run_t11 | run_bon) & ~run_t27;
      run_out_left <= (run_t15 & run_t25) ? (run_out_left - 4'd1) : (run_t11 ? 4'(({2'd0, run_t10 ? 7'd0 : run_left[19:13], run_t9} - 22'd1) >> 2) : run_out_left);
      run_fmask <= ((run_t24 | run_t21) | run_fmask) | run_t4;
      run_rd <= run_t21 ? run_axis_m0[53:22] : run_rd;
      run_e_id <= run_t21 ? run_axis_m0[16:9] : run_e_id;
      run_e_dest <= run_t21 ? run_axis_m0[8:1] : run_e_dest;
      run_e_user <= run_t21 ? run_axis_m0[0] : run_e_user;
      run_aw_wp <= run_t11 ? (1'd1 + run_aw_wp) : run_aw_wp;
      run_aw_rp <= (aw_ready & ~(run_aw_rp == run_aw_wp)) ? (run_aw_rp + 1'd1) : run_aw_rp;
      run_axis_wp <= (axis_valid & ~(run_axis_rp ^ run_axis_wp)) ? (1'd1 + run_axis_wp) : run_axis_wp;
      run_axis_rp <= run_t26 ? (1'd1 + run_t28) : run_t28;
      run_desc_wp <= (desc_valid & ~run_t3) ? (1'd1 + run_desc_wp) : run_desc_wp;
      run_desc_rp <= run_t2 ? (1'd1 + run_desc_rp) : run_desc_rp;
      run_ent_wp <= run_t27 ? (1'd1 + run_ent_wp) : run_ent_wp;
      run_ent_rp <= (~(run_ent_wp == run_ent_rp) & ent_ready) ? (1'd1 + run_ent_rp) : run_ent_rp;
      run_w_wp <= run_t25 ? (1'd1 + run_w_wp) : run_w_wp;
      run_w_rp <= (~(run_w_wp == run_w_rp) & w_ready) ? (1'd1 + run_w_rp) : run_w_rp;
    end
  end

  // run_d
  always_ff @(posedge clk) begin
    logic run_dt0;
    logic [12:0] run_dt1;
    logic run_dt2;
    logic run_dt3;
    logic run_dt4;
    logic run_dt5;
    logic run_dt6;
    logic run_dt7;
    logic run_dt8;
    logic run_dt9;
    logic run_dt10;
    logic run_dt11;
    logic run_dt12;
    logic run_dt13;
    run_dt0 = run_left < 20'd64;
    run_dt1 = 13'd4096 - {1'd0, run_addr[11:0]};
    run_dt2 = {7'd0, run_dt1} < (run_dt0 ? run_left : 20'd64);
    run_dt3 = 20'd0 == run_left;
    run_dt4 = ((((~run_fin & run_run) & ~run_dt3) & ~run_bon) & run__state) & ~(run_aw_rp ^ run_aw_wp);
    run_dt5 = ~(run_in_left == 18'd0);
    run_dt6 = run_dt5 & ~run_ended;
    run_dt7 = ~(run_w_wp ^ run_w_rp);
    run_dt8 = run_out_left == 4'd0;
    run_dt9 = ~run_dt8 | ~(run_ent_wp ^ run_ent_rp);
    run_dt10 = ~run_dt6;
    run_dt11 = run_dt10 | ~(run_axis_rp == run_axis_wp);
    run_dt12 = (((((run_dt11 & run__state) & run_dt9) & run_dt10) & run_dt7) & run_bon) | ((((((run_dt11 & run__state) & run_dt9) & run_dt5) & run_dt7) & run_bon) & ~run_ended);
    run_dt13 = run_dt8 & run_dt12;
    run_aw_m0 <= {run_dt4 ? run_addr : run_aw_m0[23:8], run_dt4 ? 8'(({2'd0, (~run_dt0 | run_dt2) ? 7'd0 : run_left[19:13], run_dt2 ? run_dt1 : (run_dt0 ? run_left[12:0] : 13'd64)} - 22'd1) >> 2) : run_aw_m0[7:0]};
    run_axis_m0 <= (axis_valid & ~(run_axis_rp ^ run_axis_wp)) ? axis_data : run_axis_m0;
    run_desc_m0 <= (desc_valid & ~(run_desc_wp ^ run_desc_rp)) ? desc_data : run_desc_m0;
    run_ent_m0 <= {run_dt13 ? (run_desc_m0[27:8] - run_left) : run_ent_m0[45:26], run_dt13 ? run_desc_m0[7:0] : run_ent_m0[25:18], run_dt13 ? (run_dt6 ? run_axis_m0[16:9] : run_e_id) : run_ent_m0[17:10], run_dt13 ? (run_dt6 ? run_axis_m0[8:1] : run_e_dest) : run_ent_m0[9:2], run_dt13 ? (run_dt6 ? run_axis_m0[0] : run_e_user) : run_ent_m0[1], run_dt13 ? (run_dt3 | (run_dt6 ? run_axis_m0[17] : run_ended)) : run_ent_m0[0]};
    run_w_m0 <= {run_dt12 ? (((4'd15 >> {1'd0, (run_dt3 & run_dt8) ? (2'd0 - run_desc_m0[9:8]) : 2'd0}) & (run_dt6 ? run_axis_m0[21:18] : 4'd0)) & {run_fmask, run_fmask, run_fmask, run_fmask}) : run_w_m0[4:1], run_dt12 ? run_dt8 : run_w_m0[0]};
  end

  // run_xing
  always_comb begin
    aw_valid = ~(run_aw_rp == run_aw_wp);
    aw_data = run_aw_m0;
    axis_ready = ~(run_axis_rp ^ run_axis_wp);
    desc_ready = ~(run_desc_wp ^ run_desc_rp);
    ent_valid = ~(run_ent_wp == run_ent_rp);
    ent_data = run_ent_m0;
    w_valid = ~(run_w_wp == run_w_rp);
    w_data = {run_rd, run_w_m0};
  end

endmodule
