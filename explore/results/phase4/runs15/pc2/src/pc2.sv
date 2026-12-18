// 15.4 two-module design: prod -> one ready/valid channel -> cons; cmd and res are pins.
module pc2
    import pc2_types_pkg::*;
(
    input  logic clk,
    input  logic rst,
    input  logic c_valid,
    output logic c_ready,
    input  cmd_t c_data,
    output logic r_valid,
    input  logic r_ready,
    output res_t r_data
);
    rv_if #(.T(cmd_t), .PUT_TASK(0)) cmd (clk, rst);
    rv_if #(.T(itm_t))               itm (clk, rst);
    rv_if #(.T(res_t), .GET_TASK(0)) res (clk, rst);
    assign cmd.valid = c_valid; assign cmd.data = c_data; assign c_ready = cmd.ready;
    assign r_valid = res.valid; assign r_data = res.data; assign res.ready = r_ready;
    prod p (.clk(clk), .rst(rst), .cmd(cmd), .o(itm));
    cons c (.clk(clk), .rst(rst), .i(itm), .res(res));
endmodule
