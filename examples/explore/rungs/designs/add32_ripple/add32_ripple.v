// T1 benchmark: 32-bit ripple-carry adder in the registered-I/O harness.
// Inputs (a, b, cin) and outputs (sum, cout) are registered on clk, so the
// only timed path of interest is the adder core between two flop stages.
module add32_ripple_core (
  input  wire [31:0] a,
  input  wire [31:0] b,
  input  wire        cin,
  output wire [31:0] s,
  output wire        cout
);
  wire [32:0] c;
  assign c[0] = cin;
  genvar i;
  generate
    for (i = 0; i < 32; i = i + 1) begin : fa
      assign s[i]   = a[i] ^ b[i] ^ c[i];
      assign c[i+1] = (a[i] & b[i]) | (c[i] & (a[i] ^ b[i]));
    end
  endgenerate
  assign cout = c[32];
endmodule

module add32_ripple (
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
  add32_ripple_core u_core (.a(a_q), .b(b_q), .cin(cin_q), .s(s), .cout(co));
endmodule
