// SPDX-License-Identifier: Apache-2.0
`default_nettype none
// A common enable for a bank of core-clock registers. GF180 implements the
// enable with its characterized low-level-latch integrated clock gate.
module capture_bank #(parameter WIDTH=1)(input clk,enable,
    input [WIDTH-1:0] data,output reg [WIDTH-1:0] value);
`ifdef SYNTHESIS
    wire bank_clk;
    gf180mcu_fd_sc_mcu7t5v0__icgtp_1 gate(.CLK(clk),.E(enable),.TE(1'b0),.Q(bank_clk));
    always @(posedge bank_clk) value<=data;
`else
    always @(posedge clk) if (enable) value<=data;
`endif
endmodule
