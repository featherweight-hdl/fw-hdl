// Near-miss negatives for valid_pipeline, credit_counter (plan section 5, M3).

// Stalled pipeline: the valids hold under `stall` (a ready in disguise), so not a
// ready-less valid pipeline.
module pn_stall(input clk, input rst, input stall, input i_valid, input [15:0] i_data,
                output reg o_valid, output reg [15:0] o_data);
  reg v1;
  reg [15:0] d1;
  always @(posedge clk or posedge rst)
    if (rst) begin v1 <= 1'b0; o_valid <= 1'b0; end
    else if (!stall) begin v1 <= i_valid; o_valid <= v1; end
  always @(posedge clk) if (!stall) begin d1 <= i_data; o_data <= d1; end
endmodule

// Valid-less delay line (fixed_delay's shape): no valid travels with the data.
module pn_delay(input clk, input [7:0] din, output reg [7:0] dout);
  reg [7:0] s1, s2;
  always @(posedge clk) begin s1 <= din; s2 <= s1; end
  always @(posedge clk) dout <= s2 ^ 8'h0f;
endmodule

// FIFO occupancy count: up on push, down on pop, but it counts entries of a memory.
module pn_count(input clk, input rst, input push, input pop, input [7:0] wd,
                output full);
  reg [7:0] mem [0:3];
  reg [1:0] wp;
  reg [2:0] cnt;
  assign full = cnt == 3'd4;
  always @(posedge clk) if (push) begin mem[wp] <= wd; wp <= wp + 2'd1; end
  always @(posedge clk or posedge rst)
    if (rst) cnt <= 3'd0;
    else if (push && !pop) cnt <= cnt + 3'd1;
    else if (pop && !push) cnt <= cnt - 3'd1;
endmodule

// Up-only counter: compared to a constant, but never decremented.
module pn_up(input clk, input rst, input tick, output done);
  reg [3:0] n;
  assign done = n == 4'd9;
  always @(posedge clk or posedge rst)
    if (rst) n <= 4'd0; else if (tick) n <= n + 4'd1;
endmodule

module pn_top(input clk, input rst, input stall, input i_valid, input [15:0] i_data,
              output o_valid, output [15:0] o_data, input [7:0] din, output [7:0] dout,
              input push, input pop, input [7:0] wd, output full, input tick, output done);
  pn_stall us(.clk(clk), .rst(rst), .stall(stall), .i_valid(i_valid), .i_data(i_data),
              .o_valid(o_valid), .o_data(o_data));
  pn_delay ud(.clk(clk), .din(din), .dout(dout));
  pn_count un(.clk(clk), .rst(rst), .push(push), .pop(pop), .wd(wd), .full(full));
  pn_up uu(.clk(clk), .rst(rst), .tick(tick), .done(done));
endmodule
