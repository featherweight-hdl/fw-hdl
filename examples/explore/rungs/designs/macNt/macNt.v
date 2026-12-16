// Phase-4.1a variant of macN (CUTA/CUTB ignored; cuts from the tail-aware model).
// Phase-3.4b design: WIDTH-bit multiply-accumulate, acc += a * b (mod
// 2^(2*WIDTH)), folded over FOLD cycles per product.
//   FOLD   1 | 2 | 4   cycles per result. b is split into FOLD chunks of
//                      C = WIDTH/FOLD bits; one multiplier (mulN_core, WIDTH
//                      wide, b zero-extended from C bits so synthesis trims
//                      the unused rows) computes a * chunk each cycle and the
//                      accumulator adds it shifted by C * chunk index.
//   STAGES 0..5        pipeline registers inside the multiplier (mulN_core
//                      cut rule, or CUTA/CUTB explicit cuts as in mulN.v).
//   PPG/RED/FINAL      multiplier structure, as mulN.v.
// Protocol: rst clears the accumulator and the phase. A new (a, b) is taken
// (into the operand registers, which are the input registers) at the first
// edge after rst falls and every FOLD edges after that; the accumulator holds
// the exact running sum through vector v at edge v*FOLD + FOLD + STAGES
// (edges counted from 0 at the first load). Throughput 1/FOLD, latency
// FOLD + STAGES + 1 edges from load to the sum. No output register: acc is a
// register.
module macNt #(
  parameter WIDTH = 32,
  parameter FOLD = 1,
  parameter PPG = "and",
  parameter RED = "wallace",
  parameter FINAL = "ks",
  parameter STAGES = 0,
  parameter integer CUTA = -1,
  parameter integer CUTB = 0
) (
  input  wire               clk,
  input  wire               rst,
  input  wire [WIDTH-1:0]   a,
  input  wire [WIDTH-1:0]   b,
  output reg  [2*WIDTH-1:0] acc
);
  localparam integer W = WIDTH;
  // 4.1a model cuts (explore/results/phase4/macN_model.py): the accumulate
  // add dominates, so the first register goes after the core's final adder
  // (global boundary T = 14 for W32 and/wallace/ks); further stages go at the
  // first boundaries (the model is indifferent to them).
  localparam integer CUTM = (STAGES == 0) ? -1 : ((1 << 14) | ((1 << (STAGES - 1)) - 1));
  localparam integer C = WIDTH / FOLD;              // chunk bits
  localparam integer KB = (FOLD > 1) ? $clog2(FOLD) : 1;

  reg [W-1:0] op_a, op_b;
  reg [KB-1:0] cnt;      // phase: load when 0
  reg [KB-1:0] k;        // chunk index of the cycle after the edge
  always @(posedge clk) begin
    if (rst) begin
      cnt <= 0; k <= 0; op_a <= 0; op_b <= 0;
    end else begin
      cnt <= (cnt == FOLD - 1) ? 0 : cnt + 1;
      k <= cnt;
      if (cnt == 0) begin
        op_a <= a; op_b <= b;
      end
    end
  end

  wire [C-1:0] chunk = (FOLD == 1) ? op_b[C-1:0] : op_b[k * C +: C];
  wire [W-1:0] bz = {{(W - C){1'b0}}, chunk};
  wire [2*W-1:0] p;
  mulN_core #(.WIDTH(W), .PPG(PPG), .RED(RED), .FINAL(FINAL),
              .STAGES(STAGES), .CUTA(CUTM), .CUTB(0)) u_core (
    .clk(clk), .a(op_a), .b(bz), .p(p));

  // Chunk index travels with the product through the STAGES registers.
  // kd[s*KB +: KB] = index s registers after k.
  wire [KB*(STAGES+1)-1:0] kd;
  assign kd[KB-1:0] = k;
  genvar s;
  generate
    for (s = 1; s <= STAGES; s = s + 1) begin : kpipe
      reg [KB-1:0] q;
      always @(posedge clk) q <= rst ? {KB{1'b0}} : kd[(s-1)*KB +: KB];
      assign kd[s*KB +: KB] = q;
    end
  endgenerate
  wire [KB-1:0] kl = kd[STAGES*KB +: KB];

  // Only the low 2W bits matter; a chunk product is W + C bits.
  wire [2*W-1:0] ps = (FOLD == 1) ? p : (p << (C * kl));
  always @(posedge clk) begin
    if (rst) acc <= 0;
    else acc <= acc + ps;
  end
endmodule
