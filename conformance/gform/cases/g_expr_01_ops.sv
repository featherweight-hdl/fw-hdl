// fwc: id       G-EXPR-01
// fwc: rule     S.5
// fwc: expect   accept
// fwc: desc     inside, replication, concatenation, reductions, ?:, signed compare, $clog2, non-power-of-two / and %.
`include "fwc.svh"
(* fw_form = "g" *)
module ops_g #(int unsigned K = 3) (input logic clk, input logic rst, rv_if.cons i, rv_if.prod o);
    localparam int unsigned W = $clog2(K + 1);
    always_ff @(posedge clk)
        if (!rst && i.has && o.room) begin : mv
            logic [7:0] y;
            y = (i.item inside {8'd1, [8'd10:8'd20]}) ? {2{i.item[3:0]}} : {^i.item, |i.item, &i.item, 5'(i.item / K)};
            if ($signed(i.item) < 0) y = y ^ 8'(i.item % 8'd5);
            o.load(y + 8'(W));
            i.pop();
        end
endmodule

module conf_top (input logic clk,
                 input logic rst,
                 `FWC_IN(i, logic [7:0]),
                 `FWC_OUT(o, logic [7:0]));
    `FWC_CH_IN(i, logic [7:0])
    `FWC_CH_OUT(o, logic [7:0])
    ops_g u (.clk, .rst, .i, .o);
endmodule
