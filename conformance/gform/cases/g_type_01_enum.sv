// fwc: id       G-TYPE-01
// fwc: rule     S.4.3 G.7.1
// fwc: expect   accept
// fwc: desc     An enum-typed state variable and enum constants in guards.
`include "fwc.svh"
package enum_pkg;
    typedef enum logic [1:0] {IDLE, ACC, SEND} st_e;
endpackage
(* fw_form = "g" *)
module enum_g (input logic clk, input logic rst, rv_if.cons i, rv_if.prod o);
    import enum_pkg::*;
    st_e st;
    logic [7:0] acc;
    always_ff @(posedge clk)
        if (rst) begin st <= IDLE; acc <= '0; end
        else begin
            if (st == IDLE && i.has) begin : first acc <= i.item; i.pop(); st <= ACC; end
            if (st == ACC && i.has)  begin : second acc <= acc + i.item; i.pop(); st <= SEND; end
            if (st == SEND && o.room) begin : send o.load(acc); st <= IDLE; end
        end
endmodule

module conf_top (input logic clk,
                 input logic rst,
                 `FWC_IN(i, logic [7:0]),
                 `FWC_OUT(o, logic [7:0]));
    `FWC_CH_IN(i, logic [7:0])
    `FWC_CH_OUT(o, logic [7:0])
    enum_g u (.clk, .rst, .i, .o);
endmodule
