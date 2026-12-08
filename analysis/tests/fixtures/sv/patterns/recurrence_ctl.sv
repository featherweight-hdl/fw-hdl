// recurrence through control vs data: `flg` is a status flag set and cleared under
// conditions that read it through two comb blocks (only the enables loop: no match);
// `tgl` reads itself through the same two blocks in the value it is assigned (a match).
module rec_flag(input clk, input rst, input rd, input x, output reg flag);
  wire clr, set_ok;
  assign clr = flag & rd;
  assign set_ok = clr | x;
  always @(posedge clk)
    if (rst) flag <= 1'b0;
    else if (set_ok) flag <= 1'b1;
    else if (rd) flag <= 1'b0;
endmodule

module rec_tgl(input clk, input rst, input rd, input x, output reg tgl);
  wire t, u;
  assign t = tgl & rd;
  assign u = t | x;
  always @(posedge clk)
    if (rst) tgl <= 1'b0;
    else tgl <= u;
endmodule

module rec_ctl(input clk, input rst, input rd, input x, output flag, output tgl);
  rec_flag flg(.clk(clk), .rst(rst), .rd(rd), .x(x), .flag(flag));
  rec_tgl tg(.clk(clk), .rst(rst), .rd(rd), .x(x), .tgl(tgl));
endmodule
