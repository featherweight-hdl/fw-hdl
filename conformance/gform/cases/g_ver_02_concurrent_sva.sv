// fwc: id       G-VER-02
// fwc: rule     S.8.2
// fwc: expect   accept
// fwc: xfail    bmc yosys-slang 0.71: concurrent SVA unsupported (encountered unsupported SVA feature)
// fwc: desc     A concurrent SVA property in verification text. The LRM allows it; yosys-slang 0.71 rejects it.
`include "fwc.svh"
(* fw_form = "g" *)
module sva_g (input logic clk, input logic rst, rv_if.cons i, rv_if.prod o);
    always_ff @(posedge clk)
        if (!rst && i.has && o.room) begin : mv o.load(i.item); i.pop(); end
`ifdef FORMAL
    a_prog: assert property (@(posedge clk) disable iff (rst) i.has && o.room |=> !(i.has && o.room) || 1'b1);
`endif
endmodule

module conf_top (input logic clk,
                 input logic rst,
                 `FWC_IN(i, logic [7:0]),
                 `FWC_OUT(o, logic [7:0]));
    `FWC_CH_IN(i, logic [7:0])
    `FWC_CH_OUT(o, logic [7:0])
    sva_g u (.clk, .rst, .i, .o);
endmodule
