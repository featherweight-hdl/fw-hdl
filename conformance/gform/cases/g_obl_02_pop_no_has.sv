// fwc: id       G-OBL-02
// fwc: rule     G.6.2
// fwc: expect   reject
// fwc: by       tool
// fwc: fails    bmc Assert failed in conf_top: rv_if\.sv:
// fwc: desc     A pop whose guard omits has. The BMC usage check must fail.
`include "fwc.svh"
(* fw_form = "g" *)
module nohas_g (input logic clk, input logic rst, rv_if.cons i, rv_if.prod o);
    always_ff @(posedge clk)
        if (!rst && o.room) begin : mv o.load(i.item); i.pop(); end
endmodule

module conf_top (input logic clk,
                 input logic rst,
                 `FWC_IN(i, logic [7:0]),
                 `FWC_OUT(o, logic [7:0]));
    `FWC_CH_IN(i, logic [7:0])
    `FWC_CH_OUT(o, logic [7:0])
    nohas_g u (.clk, .rst, .i, .o);
endmodule
