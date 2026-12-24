// fwc: id       G-TYPE-03
// fwc: rule     S.4.2
// fwc: expect   accept
// fwc: desc     A packed 2-D state vector indexed by a variable.
`include "fwc.svh"
(* fw_form = "g" *)
module p2d_g (input logic clk, input logic rst, rv_if.cons i, rv_if.prod o);
    logic [3:0][7:0] rf;
    logic [1:0] wp;
    always_ff @(posedge clk)
        if (rst) wp <= '0;
        else begin
            if (i.has && o.room) begin : mv
                rf[wp] <= i.item;
                o.load(rf[i.item[1:0]]);
                i.pop();
                wp <= wp + 2'd1;
            end
        end
endmodule

module conf_top (input logic clk,
                 input logic rst,
                 `FWC_IN(i, logic [7:0]),
                 `FWC_OUT(o, logic [7:0]));
    `FWC_CH_IN(i, logic [7:0])
    `FWC_CH_OUT(o, logic [7:0])
    p2d_g u (.clk, .rst, .i, .o);
endmodule
