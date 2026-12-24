// fwc: id       G-PORT-07
// fwc: rule     G.8.3 CH.7
// fwc: expect   accept
// fwc: desc     rv_vec_if producer side: variable-index room[j] and load(j, d) from one owning module; lanes tied to pins.
`include "fwc.svh"
(* fw_form = "g" *)
module route_g #(int N = 3) (input logic clk, input logic rst, rv_if.cons in, rv_vec_if.prod o);
    logic [7:0] n_routed;
    always_ff @(posedge clk)
        if (rst) n_routed <= '0;
        else begin
            if (in.has) begin : route
                automatic int unsigned j = in.item[7:6] % N;
                if (o.room[j]) begin o.load(j, in.item); in.pop(); n_routed <= n_routed + 8'd1; end
            end
        end
endmodule

module conf_top (input logic clk, input logic rst, `FWC_IN(a, logic [7:0]),
                 output logic [2:0] ov, input logic [2:0] or_, output logic [2:0][7:0] od);
    `FWC_CH_IN(a, logic [7:0])
    rv_vec_if #(.T(logic [7:0]), .N(3), .PUT_TASK(1), .GET_TASK(0)) v (clk, rst);
    assign ov = v.valid; assign od = v.data; assign v.ready = or_;
    route_g #(.N(3)) u (.clk, .rst, .in(a), .o(v));
endmodule
