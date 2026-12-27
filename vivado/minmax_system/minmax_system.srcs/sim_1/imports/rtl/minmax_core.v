`timescale 1ns/1ps
// Unsigned streaming statistics. Overflow wraps modulo width, flags are sticky.
module minmax_core #(
    parameter DATA_WIDTH = 32,
    parameter SUM_WIDTH = 64,
    parameter COUNT_WIDTH = 32
)(
    input wire clk, input wire resetn, input wire clear,
    input wire sample_valid, input wire [DATA_WIDTH-1:0] sample_data,
    output reg [DATA_WIDTH-1:0] min_value, max_value,
    output reg [SUM_WIDTH-1:0] sum_value,
    output reg [COUNT_WIDTH-1:0] count_value,
    output reg valid, sum_overflow, count_overflow
);
    wire [SUM_WIDTH:0] next_sum = {1'b0,sum_value} + {{(SUM_WIDTH+1-DATA_WIDTH){1'b0}},sample_data};
    always @(posedge clk) begin
        if (!resetn || clear) begin
            min_value <= 0; max_value <= 0; sum_value <= 0; count_value <= 0;
            valid <= 0; sum_overflow <= 0; count_overflow <= 0;
        end else if (sample_valid) begin
            if (!valid) begin
                min_value <= sample_data;
                max_value <= sample_data;
            end else begin
                if (sample_data < min_value) min_value <= sample_data;
                if (sample_data > max_value) max_value <= sample_data;
            end
            sum_value <= next_sum[SUM_WIDTH-1:0];
            count_value <= count_value + 1'b1;
            valid <= 1;
            sum_overflow <= sum_overflow | next_sum[SUM_WIDTH];
            count_overflow <= count_overflow | (&count_value);
        end
    end
endmodule
