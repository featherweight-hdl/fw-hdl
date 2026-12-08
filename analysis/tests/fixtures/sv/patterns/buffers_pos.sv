// fifo / skid_buffer / handshake_register positives: (1) a 4-deep FIFO, write and read
// pointers each moved by their own enable, compared for full/empty; (2) a skid buffer, ready
// registered, a skid data register loaded under stall; (3) a pipeline register stage, ready
// passed through combinationally.
module bp_fifo(input clk, input rst, input wr, input rd, input [7:0] din, output [7:0] dout,
               output full, output empty);
  reg [7:0] mem [0:3];
  reg [2:0] wp, rp;
  always @(posedge clk) if (wr && !full) mem[wp[1:0]] <= din;
  always @(posedge clk or posedge rst)
    if (rst) wp <= 3'd0; else if (wr && !full) wp <= wp + 3'd1;
  always @(posedge clk or posedge rst)
    if (rst) rp <= 3'd0; else if (rd && !empty) rp <= rp + 3'd1;
  assign dout = mem[rp[1:0]];
  assign empty = wp == rp;
  assign full = (wp[1:0] == rp[1:0]) && (wp[2] != rp[2]);
endmodule

module bp_skid(input clk, input rst, input in_valid, output in_ready, input [15:0] in_data,
               output out_valid, input out_ready, output [15:0] out_data);
  reg rdy_r, ov_r, skid_v;
  reg [15:0] od_r, skid_d;
  assign in_ready = rdy_r;
  assign out_valid = ov_r;
  assign out_data = od_r;
  always @(posedge clk or posedge rst)
    if (rst) begin rdy_r <= 1'b1; ov_r <= 1'b0; skid_v <= 1'b0; end
    else begin
      if (out_ready || !ov_r) begin
        ov_r <= skid_v || in_valid;
        skid_v <= 1'b0;
        rdy_r <= 1'b1;
      end else if (in_valid && rdy_r) begin
        skid_v <= 1'b1;
        rdy_r <= 1'b0;
      end
    end
  always @(posedge clk) begin
    if (in_valid && rdy_r && ov_r && !out_ready) skid_d <= in_data;
    if (out_ready || !ov_r) od_r <= skid_v ? skid_d : in_data;
  end
endmodule

module bp_stage(input clk, input rst, input s_valid, output s_ready, input [31:0] s_data,
                output reg m_valid, input m_ready, output reg [31:0] m_data);
  assign s_ready = !m_valid || m_ready;
  always @(posedge clk or posedge rst)
    if (rst) m_valid <= 1'b0; else if (s_ready) m_valid <= s_valid;
  always @(posedge clk) if (s_ready && s_valid) m_data <= s_data;
endmodule

module bp_top(input clk, input rst, input wr, input rd, input [7:0] din, output [7:0] dout,
              output full, output empty,
              input a_valid, output a_ready, input [15:0] a_data,
              output b_valid, input b_ready, output [15:0] b_data,
              input c_valid, output c_ready, input [31:0] c_data,
              output d_valid, input d_ready, output [31:0] d_data);
  bp_fifo uf(.clk(clk), .rst(rst), .wr(wr), .rd(rd), .din(din), .dout(dout), .full(full),
             .empty(empty));
  bp_skid us(.clk(clk), .rst(rst), .in_valid(a_valid), .in_ready(a_ready), .in_data(a_data),
             .out_valid(b_valid), .out_ready(b_ready), .out_data(b_data));
  bp_stage up(.clk(clk), .rst(rst), .s_valid(c_valid), .s_ready(c_ready), .s_data(c_data),
              .m_valid(d_valid), .m_ready(d_ready), .m_data(d_data));
endmodule
