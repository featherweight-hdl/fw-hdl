// T1 benchmark: 32-bit Kogge-Stone parallel-prefix adder in the
// registered-I/O harness (inputs and outputs registered on clk).
// Prefix network: 5 levels, span 1,2,4,8,16; carry-in folded in as g[-1].
module add32_ks_core (
  input  wire [31:0] a,
  input  wire [31:0] b,
  input  wire        cin,
  output wire [31:0] s,
  output wire        cout
);
  wire [31:0] p0 = a ^ b;
  // Bit 0 absorbs carry-in: g0' = g0 | p0 & cin.
  wire [31:0] g0 = (a & b) | {31'b0, p0[0] & cin};
  // Level l occupies bits [32*l +: 32] of G and P.
  wire [32*6-1:0] G, P;
  assign G[31:0] = g0;
  assign P[31:0] = p0;
  genvar l, i;
  generate
    for (l = 0; l < 5; l = l + 1) begin : lvl
      for (i = 0; i < 32; i = i + 1) begin : b_
        if (i >= (1 << l)) begin : op
          assign G[32*(l+1)+i] = G[32*l+i] | (P[32*l+i] & G[32*l+i-(1<<l)]);
          assign P[32*(l+1)+i] = P[32*l+i] & P[32*l+i-(1<<l)];
        end else begin : pass
          assign G[32*(l+1)+i] = G[32*l+i];
          assign P[32*(l+1)+i] = P[32*l+i];
        end
      end
    end
  endgenerate
  // Carry into bit i is the group generate of bits [i-1:0] (and cin).
  wire [32:0] c = {G[32*5 +: 32], cin};
  assign s    = p0 ^ c[31:0];
  assign cout = c[32];
endmodule

module add32_ks (
  input  wire        clk,
  input  wire [31:0] a,
  input  wire [31:0] b,
  input  wire        cin,
  output reg  [31:0] sum,
  output reg         cout
);
  reg  [31:0] a_q, b_q;
  reg         cin_q;
  wire [31:0] s;
  wire        co;
  always @(posedge clk) begin
    a_q <= a; b_q <= b; cin_q <= cin;
    sum <= s; cout <= co;
  end
  add32_ks_core u_core (.a(a_q), .b(b_q), .cin(cin_q), .s(s), .cout(co));
endmodule
