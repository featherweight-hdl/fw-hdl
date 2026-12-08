// Model facts for the two-process style (`x_next` in `always @*`, `x_reg <= x_next`),
// sync resets written first or last, net declaration initializers and functions.
module two_process(input clk, input rst, input go, input stop, input [7:0] din,
                   output [7:0] dout, output busy);
  function [7:0] inc(input [7:0] x);
    inc = x + 8'd1;
  endfunction
  reg busy_reg, busy_next, load; reg [7:0] d_reg;
  wire idle = !busy_reg;
  assign busy = busy_reg;
  assign dout = d_reg;
  always @* begin
    busy_next = busy_reg; load = 1'b0;
    if (idle && go) begin busy_next = 1'b1; load = 1'b1; end
    else if (stop) busy_next = 1'b0;
  end
  always @(posedge clk) begin
    if (rst) busy_reg <= 1'b0;
    else busy_reg <= busy_next;
    if (load) d_reg <= inc(din);
  end
endmodule

module reset_last(input clk, input rst, input en, input [3:0] d, output reg [3:0] q,
                  output reg v);
  always @(posedge clk) begin
    v <= en;
    if (en) q <= d;
    if (rst) v <= 1'b0;
  end
endmodule
