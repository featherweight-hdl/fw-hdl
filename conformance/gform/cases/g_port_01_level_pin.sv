// fwc: id       G-PORT-01
// fwc: rule     G.2.1
// fwc: expect   reject
// fwc: by       rule
// fwc: desc     A level input pin read in a guard. Synthesizable, but its value has no defined cycle once scheduling is open.
`include "fwc.svh"
(* fw_form = "g" *)
module bad_g (input logic clk, input logic rst, input logic en, rv_if.cons i, rv_if.prod o);
    always_ff @(posedge clk)
        if (!rst && en && i.has && o.room) begin : mv o.load(i.item); i.pop(); end
endmodule

module conf_top (input logic clk,
                 input logic rst, input logic en,
                 `FWC_IN(i, logic [7:0]),
                 `FWC_OUT(o, logic [7:0]));
    `FWC_CH_IN(i, logic [7:0])
    `FWC_CH_OUT(o, logic [7:0])
    bad_g u (.clk, .rst, .en, .i, .o);
endmodule
