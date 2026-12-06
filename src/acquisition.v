// SPDX-License-Identifier: Apache-2.0
`default_nettype none
module acquisition #(parameter DEBOUNCE=80000, parameter WARMUP=0)(
    input clk, raw_ok, bclk, ws, sd, channel,
    output irq, permit, output reg valid, error, output [15:0] pcm);
    // Assertion reaches both stages directly, recovery travels through clk.
    (* async_reg="true" *) reg [1:0] recovery;
    always @(posedge clk or negedge raw_ok)
        if (!raw_ok) recovery <= 0; else recovery <= {recovery[0],1'b1};
    wire session = recovery[1];
    reg [$clog2(DEBOUNCE+WARMUP+1)-1:0] ticks;
    reg awake, armed;
    always @(posedge clk or negedge session)
        if (!session) begin ticks<=0; awake<=0; armed<=0; end
        else if (!armed) begin
            ticks <= ticks+1'b1;
            if (ticks==DEBOUNCE-1) awake<=1;
            if (ticks==DEBOUNCE+WARMUP-1) armed<=1;
        end
    assign irq = awake & raw_ok;
    (* async_reg="true" *) reg [1:0] bs, ds, wsync;
    reg prev_b, prev_ws, seen, locked, open;
    reg [5:0] age;
    reg [4:0] posn;
    reg [15:0] shift;
    assign pcm=shift;
    assign permit=open & raw_ok;
    always @(posedge clk) begin
        bs <= {bs[0],bclk};
        wsync <= {wsync[0],ws};
        ds <= {ds[0],sd & permit};
        prev_b <= bs[1];
    end
    // A transition sampled on rising BCLK ends the old slot. The following
    // rising edge carries the new MSB. Commit only after validating all 32 bits.
    always @(posedge clk or negedge session)
        if (!session) begin
            valid<=0; error<=0; seen<=0; locked<=0; open<=0;
            posn<=0; age<=0; prev_ws<=0;
        end else begin
            valid<=0; error<=0;
            if (bs[1] && !prev_b && armed) begin
                age<=0; seen<=1; prev_ws<=wsync[1];
                if (seen && prev_ws!=wsync[1]) begin
                    open<=1; locked<=1; posn<=0;
                    if (locked && posn!=31) error<=1;
                    if (locked && posn==31 && prev_ws==channel) valid<=1;
                end else if (locked) begin
                    posn<=posn+1'b1;
                    if (posn==31) begin error<=1; locked<=0; end
                end
            end else if (age!=63) age<=age+1'b1;
            else if (seen) begin
                seen<=0; error<=locked; open<=0; locked<=0;
            end
        end
    always @(posedge clk)
        if (permit && bs[1] && !prev_b && locked && posn<16)
            shift<={shift[14:0],ds[1]};
`ifdef FORMAL
    reg past_live=0;
    always @(posedge clk) begin
        past_live<=1;
        if (past_live && session && $past(session)) begin
            if (open && !$past(open))
                assert($past(armed && seen && bs[1] && !prev_b && prev_ws!=wsync[1]));
            if (valid)
                assert($past(locked && posn==31 && prev_ws==channel &&
                             armed && bs[1] && !prev_b && prev_ws!=wsync[1]));
        end
    end
`endif
endmodule
