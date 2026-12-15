// Self-checking testbench for addN (registered-I/O harness: sampled 1 ns
// after each edge, the result of the vector applied one edge earlier is
// visible). Corner cases plus 20000 random. Compile with -DDUT=<module>;
// variant copies define P_WIDTH (and P_ARCH). Prints PASS or FAIL.
`ifndef DUT
`define DUT addN
`endif
`ifndef P_WIDTH
`define P_WIDTH 32
`endif
module tb;
  localparam W = `P_WIDTH;
  reg clk = 0;
  always #5 clk = ~clk;
  reg  [W-1:0] a, b; reg cin;
  wire [W-1:0] sum; wire cout;
  `DUT dut (.clk(clk), .a(a), .b(b), .cin(cin), .sum(sum), .cout(cout));
  reg [W:0] exp [0:2];
  reg [63:0] r1, r2;
  integer n, errs, k;
  task apply(input [W-1:0] x, input [W-1:0] y, input ci);
    begin
      a = x; b = y; cin = ci;
      @(posedge clk); #1;
      exp[2] = exp[1]; exp[1] = exp[0]; exp[0] = {1'b0,x} + {1'b0,y} + ci;
      if (n >= 1 && {cout, sum} !== exp[1]) begin
        errs = errs + 1;
        if (errs < 10) $display("MISMATCH got %h exp %h", {cout,sum}, exp[1]);
      end
      n = n + 1;
    end
  endtask
  initial begin
    n = 0; errs = 0;
    apply(0,0,0); apply({W{1'b1}},1,0); apply({W{1'b1}},0,1);
    apply({W{1'b1}},{W{1'b1}},1); apply({1'b1,{(W-1){1'b0}}},{1'b1,{(W-1){1'b0}}},0);
    apply({(W/2){2'b01}},{(W/2){2'b10}},1); apply({1'b0,{(W-1){1'b1}}},0,1);
    for (k = 0; k < 20000; k = k + 1) begin
      r1 = {$random, $random}; r2 = {$random, $random};
      apply(r1[W-1:0], r2[W-1:0], $random);
    end
    apply(0,0,0); apply(0,0,0);
    if (errs == 0) $display("PASS %0d vectors", n-1); else $display("FAIL %0d errors", errs);
    $finish;
  end
endmodule
