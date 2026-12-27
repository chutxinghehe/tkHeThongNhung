`timescale 1ns/1ps
// One outstanding write/read. AW and W may arrive independently.
// Read result bank is frozen by CTRL.SNAPSHOT, so 64-bit SUM cannot tear.
module minmax_ip (
    input wire s_axi_aclk, input wire s_axi_aresetn,
    input wire [11:0] s_axi_awaddr, input wire [2:0] s_axi_awprot,
    input wire s_axi_awvalid, output wire s_axi_awready,
    input wire [31:0] s_axi_wdata, input wire [3:0] s_axi_wstrb,
    input wire s_axi_wvalid, output wire s_axi_wready,
    output reg [1:0] s_axi_bresp, output reg s_axi_bvalid, input wire s_axi_bready,
    input wire [11:0] s_axi_araddr, input wire [2:0] s_axi_arprot,
    input wire s_axi_arvalid, output wire s_axi_arready,
    output reg [31:0] s_axi_rdata, output reg [1:0] s_axi_rresp,
    output reg s_axi_rvalid, input wire s_axi_rready
);
    reg aw_pending, w_pending;
    reg [11:0] awaddr;
    reg [31:0] wdata;
    reg [3:0] wstrb;
    wire commit_write = aw_pending && w_pending && !s_axi_bvalid;
    wire clear = commit_write && awaddr == 6'h00 && wstrb[0] && wdata[0];
    wire snapshot = commit_write && awaddr == 6'h00 && wstrb[0] && wdata[1];
    wire sample = commit_write && awaddr == 6'h08 && wstrb == 4'hf;
    wire [31:0] live_min, live_max, live_count;
    wire [63:0] live_sum;
    wire live_valid, sum_ov, count_ov;
    wire [31:0] live_status = {29'b0,count_ov,sum_ov,live_valid};
    reg [31:0] snap_min, snap_max, snap_count, snap_status;
    reg [63:0] snap_sum;
    minmax_core core (
        .clk(s_axi_aclk), .resetn(s_axi_aresetn), .clear(clear),
        .sample_valid(sample), .sample_data(wdata),
        .min_value(live_min), .max_value(live_max), .sum_value(live_sum),
        .count_value(live_count), .valid(live_valid),
        .sum_overflow(sum_ov), .count_overflow(count_ov)
    );
    assign s_axi_awready = s_axi_aresetn && !aw_pending && !s_axi_bvalid;
    assign s_axi_wready = s_axi_aresetn && !w_pending && !s_axi_bvalid;
    assign s_axi_arready = s_axi_aresetn && !s_axi_rvalid;
    always @(posedge s_axi_aclk) begin
        if (!s_axi_aresetn) begin
            aw_pending <= 0; w_pending <= 0; awaddr <= 0; wdata <= 0; wstrb <= 0;
            s_axi_bvalid <= 0; s_axi_bresp <= 0;
            s_axi_rvalid <= 0; s_axi_rdata <= 0; s_axi_rresp <= 0;
            snap_min <= 0; snap_max <= 0; snap_sum <= 0; snap_count <= 0; snap_status <= 0;
        end else begin
            if (s_axi_awvalid && s_axi_awready) begin awaddr <= s_axi_awaddr; aw_pending <= 1; end
            if (s_axi_wvalid && s_axi_wready) begin wdata <= s_axi_wdata; wstrb <= s_axi_wstrb; w_pending <= 1; end
            if (s_axi_bvalid && s_axi_bready) s_axi_bvalid <= 0;
            if (commit_write) begin
                aw_pending <= 0; w_pending <= 0; s_axi_bvalid <= 1;
                if (awaddr == 6'h00 || (awaddr == 6'h08 && (wstrb == 0 || wstrb == 15)))
                    s_axi_bresp <= 2'b00;
                else s_axi_bresp <= 2'b10;
            end
            if (clear) begin
                snap_min <= 0; snap_max <= 0; snap_sum <= 0; snap_count <= 0; snap_status <= 0;
            end else if (snapshot) begin
                snap_min <= live_min; snap_max <= live_max; snap_sum <= live_sum;
                snap_count <= live_count; snap_status <= live_status;
            end
            if (s_axi_rvalid && s_axi_rready) s_axi_rvalid <= 0;
            if (s_axi_arvalid && s_axi_arready) begin
                s_axi_rvalid <= 1; s_axi_rresp <= 2'b00;
                case (s_axi_araddr)
                    6'h00: s_axi_rdata <= 0;
                    6'h04: s_axi_rdata <= live_status;
                    6'h10: s_axi_rdata <= snap_min;
                    6'h14: s_axi_rdata <= snap_max;
                    6'h18: s_axi_rdata <= snap_sum[31:0];
                    6'h1c: s_axi_rdata <= snap_sum[63:32];
                    6'h20: s_axi_rdata <= snap_count;
                    6'h24: s_axi_rdata <= snap_status;
                    6'h28: s_axi_rdata <= 32'h4d4d0100;
                    default: begin s_axi_rdata <= 0; s_axi_rresp <= 2'b10; end
                endcase
            end
        end
    end
endmodule
