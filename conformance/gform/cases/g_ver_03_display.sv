// fwc: id       G-VER-03
// fwc: rule     S.1.2 S.8.1
// fwc: expect   accept
// fwc: desc     $display in a separate simulation-only block (`ifndef SYNTHESIS) that reads state.
`include "fwc.svh"
(* fw_form = "g" *)
module dbg_g (input logic clk, input logic rst, rv_if.cons i, rv_if.prod o);
    always_ff @(posedge clk)
        if (!rst && i.has && o.room) begin : mv o.load(i.item); i.pop(); end
`ifndef SYNTHESIS
    always @(posedge clk) if (!rst && i.has && o.room) $display("%t mv %h", $time, i.item);
`endif
endmodule

module conf_top (input logic clk,
                 input logic rst,
                 `FWC_IN(i, logic [7:0]),
                 `FWC_OUT(o, logic [7:0]));
    `FWC_CH_IN(i, logic [7:0])
    `FWC_CH_OUT(o, logic [7:0])
    dbg_g u (.clk, .rst, .i, .o);
endmodule
