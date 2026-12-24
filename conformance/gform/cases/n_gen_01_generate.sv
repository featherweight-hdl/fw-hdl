// fwc: id       N-GEN-01
// fwc: rule     N.4 N.5
// fwc: expect   accept
// fwc: desc     A structural module with a generate loop of G-form instances over channel instance arrays (a pipeline of N stages).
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

module conf_top (input logic clk, input logic rst, `FWC_IN(i, logic [7:0]), `FWC_OUT(o, logic [7:0]));
    localparam int N = 3;
    `FWC_CH_IN(i, logic [7:0])
    `FWC_CH_OUT(o, logic [7:0])
    rv_if #(.T(logic [7:0])) c [N-1] (clk, rst);
    for (genvar g = 0; g < N; g++) begin : st
        if (g == 0)          begin : f pass_g u (.clk, .rst, .i(i),      .o(c[g])); end
        else if (g == N - 1) begin : l pass_g u (.clk, .rst, .i(c[g-1]), .o(o));    end
        else                 begin : m pass_g u (.clk, .rst, .i(c[g-1]), .o(c[g])); end
    end
endmodule
