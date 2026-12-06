`default_nettype none
module tt_um_i2s_monitor(input [7:0] ui_in, output [7:0] uo_out,
    input [7:0] uio_in, output [7:0] uio_out,uio_oe, input ena,clk,rst_n);
    wire active=rst_n & ena;
    wire raw_ok=active & ui_in[3];
    wire irq,permit,valid,error;
    wire [15:0] pcm;
    acquisition rx(clk,raw_ok,ui_in[0],ui_in[1],ui_in[2],ui_in[7],
                   irq,permit,valid,error,pcm);
    assign uio_out=0;
    assign uio_oe=0;
    wire complete,first,busy,miso,ready,fault,gap,acq;
    wire [15:0] id,peak;
    wire [8:0] clips,zc;
    wire [25:0] bands;
    acoustic_dsp dsp(clk,permit,valid,error,pcm,complete,first,busy,peak,clips,zc,bands);
    wire [127:0] packet={3'b0,bands[25:13],3'b0,bands[12:0],
        7'b0,zc,7'b0,clips,peak,16'd320,4'd4,8'b0,first,1'b0,acq,gap,id};
    feature_spi #(.BYTES(16)) spi(clk,active,ui_in[4],ui_in[5],complete,error|busy,
        packet,miso,ready,fault,id,gap,acq);
    assign uo_out={1'b0,fault,irq,permit,irq,ready,miso,permit & ui_in[2]};
    wire _unused=&{1'b0,uio_in,ui_in[6]};
endmodule
