// fwc: id       G-PROC-07
// fwc: rule     G.5.1
// fwc: expect   reject
// fwc: by       rule
// fwc: desc     A bare assignment at the action-list level (write it as `if (1'b1) begin : name`).
`include "fwc.svh"
(* fw_form = "g" *)
module bad_g (input logic clk, input logic rst, rv_if.cons i, rv_if.prod o);
    logic [7:0] n;
    always_ff @(posedge clk)
        if (rst) n <= '0;
        else begin
            n <= n + 8'd1;
            if (i.has && o.room) begin : mv o.load(i.item ^ n); i.pop(); end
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
