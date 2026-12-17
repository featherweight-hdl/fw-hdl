// fmax wr_eng (hand): desc slot and skid buffers on AXIS and W (F7), burst maths over two registered stages run
// while the previous burst's W beats drain (F8, = rd F2/F3), per-descriptor masks and one-hot shift select (F9),
// look-ahead flags for burst end / AXIS end / last burst (F10), early-tlast length one cycle after tlast (F11),
// one-hot states. Source: wr_eng_pkg.sv wr_eng::run; structure as lp wr_eng (L7-L11).
module wr_eng #(parameter bit UNAL = 1'b0) (
  input logic clk,
  input logic rst,
  output logic aw_valid,
  input logic aw_ready,
  output wr_eng_top_types_pkg::wr_aw_t aw_data,
  input logic axis_valid,
  output logic axis_ready,
  input wr_eng_top_types_pkg::wr_axis_t axis_data,
  input logic desc_valid,
  output logic desc_ready,
  input wr_eng_top_types_pkg::wr_desc_t desc_data,
  output logic ent_valid,
  input logic ent_ready,
  output wr_eng_top_types_pkg::wr_ent_t ent_data,
  output logic w_valid,
  input logic w_ready,
  output wr_eng_top_types_pkg::wr_w_t w_data
);
  localparam int DW = (($bits(wr_eng_top_types_pkg::wr_w_t) - 1) * 8) / 9;
  localparam int AW = $bits(wr_eng_top_types_pkg::wr_aw_t) - 8;
  localparam int LEN_W = 20;
  localparam int STRB = DW / 8;
  localparam int BS = $clog2(STRB);
  localparam int OW = BS;
  localparam int CCW = LEN_W - BS + 1;
  localparam int MAXB = 16 << BS;
  localparam int BW = BS + 5;            // holds 0..MAXB

  // ---- boundaries (F7): desc slot, AXIS skid, W skid
  logic dv;
  wr_eng_top_types_pkg::wr_desc_t dd;
  assign desc_ready = !dv;

  logic a_v, a_r;
  wr_eng_top_types_pkg::wr_axis_t a_d;
  wr_fmax_skid #(.W($bits(wr_eng_top_types_pkg::wr_axis_t))) isk (
    .clk(clk), .rst(rst), .in_valid(axis_valid), .in_ready(axis_ready), .in_data(axis_data),
    .out_valid(a_v), .out_ready(a_r), .out_data(a_d));

  logic wv, wr;
  wr_eng_top_types_pkg::wr_w_t wd;
  wr_fmax_skid #(.W($bits(wr_eng_top_types_pkg::wr_w_t))) wsk (
    .clk(clk), .rst(rst), .in_valid(wv), .in_ready(wr), .in_data(wd),
    .out_valid(w_valid), .out_ready(w_ready), .out_data(w_data));

  // ---- one-hot states
  logic sI, sA, sW, sE, sD;
  logic go;
  assign go = dv && sI;

  // ---- per-descriptor precompute (F9), from the desc slot
  logic [OW-1:0]    d_off;
  logic [11:0]      d_lo;
  logic [OW-1:0]    d_eoff;
  logic [STRB-1:0]  d_sel;
  assign d_off  = UNAL ? dd.addr[OW-1:0] : '0;
  assign d_lo   = UNAL ? dd.addr[11:0] : (dd.addr[11:0] & ~12'(STRB - 1));
  assign d_eoff = d_off + dd.len[OW-1:0];
  always_comb for (int k = 0; k < STRB; k++) d_sel[k] = d_off == OW'(k);

  // ---- address side (F8): stage 1 b1 = min(left, MAXB - off), stage 2 burst = min(page_left, b1)
  logic p1, p2, bok;
  logic [11:0]      addr_lo;
  logic [AW-13:0]   addr_hi, hi_inc;
  logic [LEN_W-1:0] left;
  logic [12:0]      pl;                  // page_left = 0x1000 - addr_lo
  logic [OW-1:0]    a_off;
  logic [BW-1:0]    bmax;
  logic             lt;
  logic [BW:0]      lsum;
  logic [13:0]      psum;
  logic [BW-1:0]    b1;
  logic             r_lt;
  logic [7:0]       lenb1, lenp;
  logic             plt, ple;
  logic [BW-1:0]    burst;
  logic [7:0]       aw_len;
  logic             done, wrap;
  logic             awh;
  assign a_off = UNAL ? addr_lo[OW-1:0] : '0;
  assign bmax  = BW'(MAXB) - BW'(a_off);
  assign lt    = left <= LEN_W'(bmax);
  assign lsum  = {1'b0, left[BW-1:0]} + (BW+1)'(a_off) - 1'b1;
  assign psum  = {1'b0, pl} + 14'(a_off) - 1'b1;
  assign plt   = pl < 13'(b1);
  assign ple   = pl <= 13'(b1);

  assign aw_valid     = sA && bok;
  assign aw_data.addr = {addr_hi, addr_lo};
  assign aw_data.len  = aw_len;
  assign awh = aw_valid && aw_ready;

  // ---- W side
  logic [LEN_W-1:0] dlen;      // descriptor len; bytes written after an early tlast
  logic [7:0]       tag;
  logic [CCW-1:0]   in_left;   // AXIS beats still to take
  logic             inr;       // in_left != 0 (F10)
  logic [CCW-1:0]   ntk;       // AXIS beats taken
  logic [7:0]       out_left;  // W beats left in the burst after this one
  logic             olast;     // out_left == 0 (F10)
  logic             lz;        // left == 0: this is the last burst (F10)
  logic [STRB-1:0]  sel;       // one-hot offset (UNAL only)
  logic [STRB-1:0]  fm;        // first-beat mask
  logic [STRB-1:0]  lm;        // last-beat mask
  logic             first;
  logic             ended;
  logic             fin;
  logic [DW-1:0]    save;
  logic [STRB-1:0]  ksave;
  logic [7:0]       s_id;
  logic [7:0]       s_dest;
  logic             s_user;
  logic             pe;        // early-tlast length pending (F11)
  logic [CCW-1:0]   et_n1;     // et_n + 1
  logic             et_fl;     // tlast was the last expected AXIS beat
  logic [CCW-1:0]   et_n;
  logic [STRB-1:0]  et_k;

  logic             take, beat, glast, ended_n, fin_n;
  logic [STRB-1:0]  kin;
  logic [DW-1:0]    rd;
  logic [DW-1:0]    sdata;
  logic [STRB-1:0]  skeep;
  logic             khi;       // kin has bytes that spill into the next beat
  assign take  = !ended && inr;
  assign wv    = sW && (!take || a_v);
  assign beat  = wv && wr;
  assign a_r   = (sW && take && wr) || sD;
  assign glast = lz && olast;
  assign kin   = take ? a_d.keep : '0;
  assign rd    = take ? a_d.data : save;
  always_comb begin
    sdata = '0;
    skeep = '0;
    khi   = 1'b0;
    if (UNAL) begin
      if (sel[0]) begin sdata = rd; skeep = kin; end
      for (int k = 1; k < STRB; k++) if (sel[k]) begin
        sdata = sdata | DW'({rd, save} >> (8 * (STRB - k)));
        skeep = skeep | STRB'({kin, ksave} >> (STRB - k));
        khi   = khi | (STRB'(kin >> (STRB - k)) != '0);
      end
    end else begin
      sdata = a_d.data;
      skeep = kin;
    end
  end
  assign wd.data = sdata;
  assign wd.strb = skeep & ((UNAL && first) ? fm : {STRB{1'b1}}) & (glast ? lm : {STRB{1'b1}});
  assign wd.last = olast;
  assign ended_n = ended || (take && a_d.last);
  assign fin_n   = ended_n && !khi;

  // early tlast (lp L11): wlen = beats taken before tlast * STRB + keep bytes of the tlast beat, a cycle later.
  // No adder: nk = STRB selects et_n + 1 (registered). No 21-bit compare: wlen < dlen always holds unless tlast
  // was the last expected beat, and then it is nk < bytes of dlen in that beat (F11).
  logic [BS:0]      nk;
  logic [BS:0]      rb;
  logic [LEN_W:0]   wlen;
  logic             wupd;
  always_comb begin
    nk = '0;
    for (int i = 0; i < STRB; i++) nk = nk + (BS+1)'(et_k[i]);
  end
  assign wlen = nk[BS] ? {et_n1, {BS{1'b0}}} : {et_n, nk[BS-1:0]};
  assign rb   = dlen[BS-1:0] == '0 ? (BS+1)'(STRB) : {1'b0, dlen[BS-1:0]};
  assign wupd = !et_fl || nk < rb;

  assign ent_valid = sE && !pe;
  assign ent_data.len  = dlen;
  assign ent_data.tag  = tag;
  assign ent_data.id   = s_id;
  assign ent_data.dest = s_dest;
  assign ent_data.user = s_user;
  assign ent_data.last = lz || fin;

  always_ff @(posedge clk) begin
    if (rst) begin
      dv <= 1'b0;
      sI <= 1'b1; sA <= 1'b0; sW <= 1'b0; sE <= 1'b0; sD <= 1'b0;
      p1 <= 1'b0; p2 <= 1'b0; bok <= 1'b0;
      pe <= 1'b0;
    end else begin
      if (desc_valid && !dv) dv <= 1'b1;
      else if (go) dv <= 1'b0;
      if (go) begin
        sI <= 1'b0;
        if (dd.len != '0) sA <= 1'b1; else sD <= 1'b1;
      end
      if (awh) begin sA <= 1'b0; sW <= 1'b1; end
      if (beat && olast) begin sW <= 1'b0; sE <= 1'b1; end
      if (ent_valid && ent_ready) begin
        sE <= 1'b0;
        if (!ent_data.last) sA <= 1'b1;
        else if (ended) sI <= 1'b1;
        else sD <= 1'b1;
      end
      if (sD && a_v && a_d.last) begin sD <= 1'b0; sI <= 1'b1; end
      // burst pipeline: restarted after each load of addr/left
      p1  <= (go && dd.len != '0) || (awh && !done);
      p2  <= p1;
      if (p2) bok <= 1'b1;
      else if (awh || go) bok <= 1'b0;
      pe  <= beat && take && a_d.last;
    end
  end

  // datapath: no reset, loaded only on a transfer
  always_ff @(posedge clk) begin
    if (desc_valid && !dv) dd <= desc_data;
    hi_inc <= addr_hi + 1'b1;
    if (p1) begin
      b1    <= lt ? left[BW-1:0] : bmax;
      r_lt  <= lt;
      lenb1 <= lt ? 8'(lsum >> BS) : 8'((MAXB - 1) >> BS);
      lenp  <= 8'(psum >> BS);
    end
    if (p2) begin
      burst  <= plt ? pl[BW-1:0] : b1;
      aw_len <= plt ? lenp : lenb1;
      done   <= r_lt && !plt;
      wrap   <= ple;
    end
    if (go) begin
      addr_lo <= d_lo;
      addr_hi <= dd.addr[AW-1:12];
      left    <= dd.len;
      pl      <= 13'h1000 - {1'b0, d_lo};
      dlen    <= dd.len;
      tag     <= dd.tag;
      in_left <= CCW'((dd.len + LEN_W'(STRB - 1)) >> BS);
      inr     <= 1'b1;
      ntk     <= '0;
      sel     <= d_sel;
      fm      <= {STRB{1'b1}} << d_off;
      lm      <= {STRB{1'b1}} >> (((OW+1)'(STRB) - {1'b0, d_eoff}) & (OW+1)'(STRB - 1));
      first   <= 1'b1;
      ended   <= 1'b0;
      fin     <= 1'b0;
    end
    if (awh) begin
      addr_lo  <= wrap ? 12'h0 : addr_lo + 12'(burst);
      if (wrap) addr_hi <= hi_inc;
      left     <= left - LEN_W'(burst);
      pl       <= wrap ? 13'h1000 : pl - 13'(burst);
      out_left <= aw_len;
      olast    <= aw_len == '0;
      lz       <= done;
    end
    if (beat) begin
      out_left <= out_left - 1'b1;
      olast    <= out_left == 8'd1;
      first    <= 1'b0;
      ended    <= ended_n;
      fin      <= fin_n;
      ksave    <= kin;
      if (take) begin
        in_left <= in_left - 1'b1;
        inr     <= in_left != CCW'(1);
        ntk     <= ntk + 1'b1;
        save    <= a_d.data;
        if (a_d.last) begin
          et_n <= ntk;
          et_k <= a_d.keep;
          et_n1 <= ntk + 1'b1;
          et_fl <= in_left == CCW'(1);
        end
        // sideband: only the last beat taken before the entry matters (lp L10)
        if (olast || a_d.last) begin
          s_id   <= a_d.id;
          s_dest <= a_d.dest;
          s_user <= a_d.user;
        end
      end
    end
    if (pe && wupd) dlen <= LEN_W'(wlen);
  end
endmodule
