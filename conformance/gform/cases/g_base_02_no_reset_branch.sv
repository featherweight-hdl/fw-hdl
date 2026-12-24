// fwc: id       G-BASE-02
// fwc: rule     G.3.2
// fwc: expect   accept
// fwc: desc     No reset branch: every guard starts with !rst.
`include "fwc.svh"
(* fw_form = "g" *)
module cnt_g (input logic clk, input logic rst, rv_if.cons i, rv_if.prod o);
    logic [7:0] n;
    always_ff @(posedge clk) begin
        if (!rst && i.has && o.room) begin : mv
            o.load(i.item + n);
            i.pop();
            n <= n + 8'd1;
        end
    end
endmodule

module conf_top (input logic clk,
                 input logic rst,
                 `FWC_IN(i, logic [7:0]),
                 `FWC_OUT(o, logic [7:0]));
    `FWC_CH_IN(i, logic [7:0])
    `FWC_CH_OUT(o, logic [7:0])
    cnt_g u (.clk, .rst, .i, .o);
endmodule
