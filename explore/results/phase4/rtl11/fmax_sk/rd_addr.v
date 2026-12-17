// fmax rd_addr (hand): desc slot (F1), per-descriptor command precompute (F4), burst maths over two registered
// stages (F2), page_left down-counter and split address (F3), one-hot states (F6). Source: rd_eng_pkg.sv rd_addr::run.
module rd_addr #(parameter bit UNAL = 1'b0) (
  input logic clk,
  input logic rst,
  output logic ar_valid,
  input logic ar_ready,
  output rd_eng_top_types_pkg::rd_ar_t ar_data,
  input logic desc_valid,
  output logic desc_ready,
  input rd_eng_top_types_pkg::rd_desc_t desc_data,
  input logic cmd_free,
  output logic go,
  output logic [20 - $clog2(($bits(rd_eng_top_types_pkg::rd_r_t) - 2) / 8):0] c_cnt,
  output logic c_l0,
  output logic c_nor,
  output logic c_pre,
  output logic [($bits(rd_eng_top_types_pkg::rd_r_t) - 2) / 8 - 1:0] c_sel,
  output logic [($bits(rd_eng_top_types_pkg::rd_r_t) - 2) / 8 - 1:0] c_keep,
  output rd_eng_top_types_pkg::rd_desc_t c_desc
);
  localparam int DW = $bits(rd_eng_top_types_pkg::rd_r_t) - 2;
  localparam int AW = $bits(rd_eng_top_types_pkg::rd_ar_t) - 8;
  localparam int LEN_W = 20;
  localparam int STRB = DW / 8;
  localparam int BS = $clog2(STRB);
  localparam int OW = BS;
  localparam int MAXB = 16 << BS;
  localparam int BW = BS + 5;            // holds 0..MAXB

  // desc slot (F1)
  logic dv;
  rd_eng_top_types_pkg::rd_desc_t dd;
  assign desc_ready = !dv;
  assign c_desc = dd;

  // command fields (lp L2, F4)
  logic [OW-1:0]    d_off;
  logic [LEN_W-1:0] lm1;
  logic [OW:0]      csum;
  logic [11:0]      d_lo;
  assign d_off  = UNAL ? dd.addr[OW-1:0] : '0;
  assign lm1    = dd.len - 1'b1;
  assign csum   = {1'b0, lm1[OW-1:0]} + {1'b0, d_off};
  assign c_cnt  = {1'b0, lm1[LEN_W-1:BS]};
  assign c_l0   = lm1[LEN_W-1:BS] == '0;
  assign c_nor  = UNAL && d_off != '0 && !csum[OW];
  assign c_pre  = UNAL && d_off != '0;
  assign c_keep = {STRB{1'b1}} >> (((OW+1)'(STRB) - (OW+1)'(dd.len[OW-1:0])) & (OW+1)'(STRB - 1));
  always_comb for (int k = 0; k < STRB; k++) c_sel[k] = d_off == OW'(k);
  assign d_lo = UNAL ? dd.addr[11:0] : (dd.addr[11:0] & ~12'(STRB - 1));

  // address side: one-hot states s1 (stage 1), s2 (stage 2), arv (AR valid)
  logic s1, s2, arv, busy;
  logic [11:0]    addr_lo;
  logic [AW-13:0] addr_hi, hi_inc;
  logic [LEN_W-1:0] left;
  logic [12:0]    pl;                    // page_left = 0x1000 - addr_lo (F3)
  assign busy = s1 || s2 || arv;
  assign go = dv && !busy && cmd_free;

  // stage 1: b1 = min(left, MAXB - off), len candidates
  logic [OW-1:0]  a_off;
  logic [BW-1:0]  bmax;
  logic           lt;
  logic [BW:0]    lsum;
  logic [13:0]    psum;
  assign a_off = UNAL ? addr_lo[OW-1:0] : '0;
  assign bmax  = BW'(MAXB) - BW'(a_off);
  assign lt    = left <= LEN_W'(bmax);
  assign lsum  = {1'b0, left[BW-1:0]} + (BW+1)'(a_off) - 1'b1;
  assign psum  = {1'b0, pl} + 14'(a_off) - 1'b1;
  logic [BW-1:0]  b1;
  logic           r_lt;
  logic [7:0]     lenb1, lenp;

  // stage 2: burst = min(page_left, b1) (strict <), done, wrap
  logic plt, ple;
  assign plt = pl < 13'(b1);
  assign ple = pl <= 13'(b1);
  logic [BW-1:0]  burst;
  logic [7:0]     ar_len;
  logic           done, wrap;

  assign ar_valid     = arv;
  assign ar_data.addr = {addr_hi, addr_lo};
  assign ar_data.len  = ar_len;

  always_ff @(posedge clk) begin
    if (rst) begin
      dv  <= 1'b0;
      s1  <= 1'b0;
      s2  <= 1'b0;
      arv <= 1'b0;
    end else begin
      if (desc_valid && !dv) dv <= 1'b1;
      else if (go) dv <= 1'b0;
      if (go) s1 <= dd.len != '0;
      else if (s1) begin s1 <= 1'b0; s2 <= 1'b1; end
      else if (s2) begin s2 <= 1'b0; arv <= 1'b1; end
      else if (arv && ar_ready) begin arv <= 1'b0; s1 <= !done; end
    end
  end

  always_ff @(posedge clk) begin
    if (desc_valid && !dv) dd <= desc_data;
    hi_inc <= addr_hi + 1'b1;
    if (s1) begin
      b1    <= lt ? left[BW-1:0] : bmax;
      r_lt  <= lt;
      lenb1 <= lt ? 8'(lsum >> BS) : 8'((MAXB - 1) >> BS);
      lenp  <= 8'(psum >> BS);
    end
    if (s2) begin
      burst  <= plt ? pl[BW-1:0] : b1;
      ar_len <= plt ? lenp : lenb1;
      done   <= r_lt && !plt;
      wrap   <= ple;
    end
    if (go) begin
      addr_lo <= d_lo;
      addr_hi <= dd.addr[AW-1:12];
      left    <= dd.len;
      pl      <= 13'h1000 - {1'b0, d_lo};
    end else if (arv && ar_ready) begin
      addr_lo <= wrap ? 12'h0 : addr_lo + 12'(burst);
      if (wrap) addr_hi <= hi_inc;
      left    <= left - LEN_W'(burst);
      pl      <= wrap ? 13'h1000 : pl - 13'(burst);
    end
  end
endmodule
