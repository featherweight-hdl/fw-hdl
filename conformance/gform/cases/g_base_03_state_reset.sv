// fwc: id       G-BASE-03
// fwc: rule     G.3.1 G.5.2 G.5.4
// fwc: expect   accept
// fwc: desc     Reset branch, several actions firing in one cycle, an always-true action, a later action overriding an earlier write (last in text wins).
`include "fwc.svh"
(* fw_form = "g" *)
module acc_g (input logic clk, input logic rst, rv_if.cons i, rv_if.prod o);
    logic [7:0] acc;    // why: S
    logic       busy;   // why: S
    logic [7:0] ticks;  // why: S
    always_ff @(posedge clk)
        if (rst) begin
            acc <= '0; busy <= 1'b0; ticks <= '0;
        end else begin
            if (1'b1) begin : tick
                ticks <= ticks + 8'd1;
            end
            if (i.has && !busy) begin : take
                acc <= acc + i.item;
                i.pop();
                if (i.item == 8'hff) busy <= 1'b1;
            end
            if (busy && o.room) begin : emit
                o.load(acc);
                busy <= 1'b0;   // also written by take in the same cycle only if take's guard held: exclusive (!busy)
                acc <= '0;
            end
            if (ticks == 8'hff) begin : wrap    // overrides tick's write in the same cycle: last in text wins
                ticks <= '0;
            end
        end
endmodule

module conf_top (input logic clk,
                 input logic rst,
                 `FWC_IN(i, logic [7:0]),
                 `FWC_OUT(o, logic [7:0]));
    `FWC_CH_IN(i, logic [7:0])
    `FWC_CH_OUT(o, logic [7:0])
    acc_g u (.clk, .rst, .i, .o);
endmodule
