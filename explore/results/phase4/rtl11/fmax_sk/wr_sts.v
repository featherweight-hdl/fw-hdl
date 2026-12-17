// fmax wr_sts (hand): as lp (entry straight from wr_eng, lp L7); b_ready and sts_valid are flops (F1).
// Source: wr_eng_pkg.sv wr_sts::run.
module wr_sts (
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
  logic       busy;   // entry taken, waiting for its B
  logic       last;
  logic       sval;   // status waiting for sts_ready
  logic [1:0] bresp;  // sticky: last error response of the descriptor
  logic [1:0] bnew;
  logic [19:0] s_len;
  logic [7:0]  s_tag;
  logic [7:0]  s_id;
  logic [7:0]  s_dest;
  logic        s_user;

  assign ent_ready = !busy && !sval;
  assign b_ready   = busy;
  assign sts_valid = sval;
  assign bnew = b_data.resp[1] ? b_data.resp : bresp;
  assign sts_data.len  = s_len;
  assign sts_data.tag  = s_tag;
  assign sts_data.id   = s_id;
  assign sts_data.dest = s_dest;
  assign sts_data.user = s_user;
  assign sts_data.error = {1'b0, bresp[1], bresp[1], bresp[1] & bresp[0]};

  always_ff @(posedge clk) begin
    if (rst) begin
      busy  <= 1'b0;
      sval  <= 1'b0;
      bresp <= 2'b00;
    end else begin
      if (ent_valid && ent_ready) begin
        busy <= 1'b1;
      end
      if (busy && b_valid) begin
        busy  <= 1'b0;
        bresp <= bnew;
        sval  <= last;
      end
      if (sval && sts_ready) begin
        sval  <= 1'b0;
        bresp <= 2'b00;
      end
    end
  end

  // datapath: no reset, loaded only on a transfer
  always_ff @(posedge clk) begin
    if (ent_valid && ent_ready) begin
      last <= ent_data.last;
      if (ent_data.last) begin
        s_len <= ent_data.len;
        s_tag <= ent_data.tag;
        s_id   <= ent_data.id;
        s_dest <= ent_data.dest;
        s_user <= ent_data.user;
      end
    end
  end
endmodule
