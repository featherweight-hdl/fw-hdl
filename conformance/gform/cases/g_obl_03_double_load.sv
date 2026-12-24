// fwc: id       G-OBL-03
// fwc: rule     G.6.3
// fwc: expect   reject
// fwc: by       rule
// fwc: desc     Two actions that can load one channel in the same cycle (guards not exclusive). One item is lost; no tool sees it.
// fwc: note     needs a checker: static (guard exclusivity) or a FORMAL per-cycle call counter in rv_if
`include "fwc.svh"
(* fw_form = "g" *)
module bad_g (input logic clk, input logic rst, rv_if.cons i, rv_if.prod o);
    always_ff @(posedge clk)
        if (!rst) begin
            if (i.has && o.room) begin : mv o.load(i.item); i.pop(); end
            if (o.room && i.item[0]) begin : dup o.load(8'hee); end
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
