// fwc: id       G-PROC-05
// fwc: rule     G.5.1
// fwc: expect   reject
// fwc: by       rule
// fwc: desc     An action with an else branch at the action-list level.
`include "fwc.svh"
(* fw_form = "g" *)
module bad_g (input logic clk, input logic rst, rv_if.cons i, rv_if.prod o);
    logic [7:0] idle;
    always_ff @(posedge clk)
        if (rst) idle <= '0;
        else begin
            if (i.has && o.room) begin : mv o.load(i.item); i.pop(); end
            else idle <= idle + 8'd1;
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
