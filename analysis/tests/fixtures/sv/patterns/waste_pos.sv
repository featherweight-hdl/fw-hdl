// cross_boundary_waste positives: (1) a register copied through an output port into a plain
// register of a sibling instance; (2) two handshake stages back to back; (3) FIFO -> FIFO.
module wsp_src(input clk, input rst, input [7:0] a, input [7:0] b, output [7:0] q);
  reg [7:0] q_r;
  assign q = q_r;
  always @(posedge clk or posedge rst) if (rst) q_r <= 8'd0; else q_r <= a + b;
endmodule

module wsp_dst(input clk, input [7:0] d, output [7:0] y);
  reg [7:0] r;
  always @(posedge clk) r <= d;
  assign y = r ^ 8'h5a;
endmodule

module wsp_stage(input clk, input rst, input s_valid, output s_ready, input [31:0] s_data,
                 output reg m_valid, input m_ready, output reg [31:0] m_data);
  assign s_ready = !m_valid || m_ready;
  always @(posedge clk or posedge rst)
    if (rst) m_valid <= 1'b0; else if (s_ready) m_valid <= s_valid;
  always @(posedge clk) if (s_ready && s_valid) m_data <= s_data;
endmodule

module wsp_fifo(input clk, input rst, input wr, input rd, input [7:0] din, output [7:0] dout,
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

module wsp_top(input clk, input rst, input [7:0] a, input [7:0] b, output [7:0] y,
               input c_valid, output c_ready, input [31:0] c_data,
               output d_valid, input d_ready, output [31:0] d_data,
               input wr, input rd, input [7:0] din, output [7:0] dout);
  wire [7:0] q;
  wsp_src us(.clk(clk), .rst(rst), .a(a), .b(b), .q(q));
  wsp_dst ud(.clk(clk), .d(q), .y(y));
  wire mv, mr;
  wire [31:0] md;
  wsp_stage s1(.clk(clk), .rst(rst), .s_valid(c_valid), .s_ready(c_ready), .s_data(c_data),
               .m_valid(mv), .m_ready(mr), .m_data(md));
  wsp_stage s2(.clk(clk), .rst(rst), .s_valid(mv), .s_ready(mr), .s_data(md),
               .m_valid(d_valid), .m_ready(d_ready), .m_data(d_data));
  wire [7:0] fd;
  wire f1_full, f1_empty, f2_full, f2_empty;
  wsp_fifo f1(.clk(clk), .rst(rst), .wr(wr), .rd(!f1_empty && !f2_full), .din(din), .dout(fd),
              .full(f1_full), .empty(f1_empty));
  wsp_fifo f2(.clk(clk), .rst(rst), .wr(!f1_empty && !f2_full), .rd(rd), .din(fd), .dout(dout),
              .full(f2_full), .empty(f2_empty));
endmodule
