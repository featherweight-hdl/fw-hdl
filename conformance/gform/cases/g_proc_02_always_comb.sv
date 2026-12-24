// fwc: id       G-PROC-02
// fwc: rule     G.3.1 G.4.3
// fwc: expect   reject
// fwc: by       rule
// fwc: desc     An always_comb block in a G-form module (use assign or a function).
`include "fwc.svh"
(* fw_form = "g" *)
module bad_g (input logic clk, input logic rst, rv_if.cons i, rv_if.prod o);
    logic [7:0] y;
    always_comb y = i.item + 8'd1;
    always_ff @(posedge clk)
        if (!rst && i.has && o.room) begin : mv o.load(y); i.pop(); end
endmodule

module conf_top (input logic clk,
                 input logic rst,
                 `FWC_IN(i, logic [7:0]),
                 `FWC_OUT(o, logic [7:0]));
    `FWC_CH_IN(i, logic [7:0])
    `FWC_CH_OUT(o, logic [7:0])
    bad_g u (.clk, .rst, .i, .o);
endmodule
