#!/usr/bin/env python3
"""Plot and summarize retained UART/IPbus phase-scan CSV without hardware access."""
import argparse
import csv
import json
from pathlib import Path
import statistics
import shutil
import hashlib
from phase_estimator import wrapped_delta,hysteresis


def summarize(directory):
    report=json.loads((directory/'report.json').read_text())
    with (directory/'phase.csv').open() as stream:
        all_rows=list(csv.DictReader(stream))
    rows=[row for row in all_rows if row['stage']=='sweep']
    restored={int(row['logical']):row for row in all_rows if row['stage']=='restored'}
    lanes=sorted({int(row['logical']) for row in rows})
    result=dict(scan_pass=report.get('pass_',False),lanes={},
                scope='Sampled phase centroid; unwrapped delay assumes small adjacent steps, no absolute phase calibration')
    for lane in lanes:
        data=sorted((row for row in rows if int(row['logical'])==lane),key=lambda r:int(r['code']))
        codes=[int(row['code']) for row in data];phase=[float(row['relative_ns']) for row in data]
        if len(codes)<2:continue
        slope,intercept=statistics.linear_regression(codes,phase)
        restore_relative=None
        if lane in restored:
            period=report['result']['baseline'][str(lane)]['period_ns']
            restore_relative=wrapped_delta(float(restored[lane]['mean_ns']),float(data[0]['mean_ns']),period)
        residual=[y-(intercept+slope*x) for x,y in zip(codes,phase)]
        result['lanes'][lane]=dict(slot=int(data[0]['slot']),channel=int(data[0]['channel']),points=len(data),
                                  first_code=codes[0],last_code=codes[-1],codes=codes,relative_ns=phase,
                                  return_to_zero_relative_ns=restore_relative,
                                  endpoint_delay_ns=phase[-1]-phase[0],span_ns=max(phase)-min(phase),
                                  linear_slope_ns_per_code=slope,max_abs_linear_residual_ns=max(map(abs,residual)),
                                  min_edges=min(int(row['rising_edges']) for row in data),
                                  max_spread_bins=max(float(row['spread_bins']) for row in data))
        down=[row for row in all_rows if row['stage']=='sweep-down' and int(row['logical'])==lane]
        if down:
            dcodes=[int(row['code']) for row in down];dphase=[float(row['relative_ns']) for row in down]
            result['lanes'][lane].update(down_codes=dcodes,down_relative_ns=dphase,
                hysteresis=hysteresis(codes,phase,dcodes,dphase))
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('directory',type=Path)
    parser.add_argument('--plot',action='store_true',help='requires matplotlib; emits standalone PNG/SVG')
    parser.add_argument('--out',type=Path,help='New output directory; preserve the original acquisition unchanged')
    parser.add_argument('--title',help='Explicit diagnostic plot title')
    args=parser.parse_args();result=summarize(args.directory)
    output=args.out or args.directory
    if args.out:
        if output.resolve().is_relative_to(args.directory.resolve()):raise ValueError('Plot output must be outside the acquisition')
        output.mkdir(parents=True,exist_ok=False)
        shutil.copy2(__file__,output/'executed-plot_phase_scan.py')
        shutil.copy2(Path(__file__).with_name('phase_estimator.py'),output/'phase_estimator.py')
        inputs=output/'plot-inputs';inputs.mkdir()
        for name in ('report.json','phase.csv'):shutil.copy2(args.directory/name,inputs/name)
        direction='full upward and downward sweeps on one common phase reference' if any('down_codes' in v for v in result['lanes'].values()) else 'upward sweep followed by a single direct return; no downward sweep measured'
        hashes={name:hashlib.sha256((inputs/name).read_bytes()).hexdigest() for name in ('report.json','phase.csv')}
        (output/'inputs.json').write_text(json.dumps(dict(source=str(args.directory.resolve()),direction=direction,snapshot='plot-inputs',sha256=hashes,
            scope='Reproducible rendering inputs; original raw captures and hardware identity remain in the sealed acquisition'),indent=2)+'\n')
    (output/'analysis.json').write_text(json.dumps(result,indent=2)+'\n')
    if args.plot:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        fig,ax=plt.subplots(figsize=(10,6),layout='constrained')
        for index,(lane,data) in enumerate(result['lanes'].items()):
            label=f"Gate {'AB'[index]} (RX {lane})" if len(result['lanes'])==2 else f"slot {data['slot']}, input {data['channel']} (RX {lane})"
            line,=ax.plot(data['codes'],data['relative_ns'],'.-',ms=3,lw=1,
                    label=label+' — DAC increasing')
            if 'down_codes' in data:
                ax.plot(data['down_codes'],data['down_relative_ns'],'x--',ms=3,lw=1,color=line.get_color(),label=label+' — DAC decreasing')
            if data['return_to_zero_relative_ns'] is not None:
                ax.scatter([0],[data['return_to_zero_relative_ns']],marker='x',s=70,
                           color=line.get_color(),label=label+f": direct return to 0 ({data['return_to_zero_relative_ns']:+.2f} ns)")
        ax.set(xlabel='Raw DAC-A code',ylabel='Phase relative to code 0 (ns)',
               title=args.title or 'PM12 ADC clock delay — sampled phase centroid')
        ax.axhline(0,color='black',lw=.6,alpha=.5)
        note='Both branches use the same initial phase reference; neither branch is re-zeroed.' if any('down_codes' in v for v in result['lanes'].values()) else 'No downward sweep was acquired. Crosses mark only the final return to zero.'
        ax.text(.02,.03,note,transform=ax.transAxes,fontsize=9,bbox=dict(facecolor='white',edgecolor='none',alpha=.85))
        ax.grid(alpha=.3);ax.legend()
        fig.savefig(output/'phase-curve.png',dpi=180)
        fig.savefig(output/'phase-curve.svg')
    print(json.dumps({k:v for k,v in result.items() if k!='lanes'}))
    for lane,data in result['lanes'].items():
        print(lane,{k:v for k,v in data.items() if k not in ('codes','relative_ns')})

if __name__=='__main__':main()
