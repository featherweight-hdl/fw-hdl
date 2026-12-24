// fwc: id       G-STMT-01
// fwc: rule     G.7.1
// fwc: expect   accept
// fwc: desc     case, unique case and casez inside an action.
`include "fwc.svh"
(* fw_form = "g" *)
module case_g (input logic clk, input logic rst, rv_if.cons i, rv_if.prod o);
    always_ff @(posedge clk)
        if (!rst && i.has && o.room) begin : mv
            logic [7:0] y;
            unique case (i.item[1:0])
                2'd0: y = i.item;
                2'd1: y = ~i.item;
                2'd2: y = i.item << 1;
                default: y = '0;
            endcase
            casez (i.item[7:6])
                2'b1?: y[7] = 1'b1;
                default: ;
            endcase
            o.load(y);
            i.pop();
        end
endmodule

module conf_top (input logic clk,
                 input logic rst,
                 `FWC_IN(i, logic [7:0]),
                 `FWC_OUT(o, logic [7:0]));
    `FWC_CH_IN(i, logic [7:0])
    `FWC_CH_OUT(o, logic [7:0])
    case_g u (.clk, .rst, .i, .o);
endmodule
