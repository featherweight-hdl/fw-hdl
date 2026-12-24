// fwc: id       G-PORT-06
// fwc: rule     G.8.1
// fwc: expect   accept
// fwc: desc     Multiport by lanes: N separate rv_if ports, one per input, round-robin by constant-index code.
`include "fwc.svh"
(* fw_form = "g" *)
module arbl_g (input logic clk, input logic rst, rv_if.cons a, rv_if.cons b, rv_if.prod o);
    logic last;
    always_ff @(posedge clk)
        if (rst) last <= 1'b0;
        else begin
            if (o.room && a.has && (last || !b.has)) begin : ga o.load(a.item); a.pop(); last <= 1'b0; end
            if (o.room && b.has && (!last || !a.has)) begin : gb o.load(b.item); b.pop(); last <= 1'b1; end
        end
endmodule

module conf_top (input logic clk,
                 input logic rst,
                 `FWC_IN(a, logic [7:0]),
                 `FWC_IN(b, logic [7:0]),
                 `FWC_OUT(o, logic [7:0]));
    `FWC_CH_IN(a, logic [7:0])
    `FWC_CH_IN(b, logic [7:0])
    `FWC_CH_OUT(o, logic [7:0])
    arbl_g u (.clk, .rst, .a, .b, .o);
endmodule
