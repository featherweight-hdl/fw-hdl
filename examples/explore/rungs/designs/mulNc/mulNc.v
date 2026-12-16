// Phase 3.4c copy of ../mulN/mulN.v (top renamed); made by
// explore/results/phase3/mulNc_make.py. Edit mulN.v, then rerun it.
// Phase-2b design: WIDTHxWIDTH unsigned multiplier with a choice of
// partial-product generation, reduction, final adder and pipeline depth, in
// the registered-I/O harness (inputs and product registered on clk). No '*':
// the structure is written out so synthesis keeps it.
//   PPG    "and"      W rows a & b[r], shifted by r
//          "booth4"   radix-4 Booth: W/2+1 signed rows plus one row of
//                     negate corrections (+1 at bit 2i of each negative row)
//   RED    "array"    carry-save chain: one 3:2 group per level
//          "wallace"  every row triple per level (n/3 groups)
//          "dadda"    word-level Dadda schedule: per level only as many 3:2
//                     groups as bring the row count down to the next Dadda
//                     height (2,3,4,6,9,13,19,...); same depth as wallace,
//                     fewer early groups. (Row-level, not column-level.)
//   FINAL  "ripple" | "sklansky" | "ks" | "bk"  prefix network over 2W bits
//                     (same networks as addN)
//   STAGES 0..5       extra pipeline registers (latency = 2 + STAGES edges)
// Pipeline cuts sit at the level boundaries closest to equal delay, counting
// Booth encode+select as 2 units, a 3:2 level as 2 and a prefix level as 1;
// two cuts never share a boundary.
//   CUTA/CUTB  explicit cut list (phase 3.4a): if CUTA >= 0, a register sits
//              at global boundary bb iff bit bb of CUTA (bb < 31) or bit
//              bb-31 of CUTB is set (boundary 0 = after PPG, 1..NL = after
//              each 3:2 level, NL+m = after prefix level m). The number of
//              set bits must equal STAGES. CUTA = -1 keeps the rule above.
// Phase-1 mapping: old ARCH=array|wallace == PPG=and, RED=array|wallace,
// FINAL=ks (same structure and cut placement); old RTL kept in
// explore/results/phase2b/mulN_v1/.
module mulN_core #(
  parameter WIDTH = 16,
  parameter PPG = "and",
  parameter RED = "wallace",
  parameter FINAL = "ks",
  parameter STAGES = 0,
  parameter integer CUTA = -1,
  parameter integer CUTB = 0
) (
  input  wire               clk,
  input  wire [WIDTH-1:0]   a,
  input  wire [WIDTH-1:0]   b,
  output wire [2*WIDTH-1:0] p
);
  localparam integer W = WIDTH;
  localparam integer PW = 2 * WIDTH;
  localparam integer PB = (PPG == "and") ? 0 : (PPG == "booth4") ? 1 : -1;
  localparam integer A = (RED == "array") ? 0 : (RED == "wallace") ? 1 :
                         (RED == "dadda") ? 2 : -1;
  localparam integer F = (FINAL == "ripple") ? 0 : (FINAL == "sklansky") ? 1 :
                         (FINAL == "ks") ? 2 : (FINAL == "bk") ? 3 : -1;
  localparam integer NB = W / 2 + 1;                 // Booth digits
  localparam integer NPP = (PB == 1) ? NB + 1 : W;   // partial-product rows
  localparam integer PG = (PB == 1) ? 2 : 0;         // PPG weight

  // Largest Dadda height below n.
  function integer dh(input integer n);
    integer d, nx;
    begin
      d = 2; nx = 3;
      while (nx < n) begin d = nx; nx = (nx * 3) / 2; end
      dh = d;
    end
  endfunction
  // Number of 3:2 groups applied to n rows.
  function integer ng(input integer a_, input integer n);
    begin
      if (n < 3) ng = 0;
      else if (a_ == 0) ng = 1;
      else if (a_ == 1) ng = n / 3;
      else ng = ((n - dh(n)) < (n / 3)) ? (n - dh(n)) : (n / 3);
    end
  endfunction
  // Rows present at reduction boundary l (boundary 0 = partial products).
  function integer nrows(input integer a_, input integer l);
    integer i, n;
    begin
      n = NPP;
      for (i = 0; i < l; i = i + 1) n = n - ng(a_, n);
      nrows = n;
    end
  endfunction
  function integer nlev(input integer a_);
    integer n, l;
    begin
      n = NPP; l = 0;
      for (l = 0; n > 2; l = l + 1) n = n - ng(a_, n);
      nlev = l;
    end
  endfunction
  // Index of the first row of boundary l in the flat row arrays.
  function integer roff(input integer a_, input integer l);
    integer i, o;
    begin
      o = 0;
      for (i = 0; i < l; i = i + 1) o = o + nrows(a_, i);
      roff = o;
    end
  endfunction

  localparam integer LG = $clog2(PW);
  localparam integer AL = (F == 0) ? PW - 1 : (F == 3) ? 2 * LG - 1 : LG;
  // Bit j that bit i combines with at final-adder level l, or -1 (pass).
  function integer src(input integer f_, input integer l, input integer i);
    integer d;
    begin
      src = -1;
      case (f_)
        0: if (i == l + 1) src = i - 1;
        1: if ((i >> l) & 1) src = ((i >> l) << l) - 1;
        2: if (i >= (1 << l)) src = i - (1 << l);
        3: begin
          if (l < LG) begin                      // up-sweep
            if (((i + 1) % (1 << (l + 1))) == 0) src = i - (1 << l);
          end else begin                         // down-sweep
            d = 2 * LG - 2 - l;
            if (((i + 1) % (1 << (d + 1))) == (1 << d) && i + 1 > (1 << (d + 1)))
              src = i - (1 << d);
          end
        end
      endcase
    end
  endfunction

  localparam integer NL = nlev(A);          // reduction levels
  localparam integer T  = NL + AL;          // global boundaries 0..T
  localparam integer WT = PG + 2 * NL + AL; // weighted depth
  localparam integer NR = roff(A, NL + 1);

  function integer wpos(input integer bb);
    wpos = (bb <= NL) ? PG + 2 * bb : PG + 2 * NL + (bb - NL);
  endfunction
  // 1 if a pipeline register sits at global boundary bb.
  function integer cut(input integer bb);
    integer i, c, f, prev;
    begin
      cut = 0; prev = -1;
      if (CUTA >= 0)
        cut = (bb < 31) ? ((CUTA >> bb) & 1) : ((CUTB >> (bb - 31)) & 1);
      else
      for (i = 1; i <= STAGES; i = i + 1) begin
        f = -1;
        for (c = T; c >= 0; c = c - 1)
          if (wpos(c) * (STAGES + 1) >= i * WT) f = c;
        if (f <= prev) f = prev + 1;
        if (f == bb) cut = 1;
        prev = f;
      end
    end
  endfunction
  function integer ncuts(input integer dummy);
    integer c;
    begin
      ncuts = 0;
      for (c = 0; c <= T; c = c + 1) ncuts = ncuts + cut(c);
    end
  endfunction
  localparam integer NC = ncuts(0);

  // One word per row: X = row as computed, Y = row after an optional cut.
  wire [PW-1:0] X [0:NR-1];
  wire [PW-1:0] Y [0:NR-1];
  genvar l, r, k, i;
  generate
    if (PB < 0 || A < 0 || F < 0 || NC != STAGES) begin : g_bad_choice
      unknown_or_unplaceable_choice u_bad ();   // fails elaboration on purpose
    end
    if (PB == 0) begin : ppg_and
      for (r = 0; r < W; r = r + 1) begin : pp
        assign X[r] = {{W{1'b0}}, a & {W{b[r]}}} << r;
      end
    end else begin : ppg_booth
      wire [W+2:0] be = {2'b00, b, 1'b0};     // be[j] = b[j-1]
      wire [PW-1:0] nc;
      for (r = 0; r < NB; r = r + 1) begin : pp
        wire b1 = be[2*r+2], b0 = be[2*r+1], bm = be[2*r];
        wire one = b0 ^ bm;
        wire two = (b1 & ~b0 & ~bm) | (~b1 & b0 & bm);
        wire [PW-1:0] mz = one ? {{(PW-W){1'b0}}, a} :
                           two ? {{(PW-W-1){1'b0}}, a, 1'b0} : {PW{1'b0}};
        // -(m << 2r) = (~m << 2r) + (1 << 2r); the +1 goes in row nc.
        assign X[r] = (b1 ? ~mz : mz) << (2 * r);
        assign nc[2*r] = b1;
        if (2 * r + 1 < PW) begin : z
          assign nc[2*r+1] = 1'b0;
        end
      end
      if (2 * NB < PW) begin : nz
        assign nc[PW-1:2*NB] = {(PW-2*NB){1'b0}};
      end
      assign X[NB] = nc;
    end
    for (l = 0; l <= NL; l = l + 1) begin : bnd
      localparam integer O = roff(A, l);
      for (r = 0; r < nrows(A, l); r = r + 1) begin : row
        if (cut(l)) begin : q
          reg [PW-1:0] q;
          always @(posedge clk) q <= X[O + r];
          assign Y[O + r] = q;
        end else begin : w
          assign Y[O + r] = X[O + r];
        end
      end
    end
    for (l = 0; l < NL; l = l + 1) begin : red
      localparam integer O = roff(A, l);
      localparam integer O2 = roff(A, l + 1);
      localparam integer N = nrows(A, l);
      localparam integer G = ng(A, N);
      for (k = 0; k < G; k = k + 1) begin : fa
        wire [PW-1:0] x = Y[O + 3*k], y = Y[O + 3*k + 1], z = Y[O + 3*k + 2];
        assign X[O2 + 2*k]     = x ^ y ^ z;
        assign X[O2 + 2*k + 1] = ((x & y) | (x & z) | (y & z)) << 1;
      end
      for (k = 0; k < N - 3*G; k = k + 1) begin : pass
        assign X[O2 + 2*G + k] = Y[O + 3*G + k];
      end
    end
  endgenerate

  // Final adder over the last two rows; adder boundary m is global boundary
  // NL + m. S carries the half-sum bits to the end.
  localparam integer OF = roff(A, NL);
  wire [PW-1:0] GX [0:AL], PX [0:AL], SX [0:AL];
  wire [PW-1:0] GY [0:AL], PY [0:AL], SY [0:AL];
  assign GX[0] = Y[OF] & Y[OF + 1];
  assign PX[0] = Y[OF] ^ Y[OF + 1];
  assign SX[0] = PX[0];
  generate
    for (l = 0; l <= AL; l = l + 1) begin : abnd
      if (l > 0 && cut(NL + l)) begin : q
        reg [PW-1:0] gq, pq, sq;
        always @(posedge clk) begin
          gq <= GX[l]; pq <= PX[l]; sq <= SX[l];
        end
        assign GY[l] = gq; assign PY[l] = pq; assign SY[l] = sq;
      end else begin : w
        assign GY[l] = GX[l]; assign PY[l] = PX[l]; assign SY[l] = SX[l];
      end
    end
    for (l = 0; l < AL; l = l + 1) begin : alvl
      assign SX[l + 1] = SY[l];
      for (i = 0; i < PW; i = i + 1) begin : b_
        if (src(F, l, i) >= 0) begin : op
          assign GX[l+1][i] = GY[l][i] | (PY[l][i] & GY[l][src(F, l, i)]);
          assign PX[l+1][i] = PY[l][i] & PY[l][src(F, l, i)];
        end else begin : pass
          assign GX[l+1][i] = GY[l][i];
          assign PX[l+1][i] = PY[l][i];
        end
      end
    end
  endgenerate
  assign p = SY[AL] ^ {GY[AL][PW-2:0], 1'b0};
endmodule

module mulNc #(
  parameter WIDTH = 16,
  parameter PPG = "and",
  parameter RED = "wallace",
  parameter FINAL = "ks",
  parameter STAGES = 0,
  parameter integer CUTA = -1,
  parameter integer CUTB = 0
) (
  input  wire               clk,
  input  wire [WIDTH-1:0]   a,
  input  wire [WIDTH-1:0]   b,
  output reg  [2*WIDTH-1:0] p
);
  reg [WIDTH-1:0] a_q, b_q;
  wire [2*WIDTH-1:0] pc;
  mulN_core #(.WIDTH(WIDTH), .PPG(PPG), .RED(RED), .FINAL(FINAL),
              .STAGES(STAGES), .CUTA(CUTA), .CUTB(CUTB)) u_core (
    .clk(clk), .a(a_q), .b(b_q), .p(pc));
  always @(posedge clk) begin
    a_q <= a; b_q <= b;
    p <= pc;
  end
endmodule
