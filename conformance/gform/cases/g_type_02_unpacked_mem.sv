// fwc: id       G-TYPE-02
// fwc: rule     S.4.4 G.4.1
// fwc: expect   accept
// fwc: desc     An unpacked-array state variable (a small memory) written and read with variable indexes.
`include "fwc.svh"
package mem_pkg;
    typedef struct packed { logic wr; logic [1:0] a; logic [7:0] d; } req_t;
endpackage
(* fw_form = "g" *)
module mem_g (input logic clk, input logic rst, rv_if.cons i, rv_if.prod o);
    import mem_pkg::*;
    logic [7:0] mem [4];
    req_t r;
    assign r = i.item;
    always_ff @(posedge clk)
        if (!rst) begin
            if (i.has && r.wr) begin : wr mem[r.a] <= r.d; i.pop(); end
            if (i.has && !r.wr && o.room) begin : rd o.load(mem[r.a]); i.pop(); end
        end
endmodule

module conf_top (input logic clk,
                 input logic rst,
                 `FWC_IN(i, mem_pkg::req_t),
                 `FWC_OUT(o, logic [7:0]));
    `FWC_CH_IN(i, mem_pkg::req_t)
    `FWC_CH_OUT(o, logic [7:0])
    mem_g u (.clk, .rst, .i, .o);
endmodule
