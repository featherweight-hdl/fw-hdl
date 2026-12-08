// cycle_counted + pin_interface positives: (1) a bus slave at the top pins, whose ack is a
// register loaded from stb & cyc, with 8-bit address and data (pin_interface); (2) a
// sideband req/ack pair, ack registered from req, no wider ports (cycle_counted).
module np_slv(input clk, input rst, input cyc, input stb, input we, input [7:0] adr,
              input [7:0] din, output reg [7:0] dout, output reg ack);
  reg [7:0] r;
  always @(posedge clk or posedge rst)
    if (rst) ack <= 1'b0; else ack <= cyc & stb & !ack;
  always @(posedge clk) if (cyc & stb & we) r <= din;
  always @(posedge clk) dout <= r ^ {8{adr[0]}};
endmodule

module np_hs(input clk, input [1:0] req, input [1:0] nd, output reg [1:0] ack);
  always @(posedge clk) ack <= req & ~ack & ~nd;
endmodule

module np_top(input clk, input rst, input bus_cyc_i, input bus_stb_i, input bus_we_i,
              input [7:0] bus_adr_i, input [7:0] bus_dat_i, output [7:0] bus_dat_o,
              output bus_ack_o, input [1:0] dma_req_i, input [1:0] dma_nd_i,
              output [1:0] dma_ack_o);
  wire [1:0] req;
  assign req = dma_req_i;               // top-level wiring is followed
  np_slv us(.clk(clk), .rst(rst), .cyc(bus_cyc_i), .stb(bus_stb_i), .we(bus_we_i),
            .adr(bus_adr_i), .din(bus_dat_i), .dout(bus_dat_o), .ack(bus_ack_o));
  np_hs  uh(.clk(clk), .req(req), .nd(dma_nd_i), .ack(dma_ack_o));
endmodule
