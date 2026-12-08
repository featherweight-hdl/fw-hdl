// Buffer stages in the two-process style of verilog-axi (axi_register_*, axil_register_*):
// `x_next` in `always @*`, `x_reg <= x_next` in the clocked block, sync reset written first
// (`if (rst) ... else ...` then the datapath) or last, registered ready from a net
// declaration initializer.

// reset written last; hold in the clocked block; comb ready
module tp_reset_last(input clk, input rst, input s_valid, output s_ready, input [31:0] s_data,
                     output m_valid, input m_ready, output [31:0] m_data);
  reg v; reg [31:0] d;
  assign m_valid = v; assign m_data = d; assign s_ready = !v || m_ready;
  always @(posedge clk) begin
    if (s_ready) v <= s_valid;
    if (rst) v <= 1'b0;
  end
  always @(posedge clk) if (s_ready) d <= s_data;
endmodule

// two-process: the hold is `v_next = v_reg` in the comb block; comb ready
module tp_next(input clk, input rst, input s_valid, output s_ready, input [31:0] s_data,
               output m_valid, input m_ready, output [31:0] m_data);
  reg v_reg, v_next, store; reg [31:0] d_reg;
  assign m_valid = v_reg; assign m_data = d_reg; assign s_ready = !v_reg || m_ready;
  always @* begin
    v_next = v_reg; store = 1'b0;
    if (s_ready) begin v_next = s_valid; store = 1'b1; end
  end
  always @(posedge clk) begin
    v_reg <= v_next;
    if (store) d_reg <= s_data;
    if (rst) v_reg <= 1'b0;
  end
endmodule

// verilog-axi "simple buffer": half rate, ready registered from `wire early = !valid_next`
// (so ready_reg == !valid_reg), data loaded only when empty
module tp_simple(input clk, input rst, input s_valid, output s_ready, input [15:0] s_data,
                 output m_valid, input m_ready, output [15:0] m_data);
  reg s_ready_reg, m_valid_reg, m_valid_next, store; reg [15:0] m_data_reg;
  assign s_ready = s_ready_reg; assign m_valid = m_valid_reg; assign m_data = m_data_reg;
  wire s_ready_early = !m_valid_next;
  always @* begin
    m_valid_next = m_valid_reg; store = 1'b0;
    if (s_ready_reg) begin m_valid_next = s_valid; store = 1'b1; end
    else if (m_ready) m_valid_next = 1'b0;
  end
  always @(posedge clk) begin
    if (rst) begin s_ready_reg <= 1'b0; m_valid_reg <= 1'b0; end
    else begin s_ready_reg <= s_ready_early; m_valid_reg <= m_valid_next; end
    if (store) m_data_reg <= s_data;
  end
endmodule

// verilog-axi skid buffer: registered ready, temp register, reset written last
module tp_skid(input clk, input rst, input s_valid, output s_ready, input [15:0] s_data,
               output m_valid, input m_ready, output [15:0] m_data);
  reg s_ready_reg, m_valid_reg, m_valid_next, t_valid_reg, t_valid_next;
  reg in_to_out, in_to_temp, temp_to_out;
  reg [15:0] m_data_reg, t_data_reg;
  assign s_ready = s_ready_reg; assign m_valid = m_valid_reg; assign m_data = m_data_reg;
  wire s_ready_early = m_ready || (!t_valid_reg && (!m_valid_reg || !s_valid));
  always @* begin
    m_valid_next = m_valid_reg; t_valid_next = t_valid_reg;
    in_to_out = 1'b0; in_to_temp = 1'b0; temp_to_out = 1'b0;
    if (s_ready_reg) begin
      if (m_ready || !m_valid_reg) begin m_valid_next = s_valid; in_to_out = 1'b1; end
      else begin t_valid_next = s_valid; in_to_temp = 1'b1; end
    end else if (m_ready) begin
      m_valid_next = t_valid_reg; t_valid_next = 1'b0; temp_to_out = 1'b1;
    end
  end
  always @(posedge clk) begin
    s_ready_reg <= s_ready_early;
    m_valid_reg <= m_valid_next;
    t_valid_reg <= t_valid_next;
    if (in_to_out) m_data_reg <= s_data;
    else if (temp_to_out) m_data_reg <= t_data_reg;
    if (in_to_temp) t_data_reg <= s_data;
    if (rst) begin s_ready_reg <= 1'b0; m_valid_reg <= 1'b0; t_valid_reg <= 1'b0; end
  end
endmodule

