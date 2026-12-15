// Self-checking testbench for crc32_8: the standard check value
// (CRC-32 of "123456789" = CBF43926) and 200 random messages of 1-64 bytes
// against a bitwise reference model. Prints PASS or FAIL.
module tb;
  reg clk = 0;
  always #5 clk = ~clk;
  reg init = 0, en = 0; reg [7:0] data = 0; wire [31:0] crc;
  crc32_8 dut (.clk(clk), .init(init), .en(en), .data(data), .crc(crc));
  integer errs = 0, m, i, len;
  reg [31:0] ref_c;
  reg [7:0] msg [0:63];
  function [31:0] ref8(input [31:0] c, input [7:0] d);
    integer j; reg [31:0] x;
    begin
      x = c;
      for (j = 0; j < 8; j = j + 1) begin
        if ((x ^ d[j]) & 1) x = (x >> 1) ^ 32'hEDB88320; else x = x >> 1;
      end
      ref8 = x;
    end
  endfunction
  task run_msg(input integer n, input [31:0] expect_or_zero, input use_expect);
    begin
      init = 1; @(posedge clk); #1; init = 0;
      ref_c = 32'hFFFFFFFF;
      for (i = 0; i < n; i = i + 1) begin
        en = 1; data = msg[i]; ref_c = ref8(ref_c, msg[i]);
        @(posedge clk); #1;
        if ($random & 1) begin en = 0; @(posedge clk); #1; end // idle cycles
      end
      en = 0;
      repeat (3) @(posedge clk); #1;  // input reg, state, output reg
      if (crc !== ~ref_c || (use_expect && crc !== expect_or_zero)) begin
        errs = errs + 1;
        $display("MISMATCH len %0d got %h exp %h", n, crc, ~ref_c);
      end
    end
  endtask
  initial begin
    msg[0]="1"; msg[1]="2"; msg[2]="3"; msg[3]="4"; msg[4]="5";
    msg[5]="6"; msg[6]="7"; msg[7]="8"; msg[8]="9";
    run_msg(9, 32'hCBF43926, 1);
    for (m = 0; m < 200; m = m + 1) begin
      len = 1 + ({$random} % 64);
      for (i = 0; i < len; i = i + 1) msg[i] = $random;
      run_msg(len, 0, 0);
    end
    if (errs == 0) $display("PASS 201 messages"); else $display("FAIL %0d errors", errs);
    $finish;
  end
endmodule
