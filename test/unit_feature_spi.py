import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer

def wait(ns): return Timer(ns,unit='ns')

@cocotb.test(timeout_time=250, timeout_unit="ms")
async def transactions(d):
    Clock(d.clk, 50,unit='ns').start()
    d.active.value=0; d.cs_n.value=1; d.sclk.value=0
    d.data.value=0; d.error.value=0; d.complete.value=0
    await wait(500)
    d.active.value=1
    await wait(500)
    async def publish(v):
        d.data.value=v; d.complete.value=1
        await wait(50)
        d.complete.value=0; await wait(50)
    async def start():
        d.cs_n.value=0; await wait(1000)
    async def bits(n):
        out=0
        for _ in range(n):
            out=out*2+int(d.miso.value)
            d.sclk.value=1; await wait(500)
            d.sclk.value=0; await wait(500)
        return out
    async def end():
        d.cs_n.value=1; await wait(1000)
    payload=bytes(range(1,17))
    await start()
    await publish(int.from_bytes(payload,'little'))
    assert await bits(140)==0
    await end()
    await start()
    assert await bits(17)==int.from_bytes(payload,'big')>>(128-17)
    await end()
    await start()
    await publish(17); await publish(18)
    assert await bits(128)==int.from_bytes(payload,'big')
    assert int(d.gap.value)==1 and int(d.frame_id.value)==3
    # CS release traverses two FFs. Present completion while consume is true.
    d.cs_n.value=1
    from cocotb.triggers import RisingEdge, FallingEdge
    await RisingEdge(d.consume); await FallingEdge(d.clk)
    await publish(123)
    await wait(1000)
    assert int(d.ready.value)==1 and int(d.gap.value)==0 and int(d.frame_id.value)==4
    await start(); assert await bits(8)==123
    d.active.value=0; await wait(10)
    assert int(d.ready.value)==0 and int(d.miso.value)==0
    d.active.value=1; await wait(500)
    d.frame_id.value=65535  # unit-only state injection to reach rollover
    await publish(1)
    assert int(d.frame_id.value)==0

@cocotb.test(timeout_time=250, timeout_unit="ms")
async def empty_select_latency(d):
    """An empty selection remains empty even if a packet arrives in CS CDC latency."""
    Clock(d.clk,50,unit='ns').start()
    d.active.value=0;d.cs_n.value=1;d.sclk.value=0
    d.data.value=(1<<128)-1;d.complete.value=0;d.error.value=0
    await wait(400)
    d.active.value=1;await wait(500)
    d.cs_n.value=0;d.complete.value=1
    await wait(50)
    d.complete.value=0;await wait(1000)
    for _ in range(130):
        d.sclk.value=1;await wait(500)
        assert int(d.miso.value)==0
        d.sclk.value=0;await wait(500)
    d.cs_n.value=1;await wait(1000)
    assert int(d.ready.value)==1
