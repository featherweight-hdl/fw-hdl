// fmax rd_data (hand): cmd slot (source rd_cmd_chan, depth 1) with precomputed fields (F4), skid buffers on R and
// AXIS (F1), look-ahead last (F5), one-hot AND-OR shifter. Beat rules as lp (lp/NOTES.md L2/L3/L6).
// Source: rd_eng_pkg.sv rd_data::run.
module rd_data #(parameter bit UNAL = 1'b0) (
  input logic clk,
  input logic rst,
  input logic go,
  output logic cmd_free,
  input logic [20 - $clog2(($bits(rd_eng_top_types_pkg::rd_r_t) - 2) / 8):0] c_cnt,
  input logic c_l0,
  input logic c_nor,
  input logic c_pre,
  input logic [($bits(rd_eng_top_types_pkg::rd_r_t) - 2) / 8 - 1:0] c_sel,
  input logic [($bits(rd_eng_top_types_pkg::rd_r_t) - 2) / 8 - 1:0] c_keep,
  input rd_eng_top_types_pkg::rd_desc_t c_desc,
  output logic axis_valid,
  input logic axis_ready,
  output rd_eng_top_types_pkg::rd_axis_t axis_data,
  input logic r_valid,
  output logic r_ready,
  input rd_eng_top_types_pkg::rd_r_t r_data,
  output logic sts_valid,
  input logic sts_ready,
  output rd_eng_top_types_pkg::rd_sts_t sts_data
);
  localparam int DW = $bits(rd_eng_top_types_pkg::rd_r_t) - 2;
  localparam int STRB = DW / 8;
  localparam int BS = $clog2(STRB);
  localparam int CCW = 20 - BS + 1;

  // cmd slot (k_*): loaded on go, moved to the active registers on load
  logic           cv;
  logic [CCW-1:0] k_cnt;
  logic           k_l0, k_nor, k_pre;
  logic [STRB-1:0] k_sel, k_keep;
  logic [7:0]     k_tag, k_id, k_dest;
  logic           k_user;

  // active command
  logic           act, pre, sts, last;
  logic [CCW-1:0] cnt;
  logic           no_r;
  logic [STRB-1:0] sel, kp;
  logic [7:0]     tag, id, dest;
  logic           user;
  logic           e1, e0;
  logic [DW-1:0]  save;

  logic load;
  assign load     = cv && !act && !sts;
  assign cmd_free = !cv || load;

  // skid buffers (F1)
  logic rv, o_rdy, o_v, r_take;
  rd_eng_top_types_pkg::rd_r_t    rq;
  rd_eng_top_types_pkg::rd_axis_t o_d;
  rd_fmax_skid #(.W($bits(rd_eng_top_types_pkg::rd_r_t))) rs (
    .clk(clk), .rst(rst),
    .in_valid(r_valid), .in_ready(r_ready), .in_data(r_data),
    .out_valid(rv), .out_ready(r_take), .out_data(rq)
  );
  rd_fmax_skid #(.W($bits(rd_eng_top_types_pkg::rd_axis_t))) os (
    .clk(clk), .rst(rst),
    .in_valid(o_v), .in_ready(o_rdy), .in_data(o_d),
    .out_valid(axis_valid), .out_ready(axis_ready), .out_data(axis_data)
  );

  logic use_r, obeat;
  assign use_r  = !(UNAL && last && no_r);
  assign o_v    = act && !(UNAL && pre) && (rv || !use_r);
  assign obeat  = o_v && o_rdy;
  assign r_take = rv && act && ((UNAL && pre) || (use_r && o_rdy));

  // data: hi when off = 0, else {hi, save}[8k +: DW] for off = k (F4)
  logic [DW-1:0]   hi, sh;
  logic [2*DW-1:0] cat;
  assign hi  = use_r ? rq.data : save;
  assign cat = {hi, save};
  always_comb begin
    sh = {DW{sel[0]}} & hi;
    for (int k = 1; k < STRB; k++) sh = sh | ({DW{sel[k]}} & cat[8*k +: DW]);
  end
  assign o_d.data = UNAL ? sh : rq.data;
  assign o_d.keep = last ? kp : {STRB{1'b1}};
  assign o_d.last = last;
  assign o_d.id   = id;
  assign o_d.dest = dest;
  assign o_d.user = user;
  assign sts_valid      = sts;
  assign sts_data.tag   = tag;
  assign sts_data.error = {1'b0, e1, 1'b0, e1 & e0};

  always_ff @(posedge clk) begin
    if (rst) begin
      cv  <= 1'b0;
      act <= 1'b0;
      pre <= 1'b0;
      sts <= 1'b0;
    end else begin
      if (go) cv <= 1'b1;
      else if (load) cv <= 1'b0;
      if (load) begin
        act <= 1'b1;
        pre <= UNAL && k_pre;
      end else begin
        if (UNAL && pre && r_take) pre <= 1'b0;
        if (obeat && last) begin
          act <= 1'b0;
          sts <= 1'b1;
        end
      end
      if (sts && sts_ready) sts <= 1'b0;
    end
  end

  always_ff @(posedge clk) begin
    if (go) begin
      k_cnt  <= c_cnt;
      k_l0   <= c_l0;
      k_nor  <= c_nor;
      k_pre  <= c_pre;
      k_sel  <= UNAL ? c_sel : STRB'(1);
      k_keep <= c_keep;
      k_tag  <= c_desc.tag;
      k_id   <= c_desc.id;
      k_dest <= c_desc.dest;
      k_user <= c_desc.user;
    end
    if (load) begin
      cnt  <= k_cnt;
      last <= k_l0;
      no_r <= UNAL && k_nor;
      sel  <= k_sel;
      kp   <= k_keep;
      tag  <= k_tag;
      id   <= k_id;
      dest <= k_dest;
      user <= k_user;
      e1   <= 1'b0;
    end else begin
      if (obeat) begin
        cnt  <= cnt - 1'b1;
        last <= cnt == CCW'(1);
      end
      if (r_take && rq.resp[1]) begin
        e1 <= 1'b1;
        e0 <= rq.resp[0];
      end
    end
    if (UNAL && r_take) save <= rq.data;
  end
endmodule
