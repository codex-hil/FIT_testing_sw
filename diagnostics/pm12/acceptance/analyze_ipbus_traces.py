#!/usr/bin/env python3
"""Account for parent and child native IPbus traces, including failed startup.

Uses ipbus_trace.summarize for every stream. Counts are application socket
events, not a wire capture, packet-loss fraction, BER or acceptance criterion.
"""
import argparse
import csv
import json
from pathlib import Path
import shutil
import board_session as b
from ipbus_trace import summarize


def stream_summary(path):
    summary=summarize(path);opened=set();closed=set();peers=set()
    with Path(path).open() as stream:
        for line in stream:
            row=json.loads(line)
            if row['direction']=='open':
                opened.add(row['connection']);peers.add(str(row.get('peer')))
            if row['direction']=='close':closed.add(row['connection'])
    return dict(counts=summary,unclosed_connections=len(opened-closed),peers=sorted(peers))


def compute(root,rows):
    values=[];totals=None
    for row in rows:
        item=stream_summary(Path(root)/row['file'])
        values.append(dict(row,**item))
        if totals is None:totals={key:0 for key in item['counts']}
        for key,value in item['counts'].items():totals[key]+=value
    return dict(streams=values,totals=totals or {},unclosed_connections=sum(row['unclosed_connections'] for row in values))


def analyze(batch,session,out):
    batch=Path(batch).resolve();record=b.read(batch/'result.json');cfg=b.read(batch/'station.json')
    if b.uid(cfg)!=record['board_uid'] or record['status']=='RUNNING' or not record.get('finished_utc') or not record.get('plan'):raise ValueError('Expected closed UID-bound Ethernet batch')
    if b.read(batch/'files.sha256.json')!=b.files(batch):raise ValueError('Batch evidence modified')
    paths=[]
    if (batch/'ipbus-udp.jsonl').is_file():paths.append(('parent',batch/'ipbus-udp.jsonl'))
    if session is not None:
        directory,state,_=b.load_session(session);b.verify(directory)
        if state['board_uid']!=record['board_uid'] or Path(record.get('session','missing')).name!=directory.name:raise ValueError('Trace session not selected by this batch')
        paths += [('session/'+str(path.relative_to(directory)),path) for path in sorted(directory.glob('measurements/*/ipbus-traces/**/*.jsonl'))]
    elif record.get('session'):raise ValueError('Explicit session required to include child traces')
    out=Path(out).resolve()
    if out.is_relative_to(batch) or (session is not None and out.is_relative_to(Path(session).resolve())):raise ValueError('Output must be outside closed inputs')
    out.mkdir(parents=True,exist_ok=False);rows=[]
    for index,(label,path) in enumerate(paths):
        dest=out/'raw-traces'/f'{index:05d}.jsonl';dest.parent.mkdir(exist_ok=True);shutil.copy2(path,dest)
        rows.append(dict(label=label,file=str(dest.relative_to(out)),original=str(path),sha256=b.sha(path)))
    result=dict(board_uid=record['board_uid'],status='COMPLETE',batch_acquisition=record['status'],
                scope='All native parent/child socket events, including explicit startup failures; no loss/BER inference or automatic acceptance',
                **compute(out,rows))
    b.write(out/'result.json',result);shutil.copy2(batch/'result.json',out/'source-batch.json');shutil.copy2(batch/'station.json',out/'station.json')
    if session is not None:shutil.copy2(Path(session)/'session.json',out/'source-session.json')
    tools=out/'offline-tools';tools.mkdir()
    for name in ('analyze_ipbus_traces.py','ipbus_trace.py','board_session.py','identity.py','lease.py'):shutil.copy2(Path(__file__).with_name(name),tools/name)
    with (out/'streams.csv').open('w',newline='') as stream:
        columns=['label','file','unclosed_connections',*result['totals']];writer=csv.DictWriter(stream,fieldnames=columns);writer.writeheader()
        for row in result['streams']:writer.writerow(dict(label=row['label'],file=row['file'],unclosed_connections=row['unclosed_connections'],**row['counts']))
    b.write(out/'files.sha256.json',b.files(out));return verify(out)


def verify(root):
    root=Path(root).resolve();result=b.read(root/'result.json')
    if b.read(root/'files.sha256.json')!=b.files(root):raise ValueError('Trace analysis modified')
    if b.uid(b.read(root/'station.json'))!=result['board_uid'] or b.read(root/'source-batch.json')['board_uid']!=result['board_uid']:raise ValueError('Mixed trace board identities')
    rows=[]
    for row in result['streams']:
        if not (root/row['file']).resolve().is_relative_to(root):raise ValueError('Trace path escapes analysis')
        if b.sha(root/row['file'])!=row['sha256']:raise ValueError('Raw trace checksum differs')
        rows.append({key:row[key] for key in ('label','file','original','sha256')})
    if dict(result,**compute(root,rows))!=result:raise ValueError('Raw trace accounting differs')
    return dict(board_uid=result['board_uid'],integrity='PASS',batch_acquisition=result['batch_acquisition'],totals=result['totals'],
                unclosed_connections=result['unclosed_connections'],scope=result['scope'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--batch',type=Path);parser.add_argument('--session',type=Path);parser.add_argument('--out',type=Path);parser.add_argument('--verify',type=Path);args=parser.parse_args()
    if args.verify:result=verify(args.verify)
    else:
        if not args.batch or not args.out:parser.error('--batch and --out required')
        result=analyze(args.batch,args.session,args.out)
    print(json.dumps(result,indent=2))
