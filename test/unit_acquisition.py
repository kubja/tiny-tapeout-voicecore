import random
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer, RisingEdge, ReadOnly

def wait(ps): return Timer(ps,unit='ps')

@cocotb.test(timeout_time=250, timeout_unit="ms")
async def serial_envelope(d):
    Clock(d.clk,62500,unit='ps').start()
    rng=random.Random(629)
    samples=[]
    errors=[]
    async def monitor():
        while True:
            await RisingEdge(d.valid)
            await ReadOnly()
            samples.append(int(d.pcm.value))
    async def faults():
        while True:
            await RisingEdge(d.error)
            errors.append(1)
    cocotb.start_soon(monitor()); cocotb.start_soon(faults())
    async def bit(ch,sd):
        d.bclk.value=0
        prop=rng.randrange(1000,75001)
        await wait(prop)
        d.ws.value=ch; d.sd.value=sd
        cycle=period+rng.randrange(-period//50,period//50)
        low=cycle*(100-duty)//100
        await wait(low-prop)
        d.bclk.value=1
        await wait(cycle-low)
    for freq in (1024000,1100000,1250000,2048000,3072000):
        period=round(1e12/freq)
        for duty in (35,45,50,55,65):
            # At unsupported clocks only characterize 50% duty.
            if freq>1250000 and duty!=50: continue
            for phase in (1,15625,31250,46875,62499):
                ch=rng.randrange(2)
                d.raw_ok.value=0; d.bclk.value=0; d.channel.value=ch
                d.ws.value=1-ch; d.sd.value=1
                await wait(400000+phase)
                d.raw_ok.value=1
                await wait(700000)
                assert int(d.irq.value)==1 and int(d.armed.value)==0
                await wait(900000)
                await bit(1-ch,1); await bit(ch,0)
                start=len(samples); expected=[]
                for data in (0x800001,0x7fffff,0x555555,0xaaaaaa,0x000001,rng.getrandbits(24)):
                    expected.append(data>>8)
                    for chan in (ch,1-ch):
                        w=((data if chan==ch else rng.getrandbits(24))<<8)|rng.getrandbits(8)
                        for j in range(32):
                            await bit(chan if j<31 else 1-chan,(w>>(31-j))&1)
                            if j==31 and chan==ch:
                                # Check retained data; strobe is shorter than a BCLK.
                                assert int(d.pcm.value)==data>>8,(freq,duty,phase,data)
                assert samples[start:]==expected
                before=len(errors)
                # Truncated slot detected, then timeout closes the gate.
                await bit(ch,1); await bit(1-ch,0)
                await wait(250000)  # allow the oversampled edge to reach the core
                assert len(errors)==before+1
                await wait(5000000)
                assert int(d.permit.value)==0

@cocotb.test(timeout_time=250, timeout_unit="ms")
async def aliased_clock(d):
    Clock(d.clk,62500,unit='ps').start()
    d.raw_ok.value=0; d.channel.value=0; d.bclk.value=0; d.sd.value=1; d.ws.value=0
    await wait(300000)
    d.raw_ok.value=1
    await wait(2000000)
    # Exactly one BCLK cycle per core cycle. Every sampled BCLK level is the
    # same, so a complete 32-bit slot cannot be reconstructed.
    for i in range(320):
        d.bclk.value=0; d.ws.value=(i//32)&1
        await wait(31250)
        d.bclk.value=1
        await wait(31250)
        assert int(d.permit.value)==0 and int(d.valid.value)==0
