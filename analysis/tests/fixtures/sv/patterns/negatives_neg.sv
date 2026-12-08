// cycle_counted + pin_interface near misses: (1) an ack that is a free-running toggle, not a
// function of req; (2) an ack that is req passed through combinationally (no register);
// (3) a registered req/ack pair between two sub-instances, not at the top pins.
module nn_tog(input clk, input [7:0] din, input req, output reg ack, output reg [7:0] dout);
  always @(posedge clk) ack <= !ack;
  always @(posedge clk) dout <= din;
endmodule

module nn_comb(input req, output ack);
  assign ack = req;
endmodule

module nn_src(input clk, input ack, output reg req);
  always @(posedge clk) req <= !ack;
endmodule

module nn_snk(input clk, input req, output reg ack);
  always @(posedge clk) ack <= req & !ack;
endmodule

module nn_top(input clk, input t_req_i, input [7:0] t_dat_i, output t_ack_o,
              output [7:0] t_dat_o, input c_req_i, output c_ack_o);
  wire r, a;
  nn_tog  ut(.clk(clk), .din(t_dat_i), .req(t_req_i), .ack(t_ack_o), .dout(t_dat_o));
  nn_comb uc(.req(c_req_i), .ack(c_ack_o));
  nn_src  u1(.clk(clk), .ack(a), .req(r));
  nn_snk  u2(.clk(clk), .req(r), .ack(a));
endmodule
