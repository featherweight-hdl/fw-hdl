// Self-checking testbench for mul16. Sampled 1 ns after each edge, p holds
// the product of the vector applied two edges earlier. Prints PASS or FAIL.
module tb;
  reg clk = 0;
  always #5 clk = ~clk;
  reg [15:0] a, b; wire [31:0] p;
  mul16 dut (.clk(clk), .a(a), .b(b), .p(p));
  reg [31:0] exp [0:2];
  integer n, errs, k;
  task apply(input [15:0] x, input [15:0] y);
    begin
      a = x; b = y;
      @(posedge clk); #1;
      exp[2] = exp[1]; exp[1] = exp[0]; exp[0] = x * y;
      if (n >= 1 && p !== exp[1]) begin
        errs = errs + 1;
        if (errs < 10) $display("MISMATCH got %h exp %h", p, exp[1]);
      end
      n = n + 1;
    end
  endtask
  initial begin
    n = 0; errs = 0;
    apply(0,0); apply(16'hffff,16'hffff); apply(16'hffff,1); apply(1,16'hffff);
    apply(16'h8000,16'h8000); apply(16'h5555,16'haaaa);
    for (k = 0; k < 20000; k = k + 1) apply($random, $random);
    apply(0,0);
    if (errs == 0) $display("PASS %0d vectors", n-1); else $display("FAIL %0d errors", errs);
    $finish;
  end
endmodule
