// fwc: id       G-PROC-03
// fwc: rule     G.4.2
// fwc: expect   reject
// fwc: by       rule
// fwc: desc     An initial block / declaration initializer giving state a power-up value.
// fwc: note     synthesis accepts it as an FPGA init value; G-form state gets its value from reset only
`include "fwc.svh"
(* fw_form = "g" *)
module bad_g (input logic clk, input logic rst, rv_if.cons i, rv_if.prod o);
    logic [7:0] n = 8'd5;
    always_ff @(posedge clk)
        if (!rst && i.has && o.room) begin : mv o.load(i.item + n); i.pop(); n <= n + 8'd1; end
endmodule

module conf_top (input logic clk,
                 input logic rst,
                 `FWC_IN(i, logic [7:0]),
                 `FWC_OUT(o, logic [7:0]));
    `FWC_CH_IN(i, logic [7:0])
    `FWC_CH_OUT(o, logic [7:0])
    bad_g u (.clk, .rst, .i, .o);
endmodule
