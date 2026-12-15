// T2 benchmark: 32-bit skid buffer (valid/ready, full throughput, two
// entries). Every output (s_ready, m_valid, m_data) comes straight from a
// flop, so the block is its own registered-output harness. The inputs are
// NOT registered: a register on s_valid/m_ready would change the
// handshake protocol, so here the harness is the design's own registers.
module skid32 (
  input  wire        clk,
  input  wire        rst,
  input  wire        s_valid,
  output reg         s_ready,
  input  wire [31:0] s_data,
  output reg         m_valid,
  input  wire        m_ready,
  output reg  [31:0] m_data
);
  reg [31:0] skid_data;
  reg        skid_valid;
  wire s_fire = s_valid & s_ready;
  wire m_free = ~m_valid | m_ready;    // output register takes a word
  always @(posedge clk) begin
    if (rst) begin
      m_valid <= 1'b0; skid_valid <= 1'b0; s_ready <= 1'b0;
    end else begin
      if (m_free) begin
        if (skid_valid) begin
          m_data <= skid_data; m_valid <= 1'b1; skid_valid <= 1'b0;
        end else begin
          m_data <= s_data; m_valid <= s_fire;
        end
        if (skid_valid & s_fire) begin
          skid_data <= s_data; skid_valid <= 1'b1;
        end
      end else if (s_fire) begin
        skid_data <= s_data; skid_valid <= 1'b1;
      end
      // ready next cycle iff the skid register will be empty
      s_ready <= ~(skid_valid & ~m_free) & ~(~m_free & s_fire) &
                 ~(m_free & skid_valid & s_fire);
    end
  end
endmodule
