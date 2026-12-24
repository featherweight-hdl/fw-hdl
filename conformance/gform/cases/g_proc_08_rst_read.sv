// fwc: id       G-PROC-08
// fwc: rule     G.3.3
// fwc: expect   reject
// fwc: by       rule
// fwc: desc     rst read inside an action body.
`include "fwc.svh"
(* fw_form = "g" *)
module bad_g (input logic clk, input logic rst, rv_if.cons i, rv_if.prod o);
    always_ff @(posedge clk)
        if (i.has && o.room) begin : mv
            if (!rst) begin o.load(i.item); i.pop(); end
        end
endmodule

module conf_top (input logic clk,
                 input logic rst,
                 `FWC_IN(i, logic [7:0]),
                 `FWC_OUT(o, logic [7:0]));
    `FWC_CH_IN(i, logic [7:0])
    `FWC_CH_OUT(o, logic [7:0])
    bad_g u (.clk, .rst, .i, .o);
endmodule
