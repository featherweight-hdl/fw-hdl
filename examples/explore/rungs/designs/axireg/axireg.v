// axireg: explorer harness around verilog-axi axi_register (alexforencich, MIT;
// RTL copied unchanged beside this file). Channels are tied to keep the space at 3^3 = 27 points: ADDR_REG_TYPE drives AW and AR, DATA_REG_TYPE drives W and R, B_REG_TYPE drives B (0 bypass, 1 simple buffer, 2 skid buffer).
// The five AXI channels are exposed as packed valid/ready buses so the
// testbench and the flow see few ports; the packing is wiring only.
//   AW/AR = {region4,qos4,prot3,cache4,lock1,burst2,size3,addr16,id4,len8} (49)
//   W = {strb4,data32,last1} (37)  B = {id4,resp2} (6)
//   R = {id4,resp2,data32,last1} (39)
`timescale 1ns / 1ps
module axireg #(
    parameter ADDR_REG_TYPE = 1,
    parameter DATA_REG_TYPE = 2,
    parameter B_REG_TYPE = 1
) (
    input  wire clk, input wire rst,
    input  wire [48:0] s_aw, input wire s_aw_valid, output wire s_aw_ready,
    input  wire [36:0] s_w,  input wire s_w_valid,  output wire s_w_ready,
    output wire [5:0]  s_b,  output wire s_b_valid, input wire s_b_ready,
    input  wire [48:0] s_ar, input wire s_ar_valid, output wire s_ar_ready,
    output wire [38:0] s_r,  output wire s_r_valid, input wire s_r_ready,
    output wire [48:0] m_aw, output wire m_aw_valid, input wire m_aw_ready,
    output wire [36:0] m_w,  output wire m_w_valid,  input wire m_w_ready,
    input  wire [5:0]  m_b,  input wire m_b_valid, output wire m_b_ready,
    output wire [48:0] m_ar, output wire m_ar_valid, input wire m_ar_ready,
    input  wire [38:0] m_r,  input wire m_r_valid, output wire m_r_ready
);
    wire [3:0] m_awregion, m_awqos, m_awcache, m_awid, m_arregion, m_arqos, m_arcache, m_arid, m_wstrb, s_bid, s_rid;
    wire [2:0] m_awprot, m_awsize, m_arprot, m_arsize;
    wire [1:0] m_awburst, m_arburst, s_bresp, s_rresp;
    wire m_awlock, m_arlock, m_wlast, s_rlast;
    wire [15:0] m_awaddr, m_araddr;
    wire [7:0] m_awlen, m_arlen;
    wire [31:0] m_wdata, s_rdata;
    assign m_aw = {m_awregion,m_awqos,m_awprot,m_awcache,m_awlock,m_awburst,m_awsize,m_awaddr,m_awid,m_awlen};
    assign m_ar = {m_arregion,m_arqos,m_arprot,m_arcache,m_arlock,m_arburst,m_arsize,m_araddr,m_arid,m_arlen};
    assign m_w = {m_wstrb,m_wdata,m_wlast};
    assign s_b = {s_bid,s_bresp};
    assign s_r = {s_rid,s_rresp,s_rdata,s_rlast};
    axi_register #(
        .DATA_WIDTH(32), .ADDR_WIDTH(16), .ID_WIDTH(4),
        .AW_REG_TYPE(ADDR_REG_TYPE),
        .AR_REG_TYPE(ADDR_REG_TYPE),
        .W_REG_TYPE(DATA_REG_TYPE),
        .R_REG_TYPE(DATA_REG_TYPE),
        .B_REG_TYPE(B_REG_TYPE)
    ) u (
        .clk(clk), .rst(rst),
        .s_axi_awid(s_aw[11:8]), .s_axi_awaddr(s_aw[27:12]), .s_axi_awlen(s_aw[7:0]),
        .s_axi_awsize(s_aw[30:28]), .s_axi_awburst(s_aw[32:31]), .s_axi_awlock(s_aw[33]),
        .s_axi_awcache(s_aw[37:34]), .s_axi_awprot(s_aw[40:38]), .s_axi_awqos(s_aw[44:41]),
        .s_axi_awregion(s_aw[48:45]), .s_axi_awuser(1'b0), .s_axi_awvalid(s_aw_valid), .s_axi_awready(s_aw_ready),
        .s_axi_wdata(s_w[32:1]), .s_axi_wstrb(s_w[36:33]), .s_axi_wlast(s_w[0]), .s_axi_wuser(1'b0),
        .s_axi_wvalid(s_w_valid), .s_axi_wready(s_w_ready),
        .s_axi_bid(s_bid), .s_axi_bresp(s_bresp), .s_axi_buser(), .s_axi_bvalid(s_b_valid), .s_axi_bready(s_b_ready),
        .s_axi_arid(s_ar[11:8]), .s_axi_araddr(s_ar[27:12]), .s_axi_arlen(s_ar[7:0]),
        .s_axi_arsize(s_ar[30:28]), .s_axi_arburst(s_ar[32:31]), .s_axi_arlock(s_ar[33]),
        .s_axi_arcache(s_ar[37:34]), .s_axi_arprot(s_ar[40:38]), .s_axi_arqos(s_ar[44:41]),
        .s_axi_arregion(s_ar[48:45]), .s_axi_aruser(1'b0), .s_axi_arvalid(s_ar_valid), .s_axi_arready(s_ar_ready),
        .s_axi_rid(s_rid), .s_axi_rdata(s_rdata), .s_axi_rresp(s_rresp), .s_axi_rlast(s_rlast), .s_axi_ruser(),
        .s_axi_rvalid(s_r_valid), .s_axi_rready(s_r_ready),
        .m_axi_awid(m_awid), .m_axi_awaddr(m_awaddr), .m_axi_awlen(m_awlen), .m_axi_awsize(m_awsize),
        .m_axi_awburst(m_awburst), .m_axi_awlock(m_awlock), .m_axi_awcache(m_awcache), .m_axi_awprot(m_awprot),
        .m_axi_awqos(m_awqos), .m_axi_awregion(m_awregion), .m_axi_awuser(), .m_axi_awvalid(m_aw_valid), .m_axi_awready(m_aw_ready),
        .m_axi_wdata(m_wdata), .m_axi_wstrb(m_wstrb), .m_axi_wlast(m_wlast), .m_axi_wuser(),
        .m_axi_wvalid(m_w_valid), .m_axi_wready(m_w_ready),
        .m_axi_bid(m_b[5:2]), .m_axi_bresp(m_b[1:0]), .m_axi_buser(1'b0), .m_axi_bvalid(m_b_valid), .m_axi_bready(m_b_ready),
        .m_axi_arid(m_arid), .m_axi_araddr(m_araddr), .m_axi_arlen(m_arlen), .m_axi_arsize(m_arsize),
        .m_axi_arburst(m_arburst), .m_axi_arlock(m_arlock), .m_axi_arcache(m_arcache), .m_axi_arprot(m_arprot),
        .m_axi_arqos(m_arqos), .m_axi_arregion(m_arregion), .m_axi_aruser(), .m_axi_arvalid(m_ar_valid), .m_axi_arready(m_ar_ready),
        .m_axi_rid(m_r[38:35]), .m_axi_rdata(m_r[32:1]), .m_axi_rresp(m_r[34:33]), .m_axi_rlast(m_r[0]), .m_axi_ruser(1'b0),
        .m_axi_rvalid(m_r_valid), .m_axi_rready(m_r_ready)
    );
endmodule
