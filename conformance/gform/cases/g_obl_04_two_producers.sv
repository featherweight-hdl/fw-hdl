// fwc: id       G-OBL-04
// fwc: rule     N.2 G.6.4
// fwc: expect   reject
// fwc: by       tool
// fwc: fails    synth
// fwc: desc     Two modules both load one rv_if (two producers on a channel): the channel's buffer state has two drivers.
`include "fwc.svh"
(* fw_form = "g" *)
module src_g (input logic clk, input logic rst, rv_if.cons i, rv_if.prod o);
    always_ff @(posedge clk)
        if (rst) begin
        end else begin
            if (i.has && o.room) begin : mv
                o.load(i.item);
                i.pop();
            end
        end
endmodule

module conf_top (input logic clk, input logic rst, `FWC_IN(a, logic [7:0]), `FWC_IN(b, logic [7:0]), `FWC_OUT(o, logic [7:0]));
    `FWC_CH_IN(a, logic [7:0])
    `FWC_CH_IN(b, logic [7:0])
    `FWC_CH_OUT(o, logic [7:0])
    src_g ua (.clk, .rst, .i(a), .o(o));
    src_g ub (.clk, .rst, .i(b), .o(o));
endmodule
