// Self-checking testbench for the 32-bit adders (registered-I/O harness:
// sampled 1 ns after each edge, the result of
// the vector applied one edge earlier is visible). Corner cases plus 20000 random.
// Compile with -DDUT=<module>. Prints PASS or FAIL.
`ifndef DUT
`define DUT add32_ripple
`endif
module tb;
  reg clk = 0;
  always #5 clk = ~clk;
  reg  [31:0] a, b; reg cin;
  wire [31:0] sum; wire cout;
  `DUT dut (.clk(clk), .a(a), .b(b), .cin(cin), .sum(sum), .cout(cout));
  reg [32:0] exp [0:2];
  integer n, errs, k;
  task apply(input [31:0] x, input [31:0] y, input ci);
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
    apply(0,0,0); apply(32'hffffffff,1,0); apply(32'hffffffff,0,1);
    apply(32'hffffffff,32'hffffffff,1); apply(32'h80000000,32'h80000000,0);
    apply(32'h55555555,32'haaaaaaaa,1); apply(32'h7fffffff,0,1);
    for (k = 0; k < 20000; k = k + 1) apply($random, $random, $random);
    apply(0,0,0); apply(0,0,0);
    if (errs == 0) $display("PASS %0d vectors", n-1); else $display("FAIL %0d errors", errs);
    $finish;
  end
endmodule
