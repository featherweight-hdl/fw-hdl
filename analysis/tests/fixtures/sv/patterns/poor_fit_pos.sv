// mmio_regfile + glue positives: (1) a register file of four registers decoded from a bus
// address, with an address read mux; (2) a stateless parity helper, instantiated twice.
module pf_rf(input clk, input rst, input we, input [3:0] adr, input [31:0] din,
             output reg [31:0] dout, output reg [31:0] base, output reg [15:0] len);
  reg [7:0]  ctrl;
  reg [31:0] mask;
  wire base_we, len_we;
  assign base_we = we & (adr == 4'h0);
  assign len_we  = we & (adr == 4'h1);
  always @(posedge clk) if (rst) base <= 32'd0; else if (base_we) base <= din;
  always @(posedge clk) if (rst) len <= 16'd0; else if (len_we) len <= din[15:0];
  always @(posedge clk) if (rst) ctrl <= 8'd0; else if (we && adr == 4'h2) ctrl <= din[7:0];
  always @(posedge clk) if (rst) mask <= 32'd0; else if (we && adr == 4'h3) mask <= din;
  always @(posedge clk)
    case (adr)
      4'h0: dout <= base;
      4'h1: dout <= {16'd0, len};
      4'h2: dout <= {24'd0, ctrl};
      default: dout <= mask;
    endcase
endmodule

module pf_par(input [7:0] d, output p);
  assign p = ^d;
endmodule

module pf_pos(input clk, input rst, input we, input [3:0] adr, input [31:0] din,
              output [31:0] dout, output p0, output p1);
  wire [31:0] base;
  wire [15:0] len;
  pf_rf  rf(.clk(clk), .rst(rst), .we(we), .adr(adr), .din(din), .dout(dout),
            .base(base), .len(len));
  pf_par pa(.d(base[7:0]), .p(p0));
  pf_par pb(.d(len[7:0]), .p(p1));
endmodule
