// T1/T2 benchmark: CRC-32 (IEEE 802.3, reflected, poly 0xEDB88320),
// 8 bits per clock, in the registered-I/O harness: init, en, data are
// registered on entry, crc is registered on exit. init loads 0xFFFFFFFF;
// crc output is the running value XOR 0xFFFFFFFF (the final CRC).
module crc32_8 (
  input  wire        clk,
  input  wire        init,
  input  wire        en,
  input  wire [7:0]  data,
  output reg  [31:0] crc
);
  reg        init_q, en_q;
  reg [7:0]  data_q;
  reg [31:0] state;

  function [31:0] next8(input [31:0] c, input [7:0] d);
    integer i;
    reg [31:0] x;
    begin
      x = c;
      for (i = 0; i < 8; i = i + 1)
        x = (x[0] ^ d[i]) ? ((x >> 1) ^ 32'hEDB88320) : (x >> 1);
      next8 = x;
    end
  endfunction

  always @(posedge clk) begin
    init_q <= init; en_q <= en; data_q <= data;
    if (init_q)    state <= 32'hFFFFFFFF;
    else if (en_q) state <= next8(state, data_q);
    crc <= ~state;
  end
endmodule
