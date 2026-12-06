// SPDX-License-Identifier: Apache-2.0
`default_nettype none
module acoustic_dsp(input clk,session,valid,error,input signed [15:0] pcm,
    output complete,first_frame,busy_error,output reg [15:0] peak,
    output reg [8:0] clips,crossings,output [25:0] bands);
    reg [2:0] step;
    reg [8:0] count;
    reg first;
    reg signed [15:0] dc;
    reg signed [8:0] previous,h;
    // Round PCM to the nearest 256-count bin. Saturate the upper rail.
    wire round_up=pcm[7] && pcm[15:8]!=8'h7f;
    wire signed [8:0] residue=$signed({pcm[15],pcm[15:8]})-
        $signed({dc[15],dc[15:8]})+$signed({8'b0,round_up});
    wire [15:0] raw_abs=pcm[15] ? -pcm : pcm;
    reg prev_neg,has_sign;
    wire [17:0] sum0,sum1;
    // Shared +/- operation. The carry term implements two's complement.
    wire subtract=step==2;
    wire [9:0] operand={previous[8],previous}^{10{subtract}};
    wire [9:0] band={h[8],h}+operand+{9'b0,subtract};
    wire [9:0] mag=band[9] ? -band : band;
    wire [17:0] next_sum=(count==0 ? 18'd0 : sum0)+{8'b0,mag};
    capture_bank #(.WIDTH(36)) sums(clk,step==1 || step==2,
                                    {sum1,next_sum},{sum0,sum1});
    assign bands={sum1[17:5],sum0[17:5]};
    assign busy_error=valid && step!=0;
    assign complete=session && step==3 && count==319 && !error && !busy_error;
    assign first_frame=first;
    always @(posedge clk) begin
        if (!session || error || busy_error) begin
            step<=0; count<=0; first<=1; has_sign<=0; dc<=0; previous<=0;
        end else case(step)
            0: if (valid) begin
                dc<=dc+{{7{residue[8]}},residue}; h<=residue;
                peak<=count==0 || raw_abs>peak ? raw_abs : peak;
                clips<=(count==0 ? 9'd0 : clips)+{8'b0,raw_abs>=32512};
                crossings<=(count==0 ? 9'd0 : crossings)+
                    {8'b0,has_sign && residue!=0 && prev_neg!=residue[8]};
                if (residue!=0) begin prev_neg<=residue[8]; has_sign<=1; end
                step<=1;
            end
            3: begin
                previous<=h;
                if(count==319) begin count<=0; first<=0; end
                else count<=count+1'b1;
                step<=0;
            end
            default: step<=step+1'b1;
        endcase
    end
endmodule
