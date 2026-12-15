// 1b.1 cycle probe for the datapath families (addN, mulN, crcN).
// addN/mulN: a new input every cycle; checks out[t] == f(in[t-L]) for every t
// over 40 cycles and reports the L that matches (throughput 1 if all match).
// crcN: after init settles, one en pulse; prints edges until crc changes.
`timescale 1ns/1ps
module tb;
  reg clk = 0; always #5 clk = ~clk;
  integer t, L, ok, best = -1;
`ifdef CRC
  reg init = 1, en = 0; reg [`DW-1:0] data = 0; wire [31:0] crc;
  crcN #(.DW(`DW)) dut(.clk(clk), .init(init), .en(en), .data(data), .crc(crc));
  reg [31:0] c0; integer n;
  initial begin
    repeat (6) @(negedge clk); init = 0; repeat (6) @(negedge clk);
    c0 = crc; en = 1; data = 8'hA5; n = 0;
    @(negedge clk); en = 0;
    n = 1; while (crc === c0 && n < 20) begin @(negedge clk); n = n + 1; end
    // n = edges from the edge that samples en/data to crc changing (+1: crc visible after edge)
    $display("MEASURE crcN DW=%0d latency_cycles=%0d", `DW, n);
    $finish;
  end
`else
  localparam W = `W;
  reg [W-1:0] a = 0, b = 0; reg [W-1:0] ia [0:63]; reg [W-1:0] ib [0:63];
  reg [2*W:0] o [0:63];
`ifdef MUL
  wire [2*W-1:0] y; mulN #(.WIDTH(W), .STAGES(`STAGES)) dut(.clk(clk), .a(a), .b(b), .p(y));
  function [2*W:0] f(input [W-1:0] x, input [W-1:0] z); f = x * z; endfunction
`else
  wire [W-1:0] s; wire co; addN #(.WIDTH(W)) dut(.clk(clk), .a(a), .b(b), .cin(1'b0), .sum(s), .cout(co));
  wire [2*W:0] y = {co, s};
  function [2*W:0] f(input [W-1:0] x, input [W-1:0] z); f = x + z; endfunction
`endif
  initial begin
    for (t = 0; t < 64; t = t + 1) begin
      ia[t] = $random; ib[t] = $random;
      a = ia[t]; b = ib[t];          // set between edges: sampled by edge t
      @(posedge clk); #1 o[t] = y;    // output just after edge t
    end
    for (L = 1; L < 10; L = L + 1) begin
      ok = 1;
      for (t = 20; t < 60; t = t + 1) if (o[t + L - 1] !== f(ia[t], ib[t])) ok = 0;
      if (ok && best < 0) best = L;
    end
    $display("MEASURE latency_cycles=%0d throughput=%s", best, best > 0 ? "1 (new result every cycle)" : "?");
    $finish;
  end
`endif
endmodule
