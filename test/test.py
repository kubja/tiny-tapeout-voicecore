"""Pin-only tests, including all production debounce cycles. Run in test/."""
import math
import random
import sys
from pathlib import Path

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from model.monitor_ref import TwoBand
from host.decode_features import decode

def delay(ps):
    return Timer(ps,unit='ps')

class Pins:
    def __init__(self,d):
        self.d=d
        self.bits=32
        self.rng=random.Random(7831)
    def set(self,mask,val):
        self.bits=(self.bits & ~mask) | (val & mask)
        self.d.ui_in.value=self.bits
    def out(self):
        return int(self.d.uo_out.value)
    async def reset(self):
        self.d.ena.value=1
        self.d.rst_n.value=0
        self.d.uio_in.value=0
        self.set(255,32)
        await delay(500000)
        self.d.rst_n.value=1
        await delay(500000)
    async def press(self):
        self.set(8,8)
        await delay(4999800000)
        assert not self.out() & 0x39
        await delay(800000)
        assert self.out() & 0x38 == 0x28
    async def bit(self,ws,sd,period=976562,duty=50,check=True):
        self.set(1,0)
        await delay(25000)
        self.set(6,ws*2+sd*4)
        low=period*(100-duty)//100
        await delay(low-25000)
        self.set(1,1)
        await delay(1000)
        pins=self.out()
        forwarded=pins & 1
        if check:
            assert forwarded == (sd if pins & 16 else 0)
        await delay(period-low-1000)
        return forwarded
    async def prime(self,ch):
        await self.bit(1-ch,1)
        await self.bit(ch,0)
        assert self.out() & 16
    async def slot(self,ch,word,period=976562,duty=50,jitter=False):
        received=0
        for n in range(32):
            p=period+self.rng.randint(-period//50,period//50) if jitter else period
            observed=await self.bit(ch if n!=31 else 1-ch,(word>>(31-n))&1,p,duty)
            received=(received<<1)|observed
        assert received==word, (ch,hex(word),hex(received))
    async def read(self,n=128):
        self.set(48,0)
        await delay(1100000)
        result=0
        for _ in range(n):
            self.set(16,16)
            await delay(1000)
            result=result*2+((self.out()>>1)&1)
            await delay(499000)
            self.set(16,0)
            await delay(500000)
        self.set(32,32)
        await delay(1100000)
        return result

@cocotb.test(timeout_time=250, timeout_unit="ms")
async def gate_invariants(d):
    p=Pins(d)
    clock=Clock(d.clk,62500,unit='ps')
    clock.start()
    await p.reset()
    rng=random.Random(384)
    for _ in range(200):
        p.set(255,rng.randrange(256)&~8)
        await delay(rng.randrange(1000,120000))
        assert p.out() & 0x3f==0
    p.set(255,32)
    await p.press()
    await p.prime(0)
    p.set(4,4)
    await delay(10000)
    assert p.out() & 17==17
    clock.stop()
    p.set(8,0)
    await delay(20000)
    assert p.out() & 57==0
    p.set(8,8)
    await delay(200000)
    assert p.out() & 57==0
    clock.start()
    await delay(4950000000)
    assert p.out() & 57==0
    await delay(51000000)
    await p.prime(0)
    for name in ('ena','rst_n'):
        getattr(d,name).value=0
        await delay(20000)
        assert p.out()==0
        getattr(d,name).value=1
        await delay(300000)
        assert p.out() & 57==0
        await delay(5000500000)
        p.set(1,0)
        await delay(400000)
        await p.prime(0)

@cocotb.test(timeout_time=250, timeout_unit="ms")
async def streaming(d):
    p=Pins(d)
    Clock(d.clk,62500,unit='ps').start()
    for ch in (0,1):
        await p.reset()
        p.set(128,ch*128)
        await p.press()
        await p.prime(ch)
        ref=TwoBand()
        reader=None
        for i in range(960):
            tone=(6000,7500,7900)[i//320]
            r=round(22000*math.cos(2*math.pi*tone*i/16000))
            if ch: r=p.rng.randrange(-32768,32768)
            if i%320==319: r=-32768
            expected=ref.sample(r)
            await p.slot(ch,((r&65535)<<16)|p.rng.randrange(65536))
            await p.slot(1-ch,p.rng.getrandbits(32))
            if expected:
                assert p.out()&4 and not p.out()&64
                async def check(fields,index):
                    if index==0:
                        short=await p.read(19)
                    value=await p.read(136)
                    assert value&255==0
                    packet=decode((value>>8).to_bytes(16,'big'))
                    if index==0: assert short==value>>(136-19)
                    assert packet==(index,0x4000+(8 if index==0 else 0),320,*fields)
                reader=cocotb.start_soon(check(expected,i//320))
            elif reader is not None and reader.done():
                await reader
                reader=None
        p.set(8,0)
        await reader
        assert not p.out() & 0x3f

@cocotb.test(timeout_time=250, timeout_unit="ms")
async def interrupted_frame(d):
    """Pin-only gate-level smoke workload, including a partial second session."""
    p=Pins(d)
    Clock(d.clk,62500,unit='ps').start()
    await p.reset()
    await p.press()
    await p.prime(0)
    ref=TwoBand()
    for i in range(320):
        r=(32767,-32768)[i%2]
        expected=ref.sample(r)
        await p.slot(0,(r&65535)<<16|0x9913)
        await p.slot(1,0x98765432)
    assert p.out() & 4
    # Raw release while SPI is reading a completed authorized packet.
    reader=cocotb.start_soon(p.read())
    await delay(9876500)
    p.set(12,4)
    await delay(30000)
    assert p.out()&0x39==0
    packet=decode((await reader).to_bytes(16,'big'))
    assert packet==(0,0x4008,320,*expected)
    assert not p.out() & 4
    await p.press()
    await p.prime(0)
    await p.slot(0,0xffffffff)
    # Stop BCLK mid-slot. The watchdog aborts the window and sets FAULT.
    await delay(6000000)
    assert p.out() & 0x54==0x40

@cocotb.test(timeout_time=250, timeout_unit="ms")
async def release_at_window_end(d):
    p=Pins(d)
    Clock(d.clk,62500,unit='ps').start()
    await p.reset()
    await p.press()
    await p.prime(0)
    for _ in range(319):
        await p.slot(0,0x7ffffffa)
        await p.slot(1,0xffffffff)
    for _ in range(31): await p.bit(0,1)
    # Release inside the final BCLK low phase, before old-slot validation.
    p.set(1,0)
    await delay(93000)
    p.set(8,0)
    await delay(10000)
    assert p.out() & 0x3d==0
    p.set(8,8)
    await p.bit(1,1)
    assert p.out() & 0x3d==0
    await delay(5001000000)
    await p.prime(0)
    for i in range(320):
        await p.slot(0,0)
        await p.slot(1,0xffffffff)
        assert bool(p.out()&4)==(i==319)
    out=decode((await p.read()).to_bytes(16,'big'))
    assert out==(0,0x4008,320,0,0,0,0,0)

@cocotb.test(timeout_time=250, timeout_unit="ms")
async def host_lag(d):
    p=Pins(d)
    Clock(d.clk,62500,unit='ps').start()
    await p.reset()
    await p.press()
    await p.prime(0)
    ref=TwoBand()
    for window in range(4):
        for i in range(320):
            r=(1000+window*500)*(1 if i%5 else -1)
            fields=ref.sample(r)
            await p.slot(0,(r&65535)<<16)
            await p.slot(1,0xffffffff)
        if window==0:
            first=fields
        if window==2:
            assert p.out()&64
            # Keep BCLK moving during the delayed read, then finish frame 3.
            reader=cocotb.start_soon(p.read())
        if window==3:
            packet=decode((await reader).to_bytes(16,'big'))
            assert packet==(0,0x4008,320,*first)
            p.set(8,0)
            next_packet=decode((await p.read()).to_bytes(16,'big'))
            assert next_packet==(3,0x4001,320,*fields)
            assert p.out()&64

@cocotb.test(timeout_time=250, timeout_unit="ms")
async def asynchronous_interrupts(d):
    """A repeatable mix of bouncing presses, reset and deselection at pin phases."""
    p=Pins(d)
    Clock(d.clk,62500,unit='ps').start()
    await p.reset()
    rng=random.Random(19673)
    for interrupt in ('button','ena','rst_n')*2:
        p.set(8,0)
        for _ in range(12):
            p.set(8,8*rng.randrange(2))
            p.set(0x57,rng.randrange(256))
            await delay(rng.randrange(2000,950000))
            assert not p.out() & 57
        p.set(9,0); await delay(310000)
        await p.press()
        await p.prime(0)
        for _ in range(rng.randrange(1,25)):
            await p.bit(0,rng.randrange(2))
        p.set(4,4)
        await delay(rng.randrange(10000,50000))
        assert p.out()&17==17
        if interrupt=='button': p.set(8,0)
        else: getattr(d,interrupt).value=0
        await delay(20000)
        assert p.out()&61==0
        if interrupt=='button': p.set(8,8)
        else: getattr(d,interrupt).value=1
        await delay(350000)
        assert p.out()&61==0
