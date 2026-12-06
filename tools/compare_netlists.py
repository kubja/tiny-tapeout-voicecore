"""Compare standard-cell connections across a GF180 drive-strength/buffer ECO.

Use on unpowered final/nl files written by OpenROAD. Ignore drive strengths and
transparent buffer chains only. Seq/comb cell identity, pins, constants and all
top-level observations must match, including register clock and reset inputs.
"""
import argparse
import re
from pathlib import Path

CELL=re.compile(r'\b(gf180mcu_fd_sc_mcu7t5v0__\w+)_\d+\s+(\S+)\s*\((.*?)\);',re.S)
PIN=re.compile(r'\.(\w+)\s*\(\s*([^()]+?)\s*\)')
BUFFERS={'buf','clkbuf','dlya','dlyb','dlyc','dlyd'}

def read(path):
    text=path.read_text()
    cells={}
    alias={}
    drivers={}
    # Verilog escaped names terminate in whitespace.
    def name(s): return s.strip().removeprefix('\\')
    for family,instance,body in CELL.findall(text):
        family=family.split('__')[-1]
        instance=name(instance)
        if family in {"fill", "fillcap", "endcap", "tapcell"}: continue
        pins={p:name(v) for p,v in PIN.findall(body)}
        if family in BUFFERS:
            if set(pins)!={'Z','I'}:
                raise ValueError(f'Unexpected buffer pins on {instance}')
            alias[pins['Z']]=pins['I']
            continue
        cells[instance]=(family,pins)
        for port in ('Q','QN','Z','ZN','CO','S','Y'):
            if port=='S' and family not in ('addf','addh'): continue
            if port in pins: drivers[pins[port]]=(instance,port)
    if not cells: raise ValueError('No GF180 standard cells found')
    for dst,src in re.findall(r'\bassign\s+([^=;]+?)\s*=\s*([^;]+);',text):
        alias[name(dst)]=name(src)
    def signal(n):
        seen=set()
        while n in alias:
            if n in seen: raise ValueError(f'Buffer loop at {n}')
            seen.add(n);n=alias[n]
        return drivers.get(n,n)
    obs={i:(f,{p:signal(v) for p,v in pins.items()}) for i,(f,pins) in cells.items()}
    for port in ('uo_out','uio_out','uio_oe'):
        for i in range(8):
            n=f'{port}[{i}]'
            obs[n]=signal(n)
    return obs

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('before',type=Path);parser.add_argument('after',type=Path)
    args=parser.parse_args()
    a,b=read(args.before),read(args.after)
    differences=[key for key in a.keys()|b.keys() if a.get(key)!=b.get(key)]
    if differences:
        for key in sorted(differences)[:10]: print(key,a.get(key),b.get(key))
        raise SystemExit(f'{len(differences)} connectivity differences')
    print(f'Matched {len(a)-24} non-buffer cells and all 24 top-level output bits.')
