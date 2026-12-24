// fwc: id       G-BASE-01
// fwc: rule     G.1 G.3.1 G.5.1
// fwc: expect   accept
// fwc: desc     Minimal G-form module: one always_ff, reset branch, one named guarded action.
`include "fwc.svh"
(* fw_form = "g" *)
module pass_g (input logic clk, input logic rst, rv_if.cons i, rv_if.prod o);
    always_ff @(posedge clk)
        if (rst) begin
        end else begin
            if (i.has && o.room) begin : mv
                o.load(i.item);
                i.pop();
            end
        end
endmodule

module conf_top (input logic clk,
                 input logic rst,
                 `FWC_IN(i, logic [7:0]),
                 `FWC_OUT(o, logic [7:0]));
    `FWC_CH_IN(i, logic [7:0])
    `FWC_CH_OUT(o, logic [7:0])
    pass_g u (.clk, .rst, .i, .o);
endmodule
