"""Re-route functionally equivalent drive-strength repairs, retaining the original run.

Run from the checkout with the Tiny Tapeout environment activated. Every pass uses
the official global/detailed routers, extraction, STA, Magic DRC and Netgen LVS.
"""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess

ROOT=Path(__file__).resolve().parents[1]
IMAGE='ghcr.io/librelane/librelane:3.0.14'

def single(path, pattern):
    found=list(path.glob(pattern))
    if len(found)!=1:
        raise ValueError(f'Expected one {pattern} in {path}, found {found}')
    return found[0]

def report_actions(run, extra_reports=()):
    worst={}
    for report in [*run.glob('*stapostpnr/*/checks.rpt'), *extra_reports]:
        kind=None
        for line in report.read_text().splitlines():
            if line in ('max slew','max fanout'):
                kind=line.split()[1]
            elif line in ('max capacitance','max cap') or line.startswith('==='):
                kind=None
            elif kind and '(VIOLATED)' in line:
                cells=line.split()
                if len(cells)==5:
                    key=(kind,cells[0])
                    worst[key]=max(worst.get(key,0),float(cells[2])/float(cells[1]))
    return worst

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--targeted', action='store_true', help='Repair extracted violations only, including hold endpoints')
    parser.add_argument('input',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    run=args.input.resolve()
    out=args.output.resolve()
    out.mkdir()  # A previous result must never be overwritten.
    extra_reports=[]
    # On reroutes, allow headroom for wire movement during legalization.
    if not args.targeted and (run.parent/'repairs.txt').exists() and len((run.parent/'repairs.txt').read_text().splitlines()) < 150:
        margin_report=out/'sizing-margin.rpt'
        margin_env=dict(os.environ,FINAL_DIR=str(run/'final'))
        with margin_report.open('w') as log:
            subprocess.run(['docker','run','--rm','-u',f'{os.getuid()}:{os.getgid()}',
                '-v',f'{ROOT}:{ROOT}','-w',str(ROOT),'-e','PDK_ROOT','-e','FINAL_DIR',
                '--entrypoint','sta',IMAGE,'-exit','tools/slew_margin.tcl'],
                env=margin_env,stdout=log,stderr=subprocess.STDOUT,check=True)
        extra_reports.append(margin_report)
    actions=report_actions(run,extra_reports)
    if args.targeted:
        for report in run.glob('*stapostpnr/*/violator_list.rpt'):
            for endpoint in re.findall(r'^\[hold [^\]]+\] .*? -> (\S+) : -', report.read_text(), re.M):
                actions['hold', endpoint] = 1
    if not actions: raise ValueError('No extracted slew/fanout violations to repair')
    repair_list=out/'repairs.txt'
    repair_list.write_text(''.join(f'{kind} {pin} {ratio:.6f}\n' for (kind,pin),ratio in sorted(actions.items())))
    state=single(run,'*openroad-detailedrouting/state_in.json')
    initial=json.loads(state.read_text())
    env=dict(os.environ,INPUT_ODB=initial['odb'],OUTPUT_ODB=str(out/'repaired.odb'),REPAIR_LIST=str(repair_list))
    if args.targeted:
        env["MONITOR_CHAIN_PLACE"]="1"
    with (out/'resize.log').open('w') as log:
        subprocess.run(['docker','run','--rm','-u',f'{os.getuid()}:{os.getgid()}',
            '-v',f'{ROOT}:{ROOT}','-w',str(ROOT),'-e','PDK_ROOT','-e','INPUT_ODB','-e','OUTPUT_ODB','-e','REPAIR_LIST','-e','MONITOR_LOCAL_PLACE','-e','MONITOR_CHAIN_PLACE',
            '--entrypoint','openroad',IMAGE,'-exit','-no_splash','tools/resize_drivers.tcl'],
            cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
    initial['odb']=env['OUTPUT_ODB']
    statefile=out/'resized.json'
    statefile.write_text(json.dumps(initial))
    base=['python','-m','librelane','--pdk-root',env['PDK_ROOT'],'--docker-no-tty',
          '--dockerized','--pdk-root',env['PDK_ROOT'],'--pdk','gf180mcuD']
    def flow(directory,options):
        directory.mkdir()
        with (directory/'command.log').open('w') as log:
            subprocess.run(base+options+['--force-run-dir',str(directory),'src/config_merged.json'],
                           cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
    routing=out/'global'
    flow(routing,['--only','OpenROAD.GlobalRouting','-i',str(statefile)])
    # The input DB already passed post-CTS and post-global-route optimization.
    # Rebuild the wires and run every downstream signoff check on the new cells.
    flow(out/'physical',['--from','OpenROAD.DetailedRouting','-i',str(single(routing,'*globalrouting/state_out.json'))])

if __name__=='__main__':
    main()
