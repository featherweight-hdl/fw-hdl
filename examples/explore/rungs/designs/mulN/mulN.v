// T1 phase-1 design: WIDTHxWIDTH unsigned multiplier with a choice of
// partial-product reduction and pipeline depth, in the registered-I/O
// harness (inputs and product registered on clk). No '*': the structure is
// written out so synthesis keeps it.
//   ARCH   "array"    carry-save chain: one 3:2 row per level, W-2 levels
//          "wallace"  3:2 tree: every row triple per level, ~log1.5(W/2) levels
//   STAGES 0..3       extra pipeline registers (latency = 2 + STAGES edges)
// Both reduce to two rows, then share the same Kogge-Stone final adder over
// 2W bits, so only the reduction differs between ARCH choices.
// Pipeline cuts sit at the level boundaries closest to equal delay, counting a
// 3:2 level as 2 units and a prefix level as 1.
module mulN_core #(
  parameter WIDTH = 16,
  parameter ARCH = "wallace",
  parameter STAGES = 0
) (
  input  wire               clk,
  input  wire [WIDTH-1:0]   a,
  input  wire [WIDTH-1:0]   b,
  output wire [2*WIDTH-1:0] p
);
  localparam integer W = WIDTH;
  localparam integer PW = 2 * WIDTH;
  localparam integer A = (ARCH == "array") ? 0 : (ARCH == "wallace") ? 1 : -1;

  // Number of 3:2 groups applied to n rows.
  function integer ng(input integer a_, input integer n);
    ng = (a_ == 0) ? ((n >= 3) ? 1 : 0) : n / 3;
  endfunction
  // Rows present at reduction boundary l (boundary 0 = partial products).
  function integer nrows(input integer a_, input integer l);
    integer i, n;
    begin
      n = W;
      for (i = 0; i < l; i = i + 1) n = n - ng(a_, n);
      nrows = n;
    end
  endfunction
  function integer nlev(input integer a_);
    integer n, l;
    begin
      n = W; l = 0;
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

  localparam integer NL = nlev(A);          // reduction levels
  localparam integer AL = $clog2(PW);       // final-adder prefix levels
  localparam integer T  = NL + AL;          // global boundaries 0..T
  localparam integer WT = 2 * NL + AL;      // weighted depth
  localparam integer NR = roff(A, NL + 1);

  function integer wpos(input integer bb);
    wpos = (bb <= NL) ? 2 * bb : 2 * NL + (bb - NL);
  endfunction
  // 1 if a pipeline register sits at global boundary bb.
  function integer cut(input integer bb);
    integer i, c, f;
    begin
      cut = 0;
      for (i = 1; i <= STAGES; i = i + 1) begin
        f = -1;
        for (c = T; c >= 1; c = c - 1)
          if (wpos(c) * (STAGES + 1) >= i * WT) f = c;
        if (f == bb) cut = 1;
      end
    end
  endfunction

  // One word per row: X = row as computed, Y = row after an optional cut.
  wire [PW-1:0] X [0:NR-1];
  wire [PW-1:0] Y [0:NR-1];
  genvar l, r, k, i;
  generate
    if (A < 0) begin : g_bad_arch
      unknown_arch_choice u_bad ();   // fails elaboration on purpose
    end
    for (r = 0; r < W; r = r + 1) begin : pp
      assign X[r] = {{W{1'b0}}, a & {W{b[r]}}} << r;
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

  // Final adder: Kogge-Stone over the last two rows; adder boundary m is
  // global boundary NL + m. S carries the half-sum bits to the end.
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
        if (i >= (1 << l)) begin : op
          assign GX[l+1][i] = GY[l][i] | (PY[l][i] & GY[l][i - (1 << l)]);
          assign PX[l+1][i] = PY[l][i] & PY[l][i - (1 << l)];
        end else begin : pass
          assign GX[l+1][i] = GY[l][i];
          assign PX[l+1][i] = PY[l][i];
        end
      end
    end
  endgenerate
  assign p = SY[AL] ^ {GY[AL][PW-2:0], 1'b0};
endmodule

module mulN #(
  parameter WIDTH = 16,
  parameter ARCH = "wallace",
  parameter STAGES = 0
) (
  input  wire               clk,
  input  wire [WIDTH-1:0]   a,
  input  wire [WIDTH-1:0]   b,
  output reg  [2*WIDTH-1:0] p
);
  reg [WIDTH-1:0] a_q, b_q;
  wire [2*WIDTH-1:0] pc;
  mulN_core #(.WIDTH(WIDTH), .ARCH(ARCH), .STAGES(STAGES)) u_core (
    .clk(clk), .a(a_q), .b(b_q), .p(pc));
  always @(posedge clk) begin
    a_q <= a; b_q <= b;
    p <= pc;
  end
endmodule
