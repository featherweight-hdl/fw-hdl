// T1 phase-1 design: WIDTH-bit adder with a choice of carry network, in the
// registered-I/O harness (inputs and outputs registered on clk).
//   ARCH  "ripple"   serial carry chain        WIDTH-1 levels
//         "sklansky" divide-and-conquer prefix  log2(W) levels, fan-out W/2
//         "ks"       Kogge-Stone prefix         log2(W) levels, W log W cells
//         "bk"       Brent-Kung prefix          2 log2(W)-1 levels, ~2W cells
// Every network computes the same group generate; only its shape differs.
// Carry-in is folded in as g0' = g0 | p0 & cin.
module addN_core #(
  parameter WIDTH = 32,
  parameter ARCH = "ks"
) (
  input  wire [WIDTH-1:0] a,
  input  wire [WIDTH-1:0] b,
  input  wire             cin,
  output wire [WIDTH-1:0] s,
  output wire             cout
);
  localparam integer W = WIDTH;
  localparam integer L = $clog2(WIDTH);
  localparam integer A = (ARCH == "ripple") ? 0 : (ARCH == "sklansky") ? 1 :
                         (ARCH == "ks") ? 2 : (ARCH == "bk") ? 3 : -1;
  localparam integer NL = (A == 0) ? W - 1 : (A == 3) ? 2 * L - 1 : L;

  // Bit j that bit i combines with at level l, or -1 (pass through).
  function integer src(input integer a_, input integer l, input integer i);
    integer d;
    begin
      src = -1;
      case (a_)
        0: if (i == l + 1) src = i - 1;
        1: if ((i >> l) & 1) src = ((i >> l) << l) - 1;
        2: if (i >= (1 << l)) src = i - (1 << l);
        3: begin
          if (l < L) begin                       // up-sweep
            if (((i + 1) % (1 << (l + 1))) == 0) src = i - (1 << l);
          end else begin                         // down-sweep
            d = 2 * L - 2 - l;                   // L-2 .. 0
            if (((i + 1) % (1 << (d + 1))) == (1 << d) && i + 1 > (1 << (d + 1)))
              src = i - (1 << d);
          end
        end
      endcase
    end
  endfunction

  wire [W-1:0] p0 = a ^ b;
  wire [W-1:0] g0 = (a & b) | {{(W-1){1'b0}}, p0[0] & cin};
  // One word per level: simulators then wake only the next level on a change.
  wire [W-1:0] G [0:NL];
  wire [W-1:0] P [0:NL];
  assign G[0] = g0;
  assign P[0] = p0;
  genvar l, i;
  generate
    if (A < 0) begin : g_bad_arch
      unknown_arch_choice u_bad ();   // fails elaboration on purpose
    end
    for (l = 0; l < NL; l = l + 1) begin : lvl
      for (i = 0; i < W; i = i + 1) begin : b_
        if (src(A, l, i) >= 0) begin : op
          assign G[l+1][i] = G[l][i] | (P[l][i] & G[l][src(A, l, i)]);
          assign P[l+1][i] = P[l][i] & P[l][src(A, l, i)];
        end else begin : pass
          assign G[l+1][i] = G[l][i];
          assign P[l+1][i] = P[l][i];
        end
      end
    end
  endgenerate
  wire [W-1:0] c = G[NL];     // carry out of each bit
  assign s = p0 ^ {c[W-2:0], cin};
  assign cout = c[W-1];
endmodule

module addN #(
  parameter WIDTH = 32,
  parameter ARCH = "ks"
) (
  input  wire             clk,
  input  wire [WIDTH-1:0] a,
  input  wire [WIDTH-1:0] b,
  input  wire             cin,
  output reg  [WIDTH-1:0] sum,
  output reg              cout
);
  reg [WIDTH-1:0] a_q, b_q;
  reg cin_q;
  wire [WIDTH-1:0] s;
  wire co;
  addN_core #(.WIDTH(WIDTH), .ARCH(ARCH)) u_core (
    .a(a_q), .b(b_q), .cin(cin_q), .s(s), .cout(co));
  always @(posedge clk) begin
    a_q <= a; b_q <= b; cin_q <= cin;
    sum <= s; cout <= co;
  end
endmodule
