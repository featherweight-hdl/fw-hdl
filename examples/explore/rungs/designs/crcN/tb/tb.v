// Self-checking testbench for crcN: the standard check value (CRC-32 of
// "123456789" = CBF43926, when 72 bits divide into DW-bit words) and 200
// random messages of 1-64 words against a bitwise reference model, with
// random idle cycles. Compile with -DDUT=<module>; variant copies define
// P_DW. Prints PASS or FAIL.
`ifndef DUT
`define DUT crcN
`endif
`ifndef P_DW
`define P_DW 8
`endif
module tb;
  localparam DW = `P_DW;
  reg clk = 0;
  always #5 clk = ~clk;
  reg init = 0, en = 0; reg [DW-1:0] data = 0; wire [31:0] crc;
  `DUT dut (.clk(clk), .init(init), .en(en), .data(data), .crc(crc));
  integer errs = 0, m, i, len, nmsg = 0;
  reg [31:0] ref_c;
  reg [DW-1:0] msg [0:127];
  reg [71:0] chk;
  function [31:0] refw(input [31:0] c, input [DW-1:0] d);
    integer j; reg [31:0] x;
    begin
      x = c;
      for (j = 0; j < DW; j = j + 1) begin
        if ((x ^ d[j]) & 1) x = (x >> 1) ^ 32'hEDB88320; else x = x >> 1;
      end
      refw = x;
    end
  endfunction
  task run_msg(input integer n, input [31:0] expect_or_zero, input use_expect);
    begin
      init = 1; @(posedge clk); #1; init = 0;
      ref_c = 32'hFFFFFFFF;
      for (i = 0; i < n; i = i + 1) begin
        en = 1; data = msg[i]; ref_c = refw(ref_c, msg[i]);
        @(posedge clk); #1;
        if ($random & 1) begin en = 0; @(posedge clk); #1; end // idle cycles
      end
      en = 0;
      repeat (3) @(posedge clk); #1;  // input reg, state, output reg
      nmsg = nmsg + 1;
      if (crc !== ~ref_c || (use_expect && crc !== expect_or_zero)) begin
        errs = errs + 1;
        $display("MISMATCH len %0d got %h exp %h", n, crc, ~ref_c);
      end
    end
  endtask
  initial begin
    if (72 % DW == 0) begin
      chk = "987654321";   // byte 0 = "1" in the low bits: sent first
      for (i = 0; i < 72 / DW; i = i + 1) msg[i] = chk >> (i * DW);
      run_msg(72 / DW, 32'hCBF43926, 1);
    end
    for (m = 0; m < 200; m = m + 1) begin
      len = 1 + ({$random} % 64);
      for (i = 0; i < len; i = i + 1) msg[i] = {$random, $random};
      run_msg(len, 0, 0);
    end
    if (errs == 0) $display("PASS %0d messages", nmsg); else $display("FAIL %0d errors", errs);
    $finish;
  end
endmodule