// two simple buffers in one module (as in axil_register_wr): each stage pairs with its own
// registered ready, not the other channel's
module tp_two(input clk, input rst,
              input a_valid, output a_ready, input [15:0] a_data,
              output x_valid, input x_ready, output [15:0] x_data,
              input b_valid, output b_ready, input [7:0] b_data,
              output y_valid, input y_ready, output [7:0] y_data);
  reg a_ready_reg, x_valid_reg, x_valid_next, a_store; reg [15:0] x_data_reg;
  reg b_ready_reg, y_valid_reg, y_valid_next, b_store; reg [7:0] y_data_reg;
  assign a_ready = a_ready_reg; assign x_valid = x_valid_reg; assign x_data = x_data_reg;
  assign b_ready = b_ready_reg; assign y_valid = y_valid_reg; assign y_data = y_data_reg;
  wire a_ready_early = !x_valid_next;
  wire b_ready_early = !y_valid_next;
  always @* begin
    x_valid_next = x_valid_reg; a_store = 1'b0;
    if (a_ready_reg) begin x_valid_next = a_valid; a_store = 1'b1; end
    else if (x_ready) x_valid_next = 1'b0;
  end
  always @(posedge clk) begin
    if (rst) begin a_ready_reg <= 1'b0; x_valid_reg <= 1'b0; end
    else begin a_ready_reg <= a_ready_early; x_valid_reg <= x_valid_next; end
    if (a_store) x_data_reg <= a_data;
  end
  always @* begin
    y_valid_next = y_valid_reg; b_store = 1'b0;
    if (b_ready_reg) begin y_valid_next = b_valid; b_store = 1'b1; end
    else if (y_ready) y_valid_next = 1'b0;
  end
  always @(posedge clk) begin
    if (rst) begin b_ready_reg <= 1'b0; y_valid_reg <= 1'b0; end
    else begin b_ready_reg <= b_ready_early; y_valid_reg <= y_valid_next; end
    if (b_store) y_data_reg <= b_data;
  end
endmodule

// negatives: two-process stage that does not hold (loads every cycle), a hold whose last
// statement clears on a signal that is not a reset (`clr`, unknown: not held), and
// tp_payload_bit below
module tp_noload(input clk, input rst, input s_valid, output s_ready, input [31:0] s_data,
                 output m_valid, input m_ready, output [31:0] m_data);
  reg v_reg, v_next; reg [31:0] d_reg;
  assign m_valid = v_reg; assign m_data = d_reg; assign s_ready = m_ready;
  always @* v_next = s_valid;
  always @(posedge clk) begin
    v_reg <= v_next;
    d_reg <= s_data;
    if (rst) v_reg <= 1'b0;
  end
endmodule

module tp_clr_last(input clk, input clr, input s_valid, output s_ready, input [31:0] s_data,
                   output m_valid, input m_ready, output [31:0] m_data);
  reg v; reg [31:0] d;
  assign m_valid = v; assign m_data = d; assign s_ready = !v || m_ready;
  always @(posedge clk) begin
    if (s_ready) v <= s_valid;
    if (clr) v <= 1'b0;
  end
  always @(posedge clk) if (s_ready) d <= s_data;
endmodule

module tp_top(input clk, input rst,
              input c0_v, output c0_r, input [31:0] c0_d, output o0_v, input o0_r, output [31:0] o0_d,
              input c1_v, output c1_r, input [31:0] c1_d, output o1_v, input o1_r, output [31:0] o1_d,
              input c2_v, output c2_r, input [15:0] c2_d, output o2_v, input o2_r, output [15:0] o2_d,
              input c3_v, output c3_r, input [15:0] c3_d, output o3_v, input o3_r, output [15:0] o3_d,
              input c4_v, output c4_r, input [15:0] c4_d, output o4_v, input o4_r, output [15:0] o4_d,
              input c5_v, output c5_r, input [7:0] c5_d, output o5_v, input o5_r, output [7:0] o5_d);
  tp_reset_last ul(.clk(clk), .rst(rst), .s_valid(c0_v), .s_ready(c0_r), .s_data(c0_d),
                   .m_valid(o0_v), .m_ready(o0_r), .m_data(o0_d));
  tp_next un(.clk(clk), .rst(rst), .s_valid(c1_v), .s_ready(c1_r), .s_data(c1_d),
             .m_valid(o1_v), .m_ready(o1_r), .m_data(o1_d));
  tp_simple ub(.clk(clk), .rst(rst), .s_valid(c2_v), .s_ready(c2_r), .s_data(c2_d),
               .m_valid(o2_v), .m_ready(o2_r), .m_data(o2_d));
  tp_skid us(.clk(clk), .rst(rst), .s_valid(c3_v), .s_ready(c3_r), .s_data(c3_d),
             .m_valid(o3_v), .m_ready(o3_r), .m_data(o3_d));
  tp_two u2(.clk(clk), .rst(rst), .a_valid(c4_v), .a_ready(c4_r), .a_data(c4_d),
            .x_valid(o4_v), .x_ready(o4_r), .x_data(o4_d),
            .b_valid(c5_v), .b_ready(c5_r), .b_data(c5_d),
            .y_valid(o5_v), .y_ready(o5_r), .y_data(o5_d));
