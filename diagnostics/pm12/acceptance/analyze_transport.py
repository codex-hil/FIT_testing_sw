#!/usr/bin/env python3
"""Offline normalization of frozen physical ADC transport buffers.

Reuses adc_decode.decode; no analog stimulus/accuracy or calibrated timing claim.
Exports per-channel diagnostics together with raw evidence and offline tools.
"""
import argparse
import csv
import json
from pathlib import Path
import shutil
import statistics
import struct
import sys
import board_session as b
sys.path.insert(0,str(b.PM/'ipbus_adc'))
from adc_decode import decode

METHOD='pm12-frozen-adc-coherency-v1'

def analyze_words(words,bank,window):
    try:
        selected,timing=decode(words,bank,sample_window=window)
        return dict(coherency='PASS',selected_count=len(selected),minimum_code=min(selected),
                    maximum_code=max(selected),mean_code=statistics.mean(selected),
                    stddev_code=statistics.pstdev(selected),unique_codes=len(set(selected)),timing=timing)
    except ValueError as error:return dict(coherency='FAIL',error=str(error))

def compute(source,window):
    source=Path(source);result=b.read(source/'measurement.json')
    if b.read(source/'files.sha256.json')!=b.files(source):raise ValueError('Raw measurement modified')
    if result['test']!='transport' or result['status']!='PASS':raise ValueError('Complete validated transport required; preserve failed source separately')
    uid=result['board_uid'];seen=set();rows=[]
    for identity in ('identity_before','identity_after'):
        if result[identity]['uid']!=uid:raise ValueError('Mixed identities')
    for buffer in result['buffers']:
        ch=buffer['channel'];bank=buffer['bank'];key=(ch,bank)
        if key in seen:raise ValueError('Duplicate channel/bank')
        seen.add(key)
        path=source/buffer['file'];data=path.read_bytes()
        if b.sha(path)!=buffer['sha256']:raise ValueError('Binary checksum differs')
        words=list(struct.unpack('<4096H',data));raw=b.read(source/f'raw-ch{ch:02d}-bank{bank}.json')
        if (raw['channel']!=ch or raw['bank']!=bank or raw['words']!=words or raw['repeated_words']!=words or
                raw['expected_generation']!=buffer['generation'] or raw['observed_generation']!=[buffer['generation']]):
            raise ValueError('Frozen raw data/generation differs')
        rows.append(dict(board_uid=uid,channel=ch,bank=bank,raw_file=buffer['file'],
                         raw_sha256=buffer['sha256'],generation=buffer['generation'],
                         **analyze_words(words,bank,window)))
    if seen!={(ch,bank) for ch in range(1,13) for bank in (0,1)}:raise ValueError('Incomplete 12x2 coverage')
    return dict(board_uid=uid,method=METHOD,source_acquisition_status='PASS',
                acquisition_status='COMPLETE',buffer_coherency='PASS' if all(r['coherency']=='PASS' for r in rows) else 'FAIL',
                analog_acceptance='NOT_EVALUATED',sample_window=window,
                phase_code='NOT_RECORDED_BY_SOURCE',code_unit='ADC count',
                scope='Finite frozen 4x-oversampled data/STR coherency; no transfer, linearity, noise or jitter acceptance',
                measured_utc=result['finished_utc'],channels=rows)

def export(source,destination,station,window):
    source=Path(source).resolve();destination=Path(destination).resolve()
    result=compute(source,window);cfg=b.read(station)
    if b.uid(cfg)!=result['board_uid']:raise ValueError('Configuration belongs to another board')
    if destination.is_relative_to(source):raise ValueError('Do not modify closed measurement')
    destination.mkdir(parents=True,exist_ok=False)
    shutil.copytree(source,destination/'source-measurement',ignore=shutil.ignore_patterns('jtag-work','__pycache__'))
    shutil.copy2(station,destination/'station.json')
    result['measurement_configuration']=cfg['measurement_configuration']
    b.write(destination/'coherency.json',result)
    columns=['board_uid','channel','bank','coherency','generation','selected_count','minimum_code','maximum_code','mean_code','stddev_code','unique_codes','error','raw_sha256']
    with (destination/'coherency.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=columns,extrasaction='ignore');writer.writeheader();writer.writerows(result['channels'])
    tools=destination/'offline-tools';tools.mkdir()
    for path in (Path(__file__),b.HERE/'board_session.py',b.HERE/'identity.py',b.HERE/'lease.py',Path(sys.modules['adc_decode'].__file__)):
        shutil.copy2(path,tools/path.name)
    b.write(destination/'files.sha256.json',b.files(destination))
    return dict(path=str(destination),buffer_coherency=result['buffer_coherency'],channels=len(result['channels']),analog_acceptance='NOT_EVALUATED')

def verify(root):
    root=Path(root).resolve()
    if b.read(root/'files.sha256.json')!=b.files(root):raise ValueError('Analysis modified')
    original=b.read(root/'coherency.json');new=compute(root/'source-measurement',original['sample_window'])
    new['measurement_configuration']=b.read(root/'station.json')['measurement_configuration']
    # JSON object keys are strings (native decoder interval keys are integers).
    if json.loads(json.dumps(new))!=original:raise ValueError('Offline recomputation differs')
    return dict(board_uid=new['board_uid'],integrity='PASS',buffer_coherency=new['buffer_coherency'],analog_acceptance='NOT_EVALUATED')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('source','out','station','verify'):p.add_argument('--'+key,type=Path)
    p.add_argument('--window',choices=['before-str','str-rise'],default='before-str')
    a=p.parse_args()
    if a.verify:result=verify(a.verify)
    else:
        if not a.source or not a.out or not a.station:p.error('--source, --out and --station required')
        result=export(a.source,a.out,a.station,a.window)
    print(json.dumps(result,indent=2))
