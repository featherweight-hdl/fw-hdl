// Producer: registered valid/data, held while !ready (good).
module prod(input clk, input rst_n, input go, input [7:0] din,
            output reg out_valid, input out_ready, output reg [7:0] out_data);
  always @(posedge clk or negedge rst_n)
    if (!rst_n) begin out_valid <= 1'b0; out_data <= 8'd0; end
    else if (!out_valid | out_ready) begin out_valid <= go; out_data <= din; end
endmodule

// Producer that overwrites data under stall (bad).
module prod_bad(input clk, input go, input [7:0] din,
                output reg out_valid, input out_ready, output reg [7:0] out_data);
  always @(posedge clk) begin
    out_data <= din;
    if (out_ready) out_valid <= go;
  end
endmodule

// Consumer whose ready depends combinationally on valid.
module cons(input clk, input in_valid, output in_ready, input [7:0] in_data,
            output reg [7:0] q);
  reg busy;
  wire fire;
  assign in_ready = !busy & in_valid;
  assign fire = in_valid & in_ready;
  always @(posedge clk) if (fire) q <= in_data;
  always @(posedge clk) busy <= fire;
endmodule

module handshake(input clk, input rst_n, input go, input [7:0] din,
                 output [7:0] q0, output [7:0] q1);
  wire v0, r0, v1, r1;
  wire [7:0] d0, d1;
  prod     p0(.clk(clk), .rst_n(rst_n), .go(go), .din(din), .out_valid(v0), .out_ready(r0), .out_data(d0));
  cons     c0(.clk(clk), .in_valid(v0), .in_ready(r0), .in_data(d0), .q(q0));
  prod_bad p1(.clk(clk), .go(go), .din(din), .out_valid(v1), .out_ready(r1), .out_data(d1));
  cons     c1(.clk(clk), .in_valid(v1), .in_ready(r1), .in_data(d1), .q(q1));
endmodule
