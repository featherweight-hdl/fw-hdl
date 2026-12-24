// fwc: id       G-PORT-05
// fwc: rule     G.8.4
// fwc: expect   reject
// fwc: by       tool
// fwc: fails    synth
// fwc: desc     A virtual-interface array aliasing an interface-array port, indexed by a variable. Legal SV (simulates); not synthesizable. P-form candidate only.
`include "fwc.svh"
(* fw_form = "g" *)
module arbv_g #(int N = 2) (input logic clk, input logic rst, rv_if.cons in [N], rv_if.prod o);
    virtual rv_if #(.T(logic [7:0]), .PUT_TASK(0)).cons vin [N] = in;
    always_ff @(posedge clk)
        if (!rst && o.room) begin : grant
            logic done; done = 1'b0;
            for (int k = 0; k < N; k++)
                if (!done && vin[k].has) begin o.load(vin[k].item); vin[k].pop(); done = 1'b1; end
        end
endmodule

module conf_top (input logic clk, input logic rst, `FWC_IN(a, logic [7:0]), `FWC_IN(b, logic [7:0]), `FWC_OUT(o, logic [7:0]));
    rv_if #(.T(logic [7:0]), .PUT_TASK(0)) in [2] (clk, rst);
    assign in[0].valid = a_valid; assign in[0].data = a_data; assign a_ready = in[0].ready;
    assign in[1].valid = b_valid; assign in[1].data = b_data; assign b_ready = in[1].ready;
    `FWC_CH_OUT(o, logic [7:0])
    arbv_g u (.clk, .rst, .in, .o);
endmodule
