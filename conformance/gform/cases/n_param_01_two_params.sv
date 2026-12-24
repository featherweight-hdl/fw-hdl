// fwc: id       N-PARAM-01
// fwc: rule     N.6
// fwc: expect   accept
// fwc: desc     Two instances of one G-form module with different parameter values.
`include "fwc.svh"
(* fw_form = "g" *)
module add_g #(logic [7:0] K = 8'd1) (input logic clk, input logic rst, rv_if.cons i, rv_if.prod o);
    always_ff @(posedge clk)
        if (!rst && i.has && o.room) begin : mv o.load(i.item + K); i.pop(); end
endmodule

module conf_top (input logic clk, input logic rst, `FWC_IN(i, logic [7:0]), `FWC_OUT(o, logic [7:0]));
    `FWC_CH_IN(i, logic [7:0])
    `FWC_CH_OUT(o, logic [7:0])
    rv_if #(.T(logic [7:0])) m (clk, rst);
    add_g #(.K(8'd1))  u0 (.clk, .rst, .i(i), .o(m));
    add_g #(.K(8'd16)) u1 (.clk, .rst, .i(m), .o(o));
`ifdef FORMAL
    // end-to-end: once something comes out, it is in+17 of something that went in (checked loosely: low nibble +1)
`endif
endmodule
