// 15.4: drive 40 cmds with random valid/ready stalls, print every accepted result.
module tb;
  reg clk = 0, rst = 1; always #5 clk = ~clk;
  reg c_valid = 0; wire c_ready; reg [71:0] c_data; wire r_valid; reg r_ready = 0; wire [39:0] r_data;
  `DUT dut(.clk(clk), .rst(rst), .p_cmd_valid(c_valid), .p_cmd_ready(c_ready), .p_cmd_data(c_data),
           .c_res_valid(r_valid), .c_res_ready(r_ready), .c_res_data(r_data));
  integer sent = 0, got = 0, seed = 7, s2 = 11, cyc = 0;
  always @(posedge clk) if (!rst) begin
    cyc <= cyc + 1;
    if (r_valid && r_ready) begin $display("R %0d %h", got, r_data); got <= got + 1; end
    if (c_valid && c_ready) begin sent <= sent + 1; c_valid <= 0; end
    else if (!c_valid && sent < 40 && ($random(seed) & 1)) begin
      c_valid <= 1; c_data <= {8'd1 + ($random(seed) & 8'd7), $random(seed), $random(seed)}; end
    r_ready <= ($random(s2) % 3) != 0;
    if (got == 40 || cyc > 20000) begin $display("END got %0d cyc %0d", got, cyc); $finish; end
  end
  initial begin repeat (3) @(posedge clk); rst <= 0; end
endmodule
