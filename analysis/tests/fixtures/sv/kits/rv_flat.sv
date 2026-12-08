// K2: a flat module with two valid/ready channels, one valid-only output and a
// ready without a valid (partial matches), and a plain wide port.
module rv_flat (
    input  logic        clk,
    input  logic        rst,
    input  logic [31:0] s_desc_addr,
    input  logic [7:0]  s_desc_len,
    input  logic        s_desc_valid,
    output logic        s_desc_ready,
    output logic [15:0] m_data_tdata,
    output logic        m_data_tvalid,
    input  logic        m_data_tready,
    output logic [3:0]  m_status_tag,
    output logic        m_status_valid,
    input  logic        x_ready,
    input  logic [7:0]  cfg
);
    logic [39:0] q; logic full;
    always_ff @(posedge clk) begin
        if (rst) begin full <= 1'b0; m_status_valid <= 1'b0; end
        else begin
            m_status_valid <= 1'b0;
            if (s_desc_valid && s_desc_ready) begin q <= {s_desc_len, s_desc_addr}; full <= 1'b1; end
            else if (m_data_tvalid && m_data_tready) begin full <= 1'b0; m_status_valid <= 1'b1; end
        end
    end
    assign s_desc_ready  = !full;
    assign m_data_tvalid = full;
    assign m_data_tdata  = q[15:0] ^ {8'b0, cfg};
    assign m_status_tag  = q[35:32] & {4{x_ready}};
endmodule
