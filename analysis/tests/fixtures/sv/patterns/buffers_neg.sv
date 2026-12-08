// Near misses for fifo / skid_buffer / handshake_register: (1) a delay-line ring buffer, both
// pointers moved by one enable (no full/empty); (2) a valid pipeline register with no ready
// input; (3) a valid/ready stage whose data path is combinational (no data register).
module bn_ring(input clk, input en, input [7:0] din, output [7:0] dout);
  reg [7:0] mem [0:3];
  reg [1:0] wp, rp;
  always @(posedge clk) if (en) mem[wp] <= din;
  always @(posedge clk) if (en) begin wp <= wp + 2'd1; rp <= wp - 2'd2; end
  assign dout = mem[rp];
endmodule

module bn_vpipe(input clk, input rst, input i_valid, input [15:0] i_data, output reg o_valid,
                output reg [15:0] o_data, output busy);
  assign busy = o_valid;
  always @(posedge clk or posedge rst)
    if (rst) o_valid <= 1'b0; else o_valid <= i_valid;
  always @(posedge clk) if (i_valid) o_data <= i_data;
endmodule

module bn_comb(input clk, input rst, input s_valid, output s_ready, input [15:0] s_data,
               output reg m_valid, input m_ready, output [15:0] m_data);
  assign s_ready = m_ready;
  assign m_data = s_data ^ 16'h5a5a;
  always @(posedge clk or posedge rst)
    if (rst) m_valid <= 1'b0; else if (m_ready) m_valid <= s_valid;
endmodule

module bn_top(input clk, input rst, input en, input [7:0] din, output [7:0] dout,
              input i_valid, input [15:0] i_data, output o_valid, output [15:0] o_data,
              output busy, input s_valid, output s_ready, input [15:0] s_data,
              output m_valid, input m_ready, output [15:0] m_data);
  bn_ring ur(.clk(clk), .en(en), .din(din), .dout(dout));
  bn_vpipe uv(.clk(clk), .rst(rst), .i_valid(i_valid), .i_data(i_data), .o_valid(o_valid),
              .o_data(o_data), .busy(busy));
  bn_comb uc(.clk(clk), .rst(rst), .s_valid(s_valid), .s_ready(s_ready), .s_data(s_data),
             .m_valid(m_valid), .m_ready(m_ready), .m_data(m_data));
endmodule
