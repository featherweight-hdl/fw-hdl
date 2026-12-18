// 15.4 consumer: sums items (with a rotate-xor mix) and reports sum and count on last.
module cons (
    input logic clk,
    input logic rst,
    rv_if.cons  i,     // itm_t
    rv_if.prod  res    // res_t
);
    import pc2_types_pkg::*;
    bit [31:0] acc;
    bit [7:0]  cnt;
    always_ff @(posedge clk)
        if (rst) begin acc <= 32'd0; cnt <= 8'd0; end
        else if (i.has && (!i.item.last || res.room)) begin : take
            bit [31:0] a;
            a = acc + (i.item.v ^ {acc[26:0], acc[31:27]});
            if (i.item.last) begin
                res.load('{sum: a, cnt: cnt + 8'd1});
                acc <= 32'd0; cnt <= 8'd0;
            end else begin
                acc <= a; cnt <= cnt + 8'd1;
            end
            i.pop();
        end
endmodule
