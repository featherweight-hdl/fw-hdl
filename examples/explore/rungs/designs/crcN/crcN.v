// T2 phase-1 design: CRC-32 (IEEE 802.3, reflected, poly 0xEDB88320) taking
// DW message bits per clock (bit 0 first), in the registered-I/O harness:
// init, en, data are registered on entry, crc is registered on exit. init
// loads 0xFFFFFFFF; crc is the running value XOR 0xFFFFFFFF (the final CRC).
//   DW  1 | 8 | 32 | 64   serial ... parallel: the next-state function is a
//                         32 x (32 + DW) XOR matrix; throughput = DW bits/clock.
// DW is an implementation choice at a fixed throughput (bits/s = DW / period),
// but it changes the data port width, so it is marked latency-changing.
module crcN #(
  parameter DW = 8
) (
  input  wire          clk,
  input  wire          init,
  input  wire          en,
  input  wire [DW-1:0] data,
  output reg  [31:0]   crc
);
  reg          init_q, en_q;
  reg [DW-1:0] data_q;
  reg [31:0]   state;

  function [31:0] nextw(input [31:0] c, input [DW-1:0] d);
    integer i;
    reg [31:0] x;
    begin
      x = c;
      for (i = 0; i < DW; i = i + 1)
        x = (x[0] ^ d[i]) ? ((x >> 1) ^ 32'hEDB88320) : (x >> 1);
      nextw = x;
    end
  endfunction

  always @(posedge clk) begin
    init_q <= init; en_q <= en; data_q <= data;
    if (init_q)    state <= 32'hFFFFFFFF;
    else if (en_q) state <= nextw(state, data_q);
    crc <= ~state;
  end
endmodule
