// fwc: id       N-RTL-01
// fwc: rule     N.3 R.2
// fwc: expect   accept
// fwc: desc     An RTL module (pin-level ready/valid) next to a G-form module, joined through an rv_if whose RTL side is pins.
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

module rtl_skid (input logic clk, input logic rst,
                 input logic iv, output logic ir, input logic [7:0] id,
                 output logic ov, input logic orr, output logic [7:0] od);
    logic full; logic [7:0] q;
    assign ir = !full || orr; assign ov = full; assign od = q;
    always_ff @(posedge clk)
        if (rst) full <= 1'b0;
        else if (iv && ir) begin q <= id; full <= 1'b1; end
        else if (orr) full <= 1'b0;
endmodule

module conf_top (input logic clk, input logic rst, `FWC_IN(i, logic [7:0]), `FWC_OUT(o, logic [7:0]));
        `FWC_CH_OUT(o, logic [7:0])
    rv_if #(.T(logic [7:0]), .PUT_TASK(0)) m (clk, rst);     // produced by RTL pins
    rtl_skid r (.clk, .rst, .iv(i_valid), .ir(i_ready), .id(i_data), .ov(m.valid), .orr(m.ready), .od(m.data));
    pass_g u (.clk, .rst, .i(m), .o(o));
endmodule
