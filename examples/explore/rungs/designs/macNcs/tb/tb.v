// Self-checking testbench for macN: one new (a, b) every FOLD edges from the
// first edge after rst; after edge v*FOLD + FOLD + STAGES (edges counted from
// 0 at the first load) acc must equal the sum of products of vectors 0..v
// (mod 2^(2W)). Corner cases plus 4000 random, a second rst, then more.
// Compile with -DDUT=<module>; variant copies define P_WIDTH, P_FOLD,
// P_STAGES (others unused). Prints PASS or FAIL.
`ifndef DUT
`define DUT macNcs
`endif
`ifndef P_WIDTH
`define P_WIDTH 32
`endif
`ifndef P_FOLD
`define P_FOLD 1
`endif
`ifndef P_STAGES
`define P_STAGES 0
`endif
module tb;
  localparam W = `P_WIDTH;
  localparam F = `P_FOLD;
  localparam S = `P_STAGES + 2;   // + read-add latency (macNcs)
  localparam NV = 4100;
  reg clk = 0;
  always #5 clk = ~clk;
  reg rst = 1;
  reg  [W-1:0] a = 0, b = 0;
  wire [2*W-1:0] acc;
  `DUT dut (.clk(clk), .rst(rst), .a(a), .b(b), .acc(acc));
  reg [2*W-1:0] sum [0:NV-1];
  reg [2*W-1:0] run;
  reg [63:0] r1, r2;
  integer e, nv, errs, checks, k, v;
  // One edge; then check the vector whose sum is due at this edge.
  task tick;
    begin
      @(posedge clk); #1;
      if (e >= F + S && (e - F - S) % F == 0) begin
        v = (e - F - S) / F;
        if (v < nv) begin
          checks = checks + 1;
          if (acc !== sum[v]) begin
            errs = errs + 1;
            if (errs < 10) $display("MISMATCH v=%0d got %h exp %h", v, acc, sum[v]);
          end
        end
      end
      e = e + 1;
    end
  endtask
  task apply(input [W-1:0] x, input [W-1:0] y);
    integer i;
    begin
      a = x; b = y;
      run = run + {{W{1'b0}}, x} * {{W{1'b0}}, y};
      sum[nv] = run; nv = nv + 1;
      for (i = 0; i < F; i = i + 1) tick;
    end
  endtask
  task reset;
    integer i;
    begin
      rst = 1; a = 0; b = 0;
      for (i = 0; i < S + 3; i = i + 1) begin @(posedge clk); #1; end
      rst = 0; e = 0; nv = 0; run = 0;
    end
  endtask
  task drain;
    integer i;
    begin
      a = 0; b = 0;
      for (i = 0; i < F + S + 2; i = i + 1) tick;
    end
  endtask
  initial begin
    errs = 0; checks = 0;
    reset;
    apply(0,0); apply({W{1'b1}},1); apply({W{1'b1}},{W{1'b1}});
    apply({1'b1,{(W-1){1'b0}}},{1'b1,{(W-1){1'b0}}}); apply({(W/2){2'b01}},{(W/2){2'b10}});
    apply({W{1'b1}},0); apply(1,{1'b0,{(W-1){1'b1}}}); apply({W{1'b1}},{W{1'b1}});
    for (k = 0; k < 3000; k = k + 1) begin
      r1 = {$random, $random}; r2 = {$random, $random};
      apply(r1[W-1:0], r2[W-1:0]);
    end
    drain;
    reset;
    for (k = 0; k < 1000; k = k + 1) begin
      r1 = {$random, $random}; r2 = {$random, $random};
      apply(r1[W-1:0], r2[W-1:0]);
    end
    drain;
    if (errs == 0 && checks > 4000) $display("PASS %0d checks", checks);
    else $display("FAIL %0d errors, %0d checks", errs, checks);
    $finish;
  end
endmodule
