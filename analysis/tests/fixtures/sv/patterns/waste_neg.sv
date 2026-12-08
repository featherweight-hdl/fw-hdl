// cross_boundary_waste near misses: (1) a cross-instance copy with logic between (an add in
// the parent); (2) a register copy inside one instance; (3) a single handshake stage;
// (4) a cross-instance copy under an enable.
module wsn_src(input clk, input [7:0] a, input [7:0] b, output reg [7:0] q);
  always @(posedge clk) q <= a + b;
endmodule

module wsn_dst(input clk, input [7:0] d, output [7:0] y);
  reg [7:0] r;
  always @(posedge clk) r <= d;
  assign y = r ^ 8'h5a;
endmodule

module wsn_dst_en(input clk, input en, input [7:0] d, output [7:0] y);
  reg [7:0] r;
  always @(posedge clk) if (en) r <= d;
  assign y = r;
endmodule

module wsn_local(input clk, input [7:0] a, output [7:0] y);
  reg [7:0] q1, q2;
  always @(posedge clk) begin q1 <= a + 8'd3; q2 <= q1; end
  assign y = q2 ^ q1;
endmodule

module wsn_stage(input clk, input rst, input s_valid, output s_ready, input [31:0] s_data,
                 output reg m_valid, input m_ready, output reg [31:0] m_data);
  assign s_ready = !m_valid || m_ready;
  always @(posedge clk or posedge rst)
    if (rst) m_valid <= 1'b0; else if (s_ready) m_valid <= s_valid;
  always @(posedge clk) if (s_ready && s_valid) m_data <= s_data;
endmodule

module wsn_top(input clk, input rst, input en, input [7:0] a, input [7:0] b,
               output [7:0] y1, output [7:0] y2, output [7:0] y3,
               input c_valid, output c_ready, input [31:0] c_data,
               output d_valid, input d_ready, output [31:0] d_data);
  wire [7:0] q, q2, qi;
  wsn_src us(.clk(clk), .a(a), .b(b), .q(q));
  assign qi = q + 8'd1;
  wsn_dst ud(.clk(clk), .d(qi), .y(y1));
  wsn_src us2(.clk(clk), .a(b), .b(a), .q(q2));
  wsn_dst_en ue(.clk(clk), .en(en), .d(q2), .y(y2));
  wsn_local ul(.clk(clk), .a(a), .y(y3));
  wsn_stage s1(.clk(clk), .rst(rst), .s_valid(c_valid), .s_ready(c_ready), .s_data(c_data),
               .m_valid(d_valid), .m_ready(d_ready), .m_data(d_data));
endmodule
