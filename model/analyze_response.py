"""Compare stationary integer descriptors with ideal linear filters and finite-window L1."""
import csv
import math
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from monitor_ref import TwoBand

OUT=Path(__file__).resolve().parents[1]/'reports'
tones=sorted({50,80,150,250,300,340,500,965,1000,2000,2730,3000,4000,
              5000,6000,7000,7500,7900,8000,*np.geomspace(50,7900,48)})
amps=[1,16,128,256,1024,8192,24000,32512]
rows=[]
for f in tones:
    z=np.exp(-2j*np.pi*f/16000)
    dc_gain=(1-z)/(1-(255/256)*z)
    theory=np.abs([dc_gain*(1+z)/2,dc_gain*(1-z)/2])
    for amp in amps:
        for phase in (0.0,.71):
            t=np.arange(3200)
            r=np.rint(amp*np.cos(2*np.pi*f*t/16000+phase)).astype(int)
            model=TwoBand()
            # Independent floating-point time-domain reference in original PCM units.
            estimate=prev=0.
            ideal=np.zeros(2)
            actual=np.zeros(2)
            for i,sample in enumerate(r):
                v=int(sample)
                packet=model.sample(v)
                h=v-estimate
                estimate+=h/256
                if i>=1920: ideal+=np.abs([h+prev,h-prev])/2
                prev=h
                if packet and i>=1920: actual+=np.array(packet[-2:])*4096
            denom=max(1,np.abs(r[1920:]).sum())
            rows.append([f,amp,phase,*theory,*(actual/denom),*(ideal/denom),
                         *((actual-ideal)/1280),np.sqrt(np.mean(r[1920:].astype(float)**2))])
header='Hz amplitude_pcm phase_rad analytic_B1 analytic_B2 fixed_B1 fixed_B2 float_window_B1 float_window_B2 error_B1_pcm error_B2_pcm input_rms_pcm'.split()
with (OUT/'response.csv').open('w',newline='') as file:
    w=csv.writer(file);w.writerow(header);w.writerows(rows)
a=np.array(rows)
fig,axes=plt.subplots(2,1,figsize=(8,7),layout='constrained')
s=a[(a[:,1]==24000)&(a[:,2]==.71)]
for j,name in enumerate(('B1 low','B2 high')):
    line,=axes[0].semilogx(s[:,0],20*np.log10(np.maximum(s[:,3+j],1e-4)),label=name+' analytical')
    axes[0].scatter(s[:,0],20*np.log10(np.maximum(s[:,5+j],1e-4)),s=10,color=line.get_color(),label=name+' integer')
axes[0].set(ylabel='Magnitude relative to input (dB)',xlabel='Frequency (Hz)',ylim=(-80,3))
axes[0].legend(ncol=2)
for f in (150,4000,7900):
    s=a[(a[:,0]==f)&(a[:,2]==.71)]
    axes[1].loglog(s[:,1],np.maximum(1e-5,np.max(np.abs(s[:,9:11]),axis=1)),'.-',label=f'{f} Hz')
axes[1].set(xlabel='Tone amplitude (PCM counts)',ylabel='Max band mean-absolute error (PCM counts)')
axes[1].legend()
for ax in axes: ax.grid(alpha=.25)
fig.savefig(OUT/'response.png',dpi=150)
