// fwc: id       G-PROC-06
// fwc: rule     G.5.3
// fwc: expect   reject
// fwc: by       rule
// fwc: desc     A blocking write of a module state variable inside an action.
`include "fwc.svh"
(* fw_form = "g" *)
module bad_g (input logic clk, input logic rst, rv_if.cons i, rv_if.prod o);
    logic [7:0] n;
    always_ff @(posedge clk)
        if (rst) n <= '0;
        else begin
            if (i.has && o.room) begin : mv n = n + i.item; o.load(n); i.pop(); end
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
