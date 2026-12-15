// Self-checking AXI testbench for the axireg/axififo harnesses (packed
// channel buses, see the wrapper). A master writes NT bursts (AW + W
// beats with wlast) and reads NT bursts (AR); a slave model on the m side
// answers one B per AW whose W burst has arrived and len+1 R beats per AR.
// Valid and ready toggle randomly. Each channel must arrive in order and
// unchanged. Compile with -DDUT=<module>. Prints PASS or FAIL.
`ifndef DUT
`define DUT axififo
`endif
module tb;
  localparam NT = 60, MAXB = NT*8;
  reg clk = 0, rst = 1;
  always #5 clk = ~clk;
  reg [48:0] s_aw = 0, s_ar = 0; reg [36:0] s_w = 0; reg [5:0] m_b = 0; reg [38:0] m_r = 0;
  reg s_aw_valid = 0, s_w_valid = 0, s_ar_valid = 0, m_b_valid = 0, m_r_valid = 0;
  reg s_b_ready = 0, s_r_ready = 0, m_aw_ready = 0, m_w_ready = 0, m_ar_ready = 0;
  wire s_aw_ready, s_w_ready, s_ar_ready, m_b_ready, m_r_ready;
  wire s_b_valid, s_r_valid, m_aw_valid, m_w_valid, m_ar_valid;
  wire [48:0] m_aw, m_ar; wire [36:0] m_w; wire [5:0] s_b; wire [38:0] s_r;
  `DUT dut (.clk(clk), .rst(rst),
    .s_aw(s_aw), .s_aw_valid(s_aw_valid), .s_aw_ready(s_aw_ready),
    .s_w(s_w), .s_w_valid(s_w_valid), .s_w_ready(s_w_ready),
    .s_b(s_b), .s_b_valid(s_b_valid), .s_b_ready(s_b_ready),
    .s_ar(s_ar), .s_ar_valid(s_ar_valid), .s_ar_ready(s_ar_ready),
    .s_r(s_r), .s_r_valid(s_r_valid), .s_r_ready(s_r_ready),
    .m_aw(m_aw), .m_aw_valid(m_aw_valid), .m_aw_ready(m_aw_ready),
    .m_w(m_w), .m_w_valid(m_w_valid), .m_w_ready(m_w_ready),
    .m_b(m_b), .m_b_valid(m_b_valid), .m_b_ready(m_b_ready),
    .m_ar(m_ar), .m_ar_valid(m_ar_valid), .m_ar_ready(m_ar_ready),
    .m_r(m_r), .m_r_valid(m_r_valid), .m_r_ready(m_r_ready));
  reg [48:0] aw [0:NT-1]; reg [48:0] ar [0:NT-1]; reg [5:0] b [0:NT-1];
  reg [36:0] w [0:MAXB-1]; reg [38:0] r [0:MAXB-1];
  integer nw = 0, nr = 0, i, j, errs = 0, cyc = 0;
  // sent counts (s side for AW/W/AR, m side for B/R) and received counts
  integer saw = 0, sw = 0, sar = 0, sb = 0, sr = 0;
  integer raw = 0, rw = 0, rar = 0, rb = 0, rr = 0, rwlast = 0, rbeats = 0;
  initial begin
    for (i = 0; i < NT; i = i + 1) begin
      aw[i] = {$random, $random}; aw[i][7:0] = $random & 7;
      for (j = 0; j <= aw[i][7:0]; j = j + 1) begin
        w[nw] = {$random, $random}; w[nw][0] = (j == aw[i][7:0]); nw = nw + 1;
      end
      ar[i] = {$random, $random}; ar[i][7:0] = $random & 7;
      for (j = 0; j <= ar[i][7:0]; j = j + 1) begin
        r[nr] = {$random, $random}; r[nr][0] = (j == ar[i][7:0]); nr = nr + 1;
      end
      b[i] = $random;
    end
  end
  task check(input [8*2-1:0] ch, input [63:0] got, input [63:0] exp);
    if (got !== exp) begin
      errs = errs + 1;
      if (errs < 10) $display("ERR %s got %h exp %h", ch, got, exp);
    end
  endtask
  always @(posedge clk) if (!rst) begin
    cyc = cyc + 1;
    // receive-side checks
    if (m_aw_valid && m_aw_ready) begin check("AW", m_aw, aw[raw]); raw = raw + 1; end
    if (m_w_valid && m_w_ready) begin check("W", m_w, w[rw]); if (m_w[0]) rwlast = rwlast + 1; rw = rw + 1; end
    if (m_ar_valid && m_ar_ready) begin check("AR", m_ar, ar[rar]); rbeats = rbeats + m_ar[7:0] + 1; rar = rar + 1; end
    if (s_b_valid && s_b_ready) begin check("B", s_b, b[rb]); rb = rb + 1; end
    if (s_r_valid && s_r_ready) begin check("R", s_r, r[rr]); rr = rr + 1; end
    // drivers: hold valid and payload until accepted
    if (s_aw_valid && s_aw_ready) saw = saw + 1;
    if (s_w_valid && s_w_ready) sw = sw + 1;
    if (s_ar_valid && s_ar_ready) sar = sar + 1;
    if (m_b_valid && m_b_ready) sb = sb + 1;
    if (m_r_valid && m_r_ready) sr = sr + 1;
    if (!s_aw_valid || s_aw_ready) begin s_aw_valid <= saw < NT && ($random & 1); s_aw <= aw[saw < NT ? saw : 0]; end
    if (!s_w_valid || s_w_ready) begin s_w_valid <= sw < nw && ($random & 1); s_w <= w[sw < nw ? sw : 0]; end
    if (!s_ar_valid || s_ar_ready) begin s_ar_valid <= sar < NT && ($random & 1); s_ar <= ar[sar < NT ? sar : 0]; end
    if (!m_b_valid || m_b_ready) begin
      m_b_valid <= sb < raw && sb < rwlast && ($random & 1); m_b <= b[sb < NT ? sb : 0];
    end
    if (!m_r_valid || m_r_ready) begin m_r_valid <= sr < rbeats && ($random & 1); m_r <= r[sr < nr ? sr : 0]; end
    s_b_ready <= $random; s_r_ready <= $random;
    m_aw_ready <= $random; m_w_ready <= $random; m_ar_ready <= $random;
  end
  initial begin
    repeat (4) @(posedge clk); rst <= 0;
    while (cyc < 20000 && !(raw == NT && rw == nw && rar == NT && rb == NT && rr == nr)) @(posedge clk);
    repeat (5) @(posedge clk);
    if (errs == 0 && raw == NT && rw == nw && rar == NT && rb == NT && rr == nr)
      $display("PASS %0d writes (%0d beats), %0d reads (%0d beats), %0d cycles", NT, nw, NT, nr, cyc);
    else $display("FAIL errs=%0d aw %0d/%0d w %0d/%0d ar %0d/%0d b %0d/%0d r %0d/%0d",
                  errs, raw, NT, rw, nw, rar, NT, rb, NT, rr, nr);
    $finish;
  end
endmodule
