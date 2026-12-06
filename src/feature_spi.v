`default_nettype none
module feature_spi #(parameter BYTES=36)(input clk,active,sclk,cs_n,
    input complete,error, input [BYTES*8-1:0] data,
    output miso,output reg ready,fault,output reg [15:0] frame_id,
    output reg gap,acq_error);
    (* async_reg="true" *) reg [1:0] ss,cs;
    (* async_reg="true" *) reg reset_meta, reset_live;
    always @(posedge clk or negedge active)
        if (!active) begin reset_meta<=0; reset_live<=0; end
        else begin reset_meta<=1; reset_live<=reset_meta; end
    reg last_cs,last_s,reading,done;
    reg [1:0] eligible;
    localparam IW=$clog2(BYTES*8+1);
    reg [IW-1:0] bit_index;
    wire [BYTES*8-1:0] snapshot;
    wire consume=cs[1] && !last_cs && reading && done;
    wire publish=complete && (!ready || consume);
    // Track candidate data while vacant. Freeze on the same edge that sets
    // ready. When a completed read releases CS, a replacement can win that edge.
    capture_bank #(.WIDTH(BYTES*8)) storage(clk,!ready || consume,data,snapshot);
    assign miso=active && !cs_n && reading && bit_index<BYTES*8 &&
                snapshot[{bit_index[$clog2(BYTES*8)-1:3],~bit_index[2:0]}];
    always @(posedge clk) begin
        eligible<={eligible[0],ready};
        ss<={ss[0],sclk}; cs<={cs[0],cs_n};
        last_s<=ss[1]; last_cs<=cs[1];

    end
    always @(posedge clk or negedge reset_live)
        if (!reset_live) begin
            ready<=0; fault<=0; frame_id<=0; gap<=0; acq_error<=0;
            reading<=0; done<=0; bit_index<=0;
        end else begin
            if (cs[1]) begin reading<=0; done<=0; bit_index<=0; end
            else if (last_cs) reading<=eligible[1];
            else if (reading) begin
                if (ss[1] && !last_s && bit_index==BYTES*8-1) done<=1;
                if (!ss[1] && last_s && bit_index<BYTES*8) bit_index<=bit_index+1'b1;
            end
            if (consume) ready<=0;
            if (complete) begin
                frame_id<=frame_id+1'b1;
                if (publish) begin ready<=1; gap<=0; acq_error<=0; end
                else begin gap<=1; fault<=1; end
            end
            if (error) begin acq_error<=1; fault<=1; end
        end
endmodule
