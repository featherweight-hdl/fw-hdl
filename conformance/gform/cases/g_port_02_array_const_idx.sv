// fwc: id       G-PORT-02
// fwc: rule     G.8.2
// fwc: expect   accept
// fwc: desc     An interface-array port used with constant (literal) indexes only.
`include "fwc.svh"
(* fw_form = "g" *)
module arb2_g (input logic clk, input logic rst, rv_if.cons in [2], rv_if.prod o);
    logic last;
    always_ff @(posedge clk)
        if (rst) last <= 1'b0;
        else begin
            if (o.room && in[0].has && (last || !in[1].has)) begin : g0 o.load(in[0].item); in[0].pop(); last <= 1'b0; end
            if (o.room && in[1].has && (!last || !in[0].has)) begin : g1 o.load(in[1].item); in[1].pop(); last <= 1'b1; end
        end
endmodule

module conf_top (input logic clk, input logic rst, `FWC_IN(a, logic [7:0]), `FWC_IN(b, logic [7:0]), `FWC_OUT(o, logic [7:0]));
    rv_if #(.T(logic [7:0]), .PUT_TASK(0)) in [2] (clk, rst);
    assign in[0].valid = a_valid; assign in[0].data = a_data; assign a_ready = in[0].ready;
    assign in[1].valid = b_valid; assign in[1].data = b_data; assign b_ready = in[1].ready;
    `FWC_CH_OUT(o, logic [7:0])
    arb2_g u (.clk, .rst, .in, .o);
endmodule
