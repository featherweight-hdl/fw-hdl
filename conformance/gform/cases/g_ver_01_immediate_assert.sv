// fwc: id       G-VER-01
// fwc: rule     S.1.2 G.11
// fwc: expect   accept
// fwc: desc     A user property as an immediate assertion in a clocked block under `ifdef FORMAL; it holds and is checked by BMC.
`include "fwc.svh"
(* fw_form = "g" *)
module cnt_g (input logic clk, input logic rst, rv_if.cons i, rv_if.prod o);
    logic [3:0] n;
    always_ff @(posedge clk)
        if (rst) n <= '0;
        else begin
            if (i.has && o.room) begin : mv o.load(i.item); i.pop(); n <= (n == 4'd9) ? '0 : n + 4'd1; end
        end
`ifdef FORMAL
    always_ff @(posedge clk) if (!rst) a_n_range: assert (n <= 4'd9);
`endif
endmodule

module conf_top (input logic clk,
                 input logic rst,
                 `FWC_IN(i, logic [7:0]),
                 `FWC_OUT(o, logic [7:0]));
    `FWC_CH_IN(i, logic [7:0])
    `FWC_CH_OUT(o, logic [7:0])
    cnt_g u (.clk, .rst, .i, .o);
endmodule
