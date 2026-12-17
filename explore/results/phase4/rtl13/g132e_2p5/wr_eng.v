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
  logic run_bv;
  logic [6:0] run_bq;
  logic [3:0] run_lq;
  logic [17:0] run_done_b;
  logic run_fmask;
  logic [31:0] run_rd;
  logic [7:0] run_e_id;
  logic [7:0] run_e_dest;
  logic run_e_user;
  logic run_aw_wp;
  logic run_aw_rp;
  logic [19:0] run_aw_m0;
  logic run_desc_wp;
  logic run_desc_rp;
  logic [43:0] run_desc_m0;
  logic run_ent_wp;
  logic run_ent_rp;
  logic [45:0] run_ent_m0;
  logic [1:0] run_w_wp;
  logic [1:0] run_w_rp;
  logic [36:0] run_w_m0;
  logic [36:0] run_w_m1;
  logic run_in_left_cz0;
  logic run_in_left_cz1;
  logic run_in_left_cz2;
  logic run_in_left_cz3;
  logic run_in_left_cz4;
  logic run_out_left_cz0;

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
    logic [7:0] run_t8;
    logic [19:0] run_t9;
    logic [17:0] run_t10;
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
    logic [11:0] run_t27;
    logic run_t28;
    logic [6:0] run_t29;
    logic run_t30;
    logic run_t31;
    logic run_t32;
    logic run_t33;
    logic run_t34;
    logic run_t35;
    logic run_t36;
    logic run_t37;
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
      run_bv <= 1'd0;
      run_bq <= 7'd0;
      run_lq <= 4'd0;
      run_done_b <= 18'd0;
      run_fmask <= 1'd0;
      run_rd <= 32'd0;
      run_e_id <= 8'd0;
      run_e_dest <= 8'd0;
      run_e_user <= 1'd0;
      run_aw_wp <= 1'd0;
      run_aw_rp <= 1'd0;
      run_desc_wp <= 1'd0;
      run_desc_rp <= 1'd0;
      run_ent_wp <= 1'd0;
      run_ent_rp <= 1'd0;
      run_w_wp <= 2'd0;
      run_w_rp <= 2'd0;
      run_in_left_cz0 <= 1'd1;
      run_in_left_cz1 <= 1'd1;
      run_in_left_cz2 <= 1'd1;
      run_in_left_cz3 <= 1'd1;
      run_in_left_cz4 <= 1'd1;
      run_out_left_cz0 <= 1'd1;
    end else begin
      run_t0 = 13'd0 == run_left[19:7];
      run_t1 = run_t0 & (run_left[6:0] == 7'd0);
      run_t2 = run_fin | run_t1;
      run_t3 = (((run_t2 & run_ended) & run_run) & ~run_bon) & run__state;
      run_t4 = run_desc_wp ^ run_desc_rp;
      run_t5 = ~run_run & ~(run_desc_wp == run_desc_rp);
      run_t6 = ~(run_aw_rp ^ run_aw_wp);
      run_t7 = ((((run_bv & ~run_fin) & run_run) & ~run_bon) & run__state) & run_t6;
      run_t8 = {1'd0, run_bq};
      run_t9 = run_desc_m0[27:8] + 20'd3;
      run_t10 = run_in_left - 18'd1;
      run_t11 = ~((((run_in_left_cz3 & run_in_left_cz0) & run_in_left_cz2) & run_in_left_cz4) & run_in_left_cz1);
      run_t12 = run_t11 & ~run_ended;
      run_t13 = ~run_t12;
      run_t14 = axis_valid | run_t13;
      run_t15 = ~(2'd2 == (run_w_rp ^ run_w_wp));
      run_t16 = ~run_out_left_cz0 | ~(run_ent_wp ^ run_ent_rp);
      run_t17 = (((((run_t16 & run_t15) & run__state) & run_t14) & run_t11) & run_bon) & ~run_ended;
      run_t18 = ~run_t5;
      run_t19 = run_t12 ? axis_data[17] : run_ended;
      run_t20 = (((run_t16 & run_t15) & run__state) & run_t14) & run_bon;
      run_t21 = ((((run_t16 & run_t15) & run__state) & run_t14) & run_bon) & run_t13;
      run_t22 = run_t21 | run_t17;
      run_t23 = (~run_w_wp[0] & run_t22) | (run_w_wp[0] & run_t22);
      run_t24 = run_out_left_cz0 & run_t23;
      run_t25 = ~run_out_left_cz0 & run_t23;
      run_t26 = ~run_t1;
      run_t27 = 12'd0 - run_addr[11:0];
      run_t28 = {~1'((13'd0 - {1'd0, run_addr[11:0]}) >> 12), run_t27} < 13'd64;
      run_t29 = run_t28 ? (7'd0 - run_addr[6:0]) : 7'd64;
      run_t30 = run_left[6:0] < run_t29;
      run_t31 = (((run_run & ~(run_t0 & run_t30)) & run__state) & ~run_bv) & run_t26;
      run_t32 = ((((run_t0 & run_run) & run__state) & ~run_bv) & run_t26) & run_t30;
      run_t33 = run_t5 ? (run_t9[5:2] == 4'd0) : run_in_left_cz0;
      run_t34 = run_t5 ? (4'd0 == run_t9[9:6]) : run_in_left_cz1;
      run_t35 = run_t5 ? (4'd0 == run_t9[13:10]) : run_in_left_cz2;
      run_t36 = run_t5 ? (run_t9[17:14] == 4'd0) : run_in_left_cz3;
      run_t37 = run_t5 ? (run_t9[19:18] == 2'd0) : run_in_left_cz4;
      run__state <= 1'd1;
      run_run <= run_t4 & ~run_t3;
      run_addr <= {run_t5 ? run_desc_m0[43:35] : (((((((run_bv & ~run_fin) & 1'((run_t8 + {1'd0, run_addr[6:0]}) >> 7)) & run_run) & ~run_bon) & run__state) & run_t6) ? (run_addr[15:7] + 9'd1) : run_addr[15:7]), run_t7 ? (run_bq + run_addr[6:0]) : (run_t5 ? (run_desc_m0[34:28] & 7'd124) : run_addr[6:0])};
      run_left <= {run_t5 ? run_desc_m0[27:15] : (((((((run_bv & ~run_fin) & run_run) & ~run_bon) & run__state) & run_t6) & 1'(({1'd0, run_left[6:0]} - run_t8) >> 7)) ? (run_left[19:7] - 13'd1) : run_left[19:7]), run_t7 ? (run_left[6:0] - run_bq) : (run_t5 ? run_desc_m0[14:8] : run_left[6:0])};
      run_in_left <= run_t17 ? run_t10 : (run_t5 ? run_t9[19:2] : run_in_left);
      run_ended <= (((((run_t2 & run_run) & ~run_bon) & run__state) & axis_valid) & ~run_ended) ? axis_data[17] : (run_t20 ? run_t19 : (run_t18 & run_ended));
      run_fin <= run_t20 ? run_t19 : (run_fin & run_t18);
      run_bon <= ~run_t24 & (run_t7 | run_bon);
      run_out_left <= run_t25 ? (run_out_left - 4'd1) : (run_t7 ? run_lq : run_out_left);
      run_bv <= ~run_t7 & (((run_bv & run_t18) & run__state) | (((run_run & run__state) & ~run_bv) & run_t26));
      run_bq <= run_t32 ? run_left[6:0] : (run_t31 ? run_t29 : run_bq);
      run_lq <= run_t32 ? 4'(({2'd0, run_left} - 22'd1) >> 2) : (run_t31 ? 4'(({2'd0, run_t28 ? run_t27 : 12'd64} - 14'd1) >> 2) : run_lq);
      run_done_b <= {run_t5 ? 13'd0 : (((((((run_bv & ~run_fin) & run_run) & ~run_bon) & run__state) & 1'(({1'd0, run_done_b[4:0], run_addr[1:0]} + run_t8) >> 7)) & run_t6) ? (13'd1 + run_done_b[17:5]) : run_done_b[17:5]), run_t7 ? 5'((run_bq + {run_done_b[4:0], run_addr[1:0]}) >> 2) : (run_t5 ? 5'd0 : run_done_b[4:0])};
      run_fmask <= (run_fmask | run_t20) | run_t5;
      run_rd <= run_t17 ? axis_data[53:22] : run_rd;
      run_e_id <= run_t17 ? axis_data[16:9] : run_e_id;
      run_e_dest <= run_t17 ? axis_data[8:1] : run_e_dest;
      run_e_user <= run_t17 ? axis_data[0] : run_e_user;
      run_aw_wp <= run_t7 ? (1'd1 + run_aw_wp) : run_aw_wp;
      run_aw_rp <= (aw_ready & ~(run_aw_rp == run_aw_wp)) ? (run_aw_rp + 1'd1) : run_aw_rp;
      run_desc_wp <= (desc_valid & ~run_t4) ? (1'd1 + run_desc_wp) : run_desc_wp;
      run_desc_rp <= run_t3 ? (1'd1 + run_desc_rp) : run_desc_rp;
      run_ent_wp <= run_t24 ? (1'd1 + run_ent_wp) : run_ent_wp;
      run_ent_rp <= (~(run_ent_wp == run_ent_rp) & ent_ready) ? (1'd1 + run_ent_rp) : run_ent_rp;
      run_w_wp <= run_t20 ? (2'd1 + run_w_wp) : run_w_wp;
      run_w_rp <= (~(run_w_rp == run_w_wp) & w_ready) ? (run_w_rp + 2'd1) : run_w_rp;
      run_in_left_cz0 <= run_t20 ? (run_t21 ? run_t33 : (4'd1 == run_in_left[3:0])) : run_t33;
      run_in_left_cz1 <= run_t20 ? (run_t21 ? run_t34 : (run_t10[7:4] == 4'd0)) : run_t34;
      run_in_left_cz2 <= run_t20 ? (run_t21 ? run_t35 : (run_t10[11:8] == 4'd0)) : run_t35;
      run_in_left_cz3 <= run_t20 ? (run_t21 ? run_t36 : (4'd0 == run_t10[15:12])) : run_t36;
      run_in_left_cz4 <= run_t20 ? (run_t21 ? run_t37 : (2'd0 == run_t10[17:16])) : run_t37;
      run_out_left_cz0 <= run_t25 ? (4'd1 == run_out_left) : (run_t7 ? (run_lq == 4'd0) : run_out_left_cz0);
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
    logic run_dt9;
    logic run_dt10;
    logic run_dt11;
    logic run_dt12;
    logic [3:0] run_dt13;
    logic [31:0] run_dt14;
    run_dt0 = ((((run_bv & ~run_fin) & run_run) & ~run_bon) & run__state) & ~(run_aw_rp ^ run_aw_wp);
    run_dt1 = run_left[6:0] == 7'd0;
    run_dt2 = 13'd0 == run_left[19:7];
    run_dt3 = ~((((run_in_left_cz3 & run_in_left_cz0) & run_in_left_cz2) & run_in_left_cz4) & run_in_left_cz1);
    run_dt4 = run_dt3 & ~run_ended;
    run_dt5 = ~run_dt4;
    run_dt6 = axis_valid | run_dt5;
    run_dt7 = ~(2'd2 == (run_w_rp ^ run_w_wp));
    run_dt8 = ~run_out_left_cz0 | ~(run_ent_wp ^ run_ent_rp);
    run_dt9 = (((((run_dt8 & run_dt7) & run__state) & run_dt6) & run_bon) & run_dt5) | ((((((run_dt8 & run_dt7) & run__state) & run_dt6) & run_dt3) & run_bon) & ~run_ended);
    run_dt10 = run_w_wp[0] & run_dt9;
    run_dt11 = ~run_w_wp[0] & run_dt9;
    run_dt12 = run_out_left_cz0 & (run_dt11 | run_dt10);
    run_dt13 = ((run_dt4 ? axis_data[21:18] : 4'd0) & (4'd15 >> {1'd0, ((run_dt2 & run_out_left_cz0) & run_dt1) ? (2'd0 - run_desc_m0[9:8]) : 2'd0})) & {run_fmask, run_fmask, run_fmask, run_fmask};
    run_dt14 = run_dt4 ? axis_data[53:22] : run_rd;
    run_aw_m0 <= {run_dt0 ? run_addr : run_aw_m0[19:4], run_dt0 ? run_lq : run_aw_m0[3:0]};
    run_desc_m0 <= (desc_valid & ~(run_desc_wp ^ run_desc_rp)) ? desc_data : run_desc_m0;
    run_ent_m0 <= {run_dt12 ? run_done_b : run_ent_m0[45:28], run_dt12 ? run_addr[1] : run_ent_m0[27], run_dt12 ? run_addr[0] : run_ent_m0[26], run_dt12 ? run_desc_m0[7:0] : run_ent_m0[25:18], run_dt12 ? (run_dt4 ? axis_data[16:9] : run_e_id) : run_ent_m0[17:10], run_dt12 ? (run_dt4 ? axis_data[8:1] : run_e_dest) : run_ent_m0[9:2], run_dt12 ? (run_dt4 ? axis_data[0] : run_e_user) : run_ent_m0[1], run_dt12 ? ((run_dt4 ? axis_data[17] : run_ended) | (run_dt2 & run_dt1)) : run_ent_m0[0]};
    run_w_m0 <= {run_dt11 ? run_dt14 : run_w_m0[36:5], run_dt11 ? run_dt13 : run_w_m0[4:1], run_dt11 ? run_out_left_cz0 : run_w_m0[0]};
    run_w_m1 <= {run_dt10 ? run_dt14 : run_w_m1[36:5], run_dt10 ? run_dt13 : run_w_m1[4:1], run_dt10 ? run_out_left_cz0 : run_w_m1[0]};
  end

  // run_xing
  always_comb begin
    logic run_c0;
    run_c0 = ~((((run_in_left_cz3 & run_in_left_cz0) & run_in_left_cz2) & run_in_left_cz4) & run_in_left_cz1);
    aw_valid = ~(run_aw_rp == run_aw_wp);
    aw_data = {run_aw_m0[19:4], 4'd0, run_aw_m0[3:0]};
    axis_ready = (((((((~run_out_left_cz0 | ~(run_ent_wp ^ run_ent_rp)) & ~(2'd2 == (run_w_rp ^ run_w_wp))) & run__state) & (axis_valid | ~(run_c0 & ~run_ended))) & run_c0) & run_bon) & ~run_ended) | ((((((run_fin | ((13'd0 == run_left[19:7]) & (run_left[6:0] == 7'd0))) & run_run) & ~run_bon) & run__state) & axis_valid) & ~run_ended);
    desc_ready = ~(run_desc_wp ^ run_desc_rp);
    ent_valid = ~(run_ent_wp == run_ent_rp);
    ent_data = run_ent_m0;
    w_valid = ~(run_w_rp == run_w_wp);
    w_data = run_w_rp[0] ? run_w_m1 : run_w_m0;
  end

endmodule
