// fwc: id       G-SUB-01
// fwc: rule     S.7.1
// fwc: expect   accept
// fwc: desc     A package function taking and returning a packed struct, called in an action.
`include "fwc.svh"
package fn_pkg;
    typedef struct packed { logic [3:0] hi; logic [3:0] lo; } pr_t;
    function automatic pr_t swap(pr_t p);
        return '{hi: p.lo, lo: p.hi};
    endfunction
endpackage
(* fw_form = "g" *)
module fn_g (input logic clk, input logic rst, rv_if.cons i, rv_if.prod o);
    import fn_pkg::*;
    always_ff @(posedge clk)
        if (!rst && i.has && o.room) begin : mv o.load(swap(i.item)); i.pop(); end
endmodule

module conf_top (input logic clk,
                 input logic rst,
                 `FWC_IN(i, fn_pkg::pr_t),
                 `FWC_OUT(o, fn_pkg::pr_t));
    `FWC_CH_IN(i, fn_pkg::pr_t)
    `FWC_CH_OUT(o, fn_pkg::pr_t)
    fn_g u (.clk, .rst, .i, .o);
endmodule
