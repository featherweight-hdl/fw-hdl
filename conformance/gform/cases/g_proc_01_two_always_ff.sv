// fwc: id       G-PROC-01
// fwc: rule     G.3.1
// fwc: expect   reject
// fwc: by       rule
// fwc: desc     Two always_ff processes in one G-form module.
`include "fwc.svh"
(* fw_form = "g" *)
module bad_g (input logic clk, input logic rst, rv_if.cons i, rv_if.prod o);
    logic [7:0] n;
    always_ff @(posedge clk)
        if (!rst && i.has && o.room) begin : mv o.load(i.item); i.pop(); end
    always_ff @(posedge clk)
        if (rst) n <= '0; else n <= n + 8'd1;
endmodule

module conf_top (input logic clk,
                 input logic rst,
                 `FWC_IN(i, logic [7:0]),
                 `FWC_OUT(o, logic [7:0]));
    `FWC_CH_IN(i, logic [7:0])
    `FWC_CH_OUT(o, logic [7:0])
    bad_g u (.clk, .rst, .i, .o);
endmodule
