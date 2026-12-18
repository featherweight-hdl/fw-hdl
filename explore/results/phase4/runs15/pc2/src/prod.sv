// 15.4 producer: a cmd (n, base, step) -> n items base + i*step, last on the n-th.
module prod (
    input logic clk,
    input logic rst,
    rv_if.cons  cmd,   // cmd_t
    rv_if.prod  o      // itm_t
);
    import pc2_types_pkg::*;
    bit        busy;
    bit [7:0]  left;
    bit [31:0] v;
    bit [31:0] step;
    always_ff @(posedge clk)
        if (rst) busy <= 1'b0;
        else begin
            if (!busy && cmd.has) begin : take
            busy <= 1'b1;
            left <= cmd.item.n;
            v    <= cmd.item.base;
            step <= cmd.item.step;
            cmd.pop();
            end
            if (busy && o.room) begin : emit
            o.load('{last: left == 8'd1, v: v});
            v    <= v + step;
            left <= left - 8'd1;
            if (left == 8'd1) busy <= 1'b0;
            end
        end
endmodule
