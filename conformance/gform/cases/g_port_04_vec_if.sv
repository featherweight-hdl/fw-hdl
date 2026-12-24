// fwc: id       G-PORT-04
// fwc: rule     G.8.3 CH.7
// fwc: expect   accept
// fwc: desc     rv_vec_if consumer side: variable-index has/item and pop(i) from one owning module; lanes tied to pins.
`include "fwc.svh"
(* fw_form = "g" *)
module arbv_g #(int N = 3) (input logic clk, input logic rst, rv_vec_if.cons in, rv_if.prod o);
    logic [1:0] ptr;
    always_ff @(posedge clk)
        if (rst) ptr <= '0;
        else begin
            if (o.room && |in.has) begin : grant
                logic done; done = 1'b0;
                for (int k = 0; k < N; k++) begin
                    automatic int unsigned j = (ptr + k) % N;
                    if (!done && in.has[j]) begin o.load(in.item[j]); in.pop(j); ptr <= 2'((j + 1) % N); done = 1'b1; end
                end
            end
        end
endmodule

module conf_top (input logic clk, input logic rst,
                 input logic [2:0] iv, output logic [2:0] ir, input logic [2:0][7:0] id, `FWC_OUT(o, logic [7:0]));
    rv_vec_if #(.T(logic [7:0]), .N(3)) v (clk, rst);
    assign v.valid = iv; assign v.data = id; assign ir = v.ready;
    `FWC_CH_OUT(o, logic [7:0])
    arbv_g #(.N(3)) u (.clk, .rst, .in(v), .o);
endmodule
