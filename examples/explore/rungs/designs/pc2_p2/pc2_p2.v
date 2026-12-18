module prod (
	clk,
	rst,
	cmd_valid,
	cmd_ready,
	cmd_data,
	o_valid,
	o_ready,
	o_data
);
	reg _sv2v_0;
	input wire clk;
	input wire rst;
	input wire cmd_valid;
	output reg cmd_ready;
	input wire [71:0] cmd_data;
	output reg o_valid;
	input wire o_ready;
	output reg [32:0] o_data;
	reg run__state;
	reg run_busy;
	reg [7:0] run_left;
	reg [31:0] run_v;
	reg [31:0] run_step;
	reg run_cmd_wp;
	reg run_cmd_rp;
	reg [71:0] run_cmd_m0;
	reg [1:0] run_o_wp;
	reg [1:0] run_o_rp;
	reg [32:0] run_o_m0;
	reg [32:0] run_o_m1;
	always @(posedge clk) begin : sv2v_autoblock_1
		reg [7:0] run_t0;
		reg run_t1;
		reg run_t2;
		reg run_t3;
		reg run_t4;
		reg run_t5;
		reg run_t6;
		reg run_t7;
		reg run_t8;
		reg [31:0] run_t9;
		reg [31:0] run_t10;
		reg run_t11;
		reg run_t12;
		if (rst) begin
			run__state <= 1'd0;
			run_busy <= 1'd0;
			run_left <= 8'd0;
			run_v <= 32'd0;
			run_step <= 32'd0;
			run_cmd_wp <= 1'd0;
			run_cmd_rp <= 1'd0;
			run_cmd_m0 <= 72'd0;
			run_o_wp <= 2'd0;
			run_o_rp <= 2'd0;
			run_o_m0 <= 33'd0;
			run_o_m1 <= 33'd0;
		end
		else begin
			run_t0 = (run__state ? run_left : 8'd0);
			run_t1 = run_t0 == 8'd1;
			run_t2 = ~(2'd2 == (run_o_rp ^ run_o_wp));
			run_t3 = ((run_busy & run_t2) & run__state) & run_o_wp[0];
			run_t4 = ~run_o_wp[0];
			run_t5 = (((run_busy & run_t2) & run__state) & run_t4) | run_t3;
			run_t6 = run_t4 & run_t5;
			run_t7 = ~run_busy & ~(run_cmd_wp == run_cmd_rp);
			run_t8 = (run_busy & run_t2) & run__state;
			run_t9 = (run__state ? run_v : 32'd0);
			run_t10 = (run__state ? run_step : 32'd0);
			run_t11 = ~(run_cmd_wp ^ run_cmd_rp);
			run_t12 = ~run_t8;
			run__state <= 1'd1;
			run_busy <= (run_t7 | run_busy) & ~(((run_o_wp[0] & run_t5) | run_t6) & run_t1);
			run_left <= (run_t8 ? run_t0 - 8'd1 : (run_t7 ? run_cmd_m0[71:64] : run_t0));
			run_v <= (run_t8 ? run_t9 + run_t10 : (run_t7 ? run_cmd_m0[63:32] : run_t9));
			run_step <= (run_t7 ? run_cmd_m0[31:0] : run_t10);
			run_cmd_wp <= (cmd_valid & ~run__state ? ~(~run__state & ~cmd_valid) : ((run_t11 & run__state) & cmd_valid ? run_cmd_wp + 1'd1 : run_cmd_wp));
			run_cmd_rp <= (run_t7 ? 1'd1 + run_cmd_rp : run_cmd_rp);
			run_cmd_m0 <= (run_t11 & cmd_valid ? cmd_data : run_cmd_m0);
			run_o_wp <= (run_t8 ? run_o_wp + 2'd1 : run_o_wp);
			run_o_rp <= (~(run_o_rp == run_o_wp) & o_ready ? run_o_rp + 2'd1 : run_o_rp);
			run_o_m0 <= {(((run_busy & run_t2) & run__state) & ~run_t3 ? run_t1 : run_o_m0[32]), (run_t3 | run_t12 ? run_o_m0[31:0] : run_t9)};
			run_o_m1 <= {(((run_busy & run_t2) & run__state) & ~run_t6 ? run_t1 : run_o_m1[32]), (run_t6 | run_t12 ? run_o_m1[31:0] : run_t9)};
		end
	end
	always @(*) begin
		if (_sv2v_0)
			;
		cmd_ready = ~(run_cmd_wp ^ run_cmd_rp);
		o_valid = ~(run_o_rp == run_o_wp);
		o_data = (run_o_rp[0] ? run_o_m1 : run_o_m0);
	end
	initial _sv2v_0 = 0;
endmodule
module cons (
	clk,
	rst,
	i_valid,
	i_ready,
	i_data,
	res_valid,
	res_ready,
	res_data
);
	reg _sv2v_0;
	input wire clk;
	input wire rst;
	input wire i_valid;
	output reg i_ready;
	input wire [32:0] i_data;
	output reg res_valid;
	input wire res_ready;
	output reg [39:0] res_data;
	reg run__state;
	reg [31:0] run_acc;
	reg [7:0] run_cnt;
	reg run_i_wp;
	reg run_i_rp;
	reg [32:0] run_i_m0;
	reg run_res_wp;
	reg run_res_rp;
	reg [39:0] run_res_m0;
	always @(posedge clk) begin : sv2v_autoblock_1
		reg [31:0] run_t0;
		reg [31:0] run_t1;
		reg run_t2;
		reg run_t3;
		reg run_t4;
		reg run_t5;
		reg run_t6;
		reg [7:0] run_t7;
		reg [7:0] run_t8;
		reg run_t9;
		reg run_t10;
		if (rst) begin
			run__state <= 1'd0;
			run_acc <= 32'd0;
			run_cnt <= 8'd0;
			run_i_wp <= 1'd0;
			run_i_rp <= 1'd0;
			run_i_m0 <= 33'd0;
			run_res_wp <= 1'd0;
			run_res_rp <= 1'd0;
			run_res_m0 <= 40'd0;
		end
		else begin
			run_t0 = (run__state ? run_acc : 32'd0);
			run_t1 = run_t0 + ({(run__state ? run_acc[26:0] : 27'd0), (run__state ? run_acc[31:27] : 5'd0)} ^ run_i_m0[31:0]);
			run_t2 = ~(run_i_wp == run_i_rp);
			run_t3 = ~run_i_m0[32];
			run_t4 = ~(run_res_wp ^ run_res_rp) | run_t3;
			run_t5 = (run_t4 & run_t3) & run_t2;
			run_t6 = run_t4 & run_t2;
			run_t7 = (run__state ? run_cnt : 8'd0);
			run_t8 = run_t7 + 8'd1;
			run_t9 = ~(run_i_wp ^ run_i_rp);
			run_t10 = ~run_t6 | run_t5;
			run__state <= 1'd1;
			run_acc <= (run_t6 ? (run_t5 ? run_t1 : 32'd0) : run_t0);
			run_cnt <= (run_t6 ? (run_t5 ? run_t8 : 8'd0) : run_t7);
			run_i_wp <= (~run__state & i_valid ? ~(~run__state & ~i_valid) : ((run__state & run_t9) & i_valid ? run_i_wp + 1'd1 : run_i_wp));
			run_i_rp <= (run_t6 ? 1'd1 + run_i_rp : run_i_rp);
			run_i_m0 <= (run_t9 & i_valid ? i_data : run_i_m0);
			run_res_wp <= ((run_t4 & run_t2) & ~run_t5 ? 1'd1 + run_res_wp : run_res_wp);
			run_res_rp <= ((run__state & res_ready) & ~(run_res_wp == run_res_rp) ? 1'd1 + run_res_rp : run_res_rp);
			run_res_m0 <= {(run_t10 ? run_res_m0[39:8] : run_t1), (run_t10 ? run_res_m0[7:0] : run_t8)};
		end
	end
	always @(*) begin
		if (_sv2v_0)
			;
		i_ready = ~(run_i_wp ^ run_i_rp);
		res_valid = ~(run_res_wp == run_res_rp);
		res_data = run_res_m0;
	end
	initial _sv2v_0 = 0;
endmodule
module pc2_p2 (
	clk,
	rst,
	p_cmd_valid,
	p_cmd_ready,
	p_cmd_data,
	c_res_valid,
	c_res_ready,
	c_res_data
);
	input wire clk;
	input wire rst;
	input wire p_cmd_valid;
	output wire p_cmd_ready;
	input wire [71:0] p_cmd_data;
	output wire c_res_valid;
	input wire c_res_ready;
	output wire [39:0] c_res_data;
	wire itm_valid;
	wire [32:0] itm_data;
	wire itm_ready;
	pc2_pins u(
		.clk(clk),
		.rst(rst),
		.p_cmd_valid(p_cmd_valid),
		.p_cmd_ready(p_cmd_ready),
		.p_cmd_data(p_cmd_data),
		.p_o_valid(itm_valid),
		.p_o_ready(itm_ready),
		.p_o_data(itm_data),
		.c_i_valid(itm_valid),
		.c_i_ready(itm_ready),
		.c_i_data(itm_data),
		.c_res_valid(c_res_valid),
		.c_res_ready(c_res_ready),
		.c_res_data(c_res_data)
	);
endmodule
module pc2_pins (
	clk,
	rst,
	p_cmd_valid,
	p_cmd_ready,
	p_cmd_data,
	p_o_valid,
	p_o_ready,
	p_o_data,
	c_i_valid,
	c_i_ready,
	c_i_data,
	c_res_valid,
	c_res_ready,
	c_res_data
);
	input wire clk;
	input wire rst;
	input wire p_cmd_valid;
	output wire p_cmd_ready;
	input wire [71:0] p_cmd_data;
	output wire p_o_valid;
	input wire p_o_ready;
	output wire [32:0] p_o_data;
	input wire c_i_valid;
	output wire c_i_ready;
	input wire [32:0] c_i_data;
	output wire c_res_valid;
	input wire c_res_ready;
	output wire [39:0] c_res_data;
	prod p(
		.clk(clk),
		.rst(rst),
		.cmd_valid(p_cmd_valid),
		.cmd_ready(p_cmd_ready),
		.cmd_data(p_cmd_data),
		.o_valid(p_o_valid),
		.o_ready(p_o_ready),
		.o_data(p_o_data)
	);
	cons c(
		.clk(clk),
		.rst(rst),
		.i_valid(c_i_valid),
		.i_ready(c_i_ready),
		.i_data(c_i_data),
		.res_valid(c_res_valid),
		.res_ready(c_res_ready),
		.res_data(c_res_data)
	);
endmodule
