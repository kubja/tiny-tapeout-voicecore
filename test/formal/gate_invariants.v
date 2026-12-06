module gate_invariants(input clk,raw_ok,bclk,ws,sd,channel);
    wire irq,permit,valid,error;
    wire [15:0] pcm;
    acquisition #(.DEBOUNCE(5),.WARMUP(2)) rx(clk,raw_ok,bclk,ws,sd,channel,
        irq,permit,valid,error,pcm);
    reg [6:0] history=0;
    reg initialized=0;
    always @(posedge clk) begin
        if (!initialized) assume(!raw_ok);
        initialized<=1;
        history <= {history[5:0],raw_ok};
        if(initialized) begin
            if(!(&history[4:0])) assert(!irq);
            if(!(&history)) assert(!permit);
            if(valid) assert(permit || !raw_ok);
        end
    end
    always @* if(!raw_ok) begin assert(!permit); assert(!irq); end
endmodule
