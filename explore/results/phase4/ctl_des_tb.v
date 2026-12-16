// ctl_des_tb.v: batch 9.3d. DUT (`DUT, a cdes_<stall> rung design) vs REF (unpipelined fw-des emit) on N random
// requests; each side has its own random valid gaps and (unless `ALWAYS_READY, for `none`) random rsp_ready.
// Output streams compared in order. Driven by explore/results/phase4/ctl_des_tb.sh.
`timescale 1ns/1ps
module tb;
  localparam N = 200;
  reg clk = 0, rst = 1;
  always #5 clk = ~clk;
  reg [120:0] items [0:N-1];
  reg [63:0] ref_out [0:N-1], dut_out [0:N-1];
  integer i, di = 0, ri = 0, dout = 0, rout = 0, errs = 0, cyc = 0;
  reg dv = 0, rv = 0, dr = 0, rr = 0;
  wire d_rdy, r_rdy, d_ov, r_ov; wire [63:0] d_od, r_od;
  `DUT dut(.clk(clk), .rst(rst), .u_des_req_valid(dv), .u_des_req_ready(d_rdy), .u_des_req_data(items[di % N]),
           .u_des_rsp_valid(d_ov), .u_des_rsp_ready(dr), .u_des_rsp_data(d_od));
  ref_des rf(.clk(clk), .rst(rst), .u_des_req_valid(rv), .u_des_req_ready(r_rdy), .u_des_req_data(items[ri % N]),
           .u_des_rsp_valid(r_ov), .u_des_rsp_ready(rr), .u_des_rsp_data(r_od));
  initial begin
    for (i = 0; i < N; i = i + 1) items[i] = {$random, $random, $random, $random};
    repeat (3) @(posedge clk); rst <= 0;
  end
  always @(posedge clk) if (!rst) begin
    cyc <= cyc + 1;
    if (dv && d_rdy) di = di + 1;
    if (rv && r_rdy) ri = ri + 1;
    if (r_ov && rr) begin ref_out[rout] = r_od; rout = rout + 1; end
    if (d_ov && dr) begin dut_out[dout] = d_od; dout = dout + 1; end
    dv <= (di < N) && ($random % 4 != 0);
    rv <= (ri < N) && ($random % 4 != 0);
`ifdef ALWAYS_READY
    dr <= 1;
`else
    dr <= ($random % 3 != 0);
`endif
    rr <= ($random % 3 != 0);
    if ((dout >= N && rout >= N) || cyc > 40000) begin
      for (i = 0; i < N; i = i + 1) if (dut_out[i] !== ref_out[i]) begin
        errs = errs + 1; if (errs < 5) $display("MISMATCH %0d: dut %h ref %h", i, dut_out[i], ref_out[i]);
      end
      $display("%s dout=%0d rout=%0d errs=%0d cycles=%0d", (errs == 0 && dout == N && rout == N) ? "PASS" : "FAIL",
               dout, rout, errs, cyc);
      $finish;
    end
  end
endmodule
