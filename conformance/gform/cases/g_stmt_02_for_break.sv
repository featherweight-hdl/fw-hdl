// fwc: id       G-STMT-02
// fwc: rule     G.7.2
// fwc: expect   accept
// fwc: desc     for loop with a constant trip count, a block-local variable, and break.
`include "fwc.svh"
(* fw_form = "g" *)
module lz_g (input logic clk, input logic rst, rv_if.cons i, rv_if.prod o);
    always_ff @(posedge clk)
        if (!rst && i.has && o.room) begin : mv
            logic [7:0] pos;
            pos = 8'd8;
            for (int k = 7; k >= 0; k--) begin
                if (i.item[k]) begin pos = 8'(k); break; end
            end
            o.load(pos);
            i.pop();
        end
endmodule

module conf_top (input logic clk,
                 input logic rst,
                 `FWC_IN(i, logic [7:0]),
                 `FWC_OUT(o, logic [7:0]));
    `FWC_CH_IN(i, logic [7:0])
    `FWC_CH_OUT(o, logic [7:0])
    lz_g u (.clk, .rst, .i, .o);
endmodule
