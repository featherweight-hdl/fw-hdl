// Self-checking testbench for skid32: random s_valid and m_ready, a
// scoreboard checks every word arrives once and in order, and checks full
// throughput (one word per clock when both sides are always ready).
module tb;
  reg clk = 0;
  always #5 clk = ~clk;
  reg rst = 1, s_valid = 0, m_ready = 0; reg [31:0] s_data = 0;
  wire s_ready, m_valid; wire [31:0] m_data;
  skid32 dut (.clk(clk), .rst(rst), .s_valid(s_valid), .s_ready(s_ready),
              .s_data(s_data), .m_valid(m_valid), .m_ready(m_ready), .m_data(m_data));
  integer sent = 0, rcvd = 0, errs = 0, cyc, phase, r0;
  initial begin
    repeat (2) @(posedge clk); rst = 0;
    for (cyc = 0; cyc < 40000; cyc = cyc + 1) begin
      phase = cyc / 10000;   // 0,2: random; 1: both always ready (full rate checked); 3: mostly ready
      s_valid = (phase == 1) ? 1 : ($random & 1);
      m_ready = (phase == 1) ? 1 : (phase == 3 ? (($random & 3) != 0) : ($random & 1));
      s_data = sent;
      #1;
      @(posedge clk);
      if (s_valid && s_ready) sent = sent + 1;
      if (m_valid && m_ready) begin
        if (m_data !== rcvd) begin
          errs = errs + 1;
          if (errs < 10) $display("MISMATCH got %0d exp %0d", m_data, rcvd);
        end
        rcvd = rcvd + 1;
      end
      if (cyc == 10010) r0 = rcvd;
      if (cyc == 19990 && rcvd - r0 != 9980) begin
        errs = errs + 1; $display("THROUGHPUT %0d words in 9980 cycles", rcvd - r0);
      end
      #1;
    end
    s_valid = 0; m_ready = 1;
    repeat (4) begin @(posedge clk); if (m_valid && m_ready) begin
      if (m_data !== rcvd) errs = errs + 1; rcvd = rcvd + 1; end #1; end
    if (sent != rcvd) begin errs = errs + 1; $display("LOST sent %0d rcvd %0d", sent, rcvd); end
    if (errs == 0) $display("PASS %0d words", rcvd); else $display("FAIL %0d errors", errs);
    $finish;
  end
endmodule
