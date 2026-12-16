// Self-checking testbench for mulN (registered-I/O harness plus STAGES
// pipeline registers: sampled 1 ns after each edge, the product of the vector
// applied 1 + STAGES edges earlier is visible). Corner cases plus 20000
// random. Compile with -DDUT=<module>; variant copies define P_WIDTH,
// P_STAGES (and P_PPG, P_RED, P_FINAL; unused here). Prints PASS or FAIL.
`ifndef DUT
`define DUT mulN
`endif
`ifndef P_WIDTH
`define P_WIDTH 16
`endif
`ifndef P_STAGES
`define P_STAGES 0
`endif
module tb;
  localparam W = `P_WIDTH;
  localparam S = `P_STAGES;
  reg clk = 0;
  always #5 clk = ~clk;
  reg  [W-1:0] a, b;
  wire [2*W-1:0] p;
  `DUT dut (.clk(clk), .a(a), .b(b), .p(p));
  reg [2*W-1:0] exp [0:7];
  reg [63:0] r1, r2;
  integer n, errs, k, j;
  task apply(input [W-1:0] x, input [W-1:0] y);
    begin
      a = x; b = y;
      @(posedge clk); #1;
      for (j = 7; j > 0; j = j - 1) exp[j] = exp[j-1];
      exp[0] = {{W{1'b0}}, x} * {{W{1'b0}}, y};
      if (n >= 1 + S && p !== exp[1 + S]) begin
        errs = errs + 1;
        if (errs < 10) $display("MISMATCH got %h exp %h", p, exp[1 + S]);
      end
      n = n + 1;
    end
  endtask
  initial begin
    n = 0; errs = 0;
    apply(0,0); apply({W{1'b1}},1); apply({W{1'b1}},{W{1'b1}});
    apply({1'b1,{(W-1){1'b0}}},{1'b1,{(W-1){1'b0}}}); apply({(W/2){2'b01}},{(W/2){2'b10}});
    apply({W{1'b1}},0); apply(1,{1'b0,{(W-1){1'b1}}});
    for (k = 0; k < 20000; k = k + 1) begin
      r1 = {$random, $random}; r2 = {$random, $random};
      apply(r1[W-1:0], r2[W-1:0]);
    end
    for (k = 0; k < 5; k = k + 1) apply(0,0);
    if (errs == 0) $display("PASS %0d vectors", n-1-S); else $display("FAIL %0d errors", errs);
    $finish;
  end
endmodule
