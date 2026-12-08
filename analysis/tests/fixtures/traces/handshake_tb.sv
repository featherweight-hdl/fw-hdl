// Bench for ../sv/handshake.sv; writes handshake.vcd (fixture for traces tests).
// Regenerate: see PROVENANCE.md.
`timescale 1ns/1ns
module tb;
  reg clk = 0, rst_n = 0, go = 1;
  reg [7:0] din = 0;
  wire [7:0] q0, q1;
  handshake dut(.clk(clk), .rst_n(rst_n), .go(go), .din(din), .q0(q0), .q1(q1));
  always #5 clk = ~clk;
  integer i;
  initial begin
    $dumpfile("handshake.vcd");
    $dumpvars(0, tb);
    // prod_bad has no reset: start it valid, and clear the consumers' busy (no reset either)
    #1 dut.p1.out_valid = 1; dut.c0.busy = 0; dut.c1.busy = 0;
    @(negedge clk); rst_n = 1;
    for (i = 0; i < 40; i = i + 1) begin
      @(negedge clk);
      go = (i < 24) || (i % 4) < 2;  // p1 deadlocks once go is low at a fire
      din = din + 1;
    end
    $finish;
  end
endmodule
