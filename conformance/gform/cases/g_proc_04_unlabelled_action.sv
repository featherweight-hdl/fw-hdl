// fwc: id       G-PROC-04
// fwc: rule     G.5.1
// fwc: expect   reject
// fwc: by       rule
// fwc: desc     An action without a label.
`include "fwc.svh"
(* fw_form = "g" *)
module bad_g (input logic clk, input logic rst, rv_if.cons i, rv_if.prod o);
    always_ff @(posedge clk)
        if (!rst && i.has && o.room) begin o.load(i.item); i.pop(); end
endmodule

module conf_top (input logic clk,
                 input logic rst,
                 `FWC_IN(i, logic [7:0]),
                 `FWC_OUT(o, logic [7:0]));
    `FWC_CH_IN(i, logic [7:0])
    `FWC_CH_OUT(o, logic [7:0])
    bad_g u (.clk, .rst, .i, .o);
endmodule
