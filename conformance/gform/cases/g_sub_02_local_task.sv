// fwc: id       G-SUB-02
// fwc: rule     S.7.2
// fwc: expect   accept
// fwc: desc     A module-local task with no timing control, writing state with <= and calling load/pop.
`include "fwc.svh"
(* fw_form = "g" *)
module task_g (input logic clk, input logic rst, rv_if.cons i, rv_if.prod o);
    logic [7:0] n;
    task automatic fwd(input logic [7:0] v);
        o.load(v + n);
        i.pop();
        n <= n + 8'd1;
    endtask
    always_ff @(posedge clk)
        if (rst) n <= '0;
        else begin
            if (i.has && o.room) begin : mv fwd(i.item); end
        end
endmodule

module conf_top (input logic clk,
                 input logic rst,
                 `FWC_IN(i, logic [7:0]),
                 `FWC_OUT(o, logic [7:0]));
    `FWC_CH_IN(i, logic [7:0])
    `FWC_CH_OUT(o, logic [7:0])
    task_g u (.clk, .rst, .i, .o);
endmodule