endmodule

// burst command generator (axi_ram_rd_if shape): one command accepted, then `len` beats out.
// `cmd_valid` decodes two registers, so no stage ends on it; `lock` is a 1-bit payload
// field loaded on the input handshake and passes the structural checks as a "valid" with
// `s_valid` as its "ready" (rejected by name: a valid is not a ready)
module tp_payload_bit(input clk, input rst,
                      input s_valid, output s_ready, input s_lock, input [3:0] s_cache, input [7:0] s_len, input [15:0] s_addr,
                      output cmd_valid, input cmd_ready, output cmd_lock, output [3:0] cmd_cache, output [15:0] cmd_addr);
  reg busy_reg, busy_next, s_ready_reg, s_ready_next, lock_reg, lock_next;
  reg [7:0] cnt_reg, cnt_next; reg [3:0] cache_reg, cache_next; reg [15:0] addr_reg, addr_next;
  assign s_ready = s_ready_reg; assign cmd_valid = busy_reg && !cnt_reg[7]; assign cmd_lock = lock_reg;
  assign cmd_addr = addr_reg; assign cmd_cache = cache_reg;
  always @* begin
    busy_next = busy_reg; s_ready_next = 1'b0; lock_next = lock_reg;
    cnt_next = cnt_reg; addr_next = addr_reg; cache_next = cache_reg;
    if (!busy_reg) begin
      s_ready_next = !(s_ready_reg && s_valid);
      if (s_ready_reg && s_valid) begin
        lock_next = s_lock; cache_next = s_cache; addr_next = s_addr; cnt_next = s_len; busy_next = 1'b1;
      end
    end else if (cmd_ready) begin
      addr_next = addr_reg + 16'd1; cnt_next = cnt_reg - 8'd1;
      if (cnt_reg == 8'd0) begin busy_next = 1'b0; s_ready_next = 1'b1; end
    end
  end
  always @(posedge clk) begin
    busy_reg <= busy_next; s_ready_reg <= s_ready_next; lock_reg <= lock_next;
    cnt_reg <= cnt_next; cache_reg <= cache_next; addr_reg <= addr_next;
    if (rst) begin busy_reg <= 1'b0; s_ready_reg <= 1'b0; end
  end
endmodule

module tp_neg_top(input clk, input rst, input clr,
                  input c0_v, output c0_r, input [31:0] c0_d, output o0_v, input o0_r, output [31:0] o0_d,
                  input c1_v, output c1_r, input [31:0] c1_d, output o1_v, input o1_r, output [31:0] o1_d,
                  input c2_v, output c2_r, input c2_lock, input [3:0] c2_cache, input [7:0] c2_len,
                  input [15:0] c2_addr, output o2_v, input o2_r, output o2_lock,
                  output [3:0] o2_cache, output [15:0] o2_addr);
  tp_noload un(.clk(clk), .rst(rst), .s_valid(c0_v), .s_ready(c0_r), .s_data(c0_d),
               .m_valid(o0_v), .m_ready(o0_r), .m_data(o0_d));
  tp_clr_last uc(.clk(clk), .clr(clr), .s_valid(c1_v), .s_ready(c1_r), .s_data(c1_d),
                 .m_valid(o1_v), .m_ready(o1_r), .m_data(o1_d));
  tp_payload_bit up(.clk(clk), .rst(rst), .s_valid(c2_v), .s_ready(c2_r), .s_lock(c2_lock),
                    .s_cache(c2_cache), .s_len(c2_len), .s_addr(c2_addr), .cmd_valid(o2_v),
                    .cmd_ready(o2_r), .cmd_lock(o2_lock), .cmd_cache(o2_cache),
                    .cmd_addr(o2_addr));
endmodule
