// fwc: id       P-SYN-01
// fwc: rule     P.1 P.10
// fwc: expect   reject
// fwc: by       tool
// fwc: defines  FW_RV_IF_P_API
// fwc: fails    synth timing control
// fwc: desc     A P-form module (blocking get/put). Not directly synthesizable: confirms P-form needs fw-hdl lowering.
`include "fwc.svh"
(* fw_form = "p" *)
module sum_p (input logic clk, input logic rst, rv_if.cons i, rv_if.prod o);
    always begin
        logic [7:0] x, s;
        i.get(x); s = x;
        i.get(x); s = s + x;
        o.put(s);
    end
endmodule

module conf_top (input logic clk,
                 input logic rst,
                 `FWC_IN(i, logic [7:0]),
                 `FWC_OUT(o, logic [7:0]));
    `FWC_CH_IN(i, logic [7:0])
    `FWC_CH_OUT(o, logic [7:0])
    sum_p u (.clk, .rst, .i, .o);
endmodule
