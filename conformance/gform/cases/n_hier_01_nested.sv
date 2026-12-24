// fwc: id       N-HIER-01
// fwc: rule     N.7
// fwc: expect   accept
// fwc: desc     Three levels: a structural module instancing a structural sub-module that instances G-form leaves.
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

module pair (input logic clk, input logic rst, rv_if.cons i, rv_if.prod o);
    rv_if #(.T(logic [7:0])) m (clk, rst);
    pass_g u0 (.clk, .rst, .i(i), .o(m));
    pass_g u1 (.clk, .rst, .i(m), .o(o));
endmodule
module conf_top (input logic clk, input logic rst, `FWC_IN(i, logic [7:0]), `FWC_OUT(o, logic [7:0]));
    `FWC_CH_IN(i, logic [7:0])
    `FWC_CH_OUT(o, logic [7:0])
    rv_if #(.T(logic [7:0])) m (clk, rst);
    pair p0 (.clk, .rst, .i(i), .o(m));
    pair p1 (.clk, .rst, .i(m), .o(o));
endmodule
