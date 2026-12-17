module wr_sts_chan(
  input logic clk,
  input logic rst,
  input logic i_valid,
  output logic i_ready,
  input wr_eng_top_types_pkg::wr_ent_t i_data,
  output logic o_valid,
  input logic o_ready,
  output wr_eng_top_types_pkg::wr_ent_t o_data
);

  logic run_i_wp;
  logic run_i_rp;
  logic [45:0] run_i_m0;
  logic run_o_rp;
  logic [45:0] run_o_m0;

  // run
  always_ff @(posedge clk) begin
    if (rst) begin
      run_i_wp <= 1'd0;
      run_i_rp <= 1'd0;
      run_o_rp <= 1'd0;
    end else begin
      run_i_wp <= (~(run_i_wp ^ run_i_rp) & i_valid) ? (run_i_wp + 1'd1) : run_i_wp;
      run_i_rp <= (~(run_o_rp ^ run_i_rp) & ~(run_i_wp == run_i_rp)) ? (1'd1 + run_i_rp) : run_i_rp;
      run_o_rp <= (o_ready & ~(run_o_rp == run_i_rp)) ? (run_o_rp + 1'd1) : run_o_rp;
    end
  end

  // run_d
  always_ff @(posedge clk) begin
    run_i_m0 <= (~(run_i_wp ^ run_i_rp) & i_valid) ? i_data : run_i_m0;
    run_o_m0 <= (~(run_o_rp ^ run_i_rp) & ~(run_i_wp == run_i_rp)) ? run_i_m0 : run_o_m0;
  end

  // run_xing
  always_comb begin
    i_ready = ~(run_i_wp ^ run_i_rp);
    o_valid = ~(run_o_rp == run_i_rp);
    o_data = run_o_m0;
  end

endmodule
