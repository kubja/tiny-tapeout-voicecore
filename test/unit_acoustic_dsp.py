import math
import random
from pathlib import Path
import sys
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from model.monitor_ref import TwoBand

@cocotb.test(timeout_time=250, timeout_unit="ms")
async def vectors(d):
    Clock(d.clk, 10, unit='ns').start()
    rng=random.Random(487)
    testcases=[[v]*640 for v in (0,16384,-16384,32767,-32768)]
    testcases.extend([[0]*k+[32767]+[0]*(639-k) for k in (0,319,320)])
    testcases.append([-32768,32767]*320)
    tones=[50,80,150,250,300,340,500,965,1000,2000,2730,3000,4000,5000,6000,7000,7500,7900]
    for freq in tones:
        testcases.append([round(20000*math.cos(math.tau*freq*i/16000+.7)) for i in range(640)])
    testcases.append([round(sum(8000*math.sin(math.tau*f*i/16000) for f in (150,1200,6500))) for i in range(640)])
    testcases.append([rng.randint(-32768,32767) for _ in range(3200)])
    pink=0
    noise=[]
    for i in range(960):
        pink=(7*pink+rng.randint(-32768,32767))//8
        noise.append(pink if i%320<160 else 0)
    testcases.append(noise)
    # Voss-McCartney pink-noise approximation with ten octave-rate rows.
    rows=[0]*10
    octave_noise=[]
    for i in range(1,961):
        row=(i & -i).bit_length()-1
        rows[row]=rng.randint(-2500,2500)
        octave_noise.append(sum(rows)+rng.randint(-2500,2500))
    testcases.append(octave_noise)
    for amp in (1,2,16,128,256,1024,16000,32000):
        testcases.append([round(amp*math.sin(.33*i)) for i in range(320)])
    testcases.append([round(24000*math.sin(math.tau*50*960/16000/math.log(158)*(158**(i/960)-1))) for i in range(960)])
    frames=0
    for seq in testcases:
        ref=TwoBand()
        d.session.value=0; d.valid.value=0; d.error.value=0; d.pcm.value=0
        await FallingEdge(d.clk)
        await FallingEdge(d.clk)
        d.session.value=1
        for i,r in enumerate(seq):
            d.pcm.value=r&65535; d.valid.value=1
            await FallingEdge(d.clk)
            d.valid.value=0
            expected=ref.sample(r)
            for _ in range(2): await FallingEdge(d.clk)
            assert int(d.complete.value)==bool(expected)
            if expected:
                packed=int(d.bands.value)
                assert (int(d.peak.value),int(d.clips.value),int(d.crossings.value),
                        packed&8191,packed>>13)==expected
                assert int(d.first_frame.value)==(i==319)
                frames+=1
            for _ in range(1+rng.randrange(3)): await FallingEdge(d.clk)
    # Deliberate overlap invalidates a window and starts a clean one.
    d.valid.value=1
    await FallingEdge(d.clk)
    assert int(d.busy_error.value)==1
    await FallingEdge(d.clk)
    d.valid.value=0
    assert int(d.count.value)==0 and int(d.step.value)==0
    d._log.info("Verified %d complete windows in %d stimulus sequences",frames,len(testcases))
