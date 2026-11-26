#!/usr/bin/env python3
"""Identity-bound, read-only XC2C128 NVM/SRAM inventory using existing adapters.

ISC reads temporarily suspend normal CPLD operation. Exit returns every CPLD to
functional mode. No erase, programming, SRAM writes, FPGA load or clock changes.
Readback uniformity is not proof of an erased/unprotected/defective device.
"""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import uuid
import board_session as b
from identity import board_uid


BITS=752
ROWS=82

def parse(text,marker):
    if marker not in text:raise ValueError('Missing completed readback marker')
    matches=re.findall(r'^ARRAY (\d+) ([AB]) (\d+) ([0-9a-fA-F]+)$',text,re.M)
    expected={(ch,p,row) for ch in range(1,13) for p in 'AB' for row in range(ROWS)}
    values={}
    for ch,p,row,value in matches:
        key=(int(ch),p,int(row))
        if key in values:raise ValueError('Duplicate CPLD readback row')
        word=int(value,16)
        if word >= 1<<BITS:raise ValueError('CPLD readback row exceeds752bits')
        values[key]=word
    if set(values)!=expected:raise ValueError('Incomplete CPLD readback')
    usercodes={ch:[] for ch in range(1,13)}
    for ch,value in re.findall(r'^USERCODE (\d+) ([0-9a-fA-F]{8})$',text,re.M):
        if int(ch) not in usercodes:raise ValueError('Unexpected CPLD channel')
        usercodes[int(ch)].append(value.lower())
    result=[]
    for ch in range(1,13):
        a=[values[ch,'A',row] for row in range(ROWS)]
        if a != [values[ch,'B',row] for row in range(ROWS)]:raise ValueError('CPLD two-pass mismatch')
        if len(usercodes[ch])!=2 or len(set(usercodes[ch]))!=1:raise ValueError('CPLD USERCODE missing/inconsistent')
        logical=a[:80]
        pattern='all_ones' if all(v==(1<<BITS)-1 for v in logical) else 'all_zero' if not any(logical) else 'nonuniform'
        result.append(dict(channel=ch,usercode=usercodes[ch][0],rows=ROWS,row_bits=BITS,
                           array_sha256=hashlib.sha256(b''.join(v.to_bytes(94,'big') for v in a)).hexdigest(),
                           logic_rows_pattern=pattern,logic_rows_set_bits=sum(v.bit_count() for v in logical),
                           logic_rows_total_bits=80*BITS,two_pass_match=True))
    return result


def run(cfg,root):
    from boundary import physical_identity
    from station import jtag_command
    uid=b.uid(cfg)
    out=Path(root).resolve()/uid/'setup'/(datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-cpld-inventory-'+uuid.uuid4().hex[:8]);out.mkdir(parents=True,exist_ok=False)
    b.write(out/'station.json',cfg)
    sources=out/'sources';sources.mkdir()
    tools=b.PM/'adc/tools'
    for source in [Path(__file__),b.HERE/'boundary.py',b.HERE/'board_session.py',b.HERE/'station.py',b.HERE/'lease.py',b.HERE/'identity.py',b.HERE/'identity.tcl',*[tools/n for n in ('read_cplds.tcl','read_sram.tcl','cpld.tcl','common.tcl')]]:
        shutil.copy2(source,sources/source.name)
    r=dict(board_uid=uid,test='cpld-readonly-inventory',channel=None,status='ERROR',started_utc=b.now(),
           nonvolatile_writes=False,cpld_sram_writes=False,fpga_programming=False,clock_changes=False,
           method='pm12-cpld-double-read-v1',scope='Readback inventory only; installed firmware function/security/blankness not inferred')
    def save():b.write(out/'result.json',r)
    try:
        with b.locks(cfg):
            r['identity_before']=physical_identity(cfg,out/'identity-before');save()
            local=dict(cfg,jtag_workspace=str(out/'jtag-work'))
            with jtag_command(local,out) as prefix:
                def command(name,script,args,timeout=300):
                    cmd=prefix+['-mode','batch','-nolog','-nojournal','-notrace','-source',str(script),'-tclargs',*args]
                    r.setdefault('commands',[]).append(cmd);save()
                    with (out/(name+'.log')).open('w') as log:subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=timeout)
                    return (out/(name+'.log')).read_text()
                args=[cfg['jtag_cable'],cfg.get('hw_server','localhost:3121'),'unused','0']
                try:
                    for name,script,marker in [('nv-before','read_cplds.tcl','CPLD_READ_PASS'),('sram','read_sram.tcl','CPLD_SRAM_READ_PASS'),('nv-after','read_cplds.tcl','CPLD_READ_PASS')]:
                        r[name]=parse(command(name,tools/script,args),marker);save()
                    r['nvm_readback_unchanged']=r['nv-before']==r['nv-after']
                    if not r['nvm_readback_unchanged']:raise ValueError('CPLD NVM observation changed across reads')
                finally:
                    # Check the physical FPGA again before any mode-return action.
                    text=command('identity-before-mode-return',b.HERE/'identity.tcl',args[:2],120)
                    match=re.search(r'^FIT_DNA (\S+)$',text,re.M)
                    if not match or board_uid(match[1])!=uid:raise ValueError('Wrong/unknown DNA; mode return inhibited')
                    script=out/'return-functional.tcl'
                    script.write_text('source '+str(tools/'common.tcl')+'\npm12_open\nsource '+str(tools/'cpld.tcl')+'\nfor {set ch 1} {$ch<=12} {incr ch} {cpld_ir $ch 192}\nscan_ir_hw_jtag 102 -tdi 3fffffffffffffffffffffffff\npm12_close\nputs "CPLD_FUNCTIONAL_MODE_RETURNED"\nexit\n')
                    text=command('return-functional',script,args,120)
                    r['functional_mode_returned']='CPLD_FUNCTIONAL_MODE_RETURNED' in text
                    if not r['functional_mode_returned']:raise ValueError('No functional-mode return acknowledgement')
            r['identity_after']=physical_identity(cfg,out/'identity-after');r['status']='COMPLETE'
    except BaseException as error:r['error']=repr(error)
    finally:
        r['finished_utc']=b.now();save();b.write(out/'files.sha256.json',b.files(out))
    print(json.dumps({'path':str(out),'status':r['status'],'nvm_readback_unchanged':r.get('nvm_readback_unchanged'),
                      'nv':r.get('nv-before'),'sram':r.get('sram'),'error':r.get('error')},indent=2))
    return r


def verify(out):
    out=Path(out).resolve();record=b.read(out/'result.json');cfg=b.read(out/'station.json')
    if b.read(out/'files.sha256.json')!=b.files(out):raise ValueError('Inventory evidence modified')
    if b.uid(cfg)!=record['board_uid']:raise ValueError('Inventory UID/configuration mismatch')
    for key in ('identity_before','identity_after'):
        if record.get(key) and record[key]['uid']!=record['board_uid']:raise ValueError('Mixed hardware identities')
    if record['status']=='COMPLETE':
        for name,marker in [('nv-before','CPLD_READ_PASS'),('sram','CPLD_SRAM_READ_PASS'),('nv-after','CPLD_READ_PASS')]:
            if parse((out/(name+'.log')).read_text(),marker)!=record[name]:
                raise ValueError('Raw inventory differs from summary: '+name)
        if record['nv-before']!=record['nv-after'] or not record.get('nvm_readback_unchanged'):
            raise ValueError('NVM readback changed')
        if not record.get('functional_mode_returned') or 'CPLD_FUNCTIONAL_MODE_RETURNED' not in (out/'return-functional.log').read_text():
            raise ValueError('Functional mode return not verified')
    return dict(board_uid=record['board_uid'],integrity='PASS',acquisition_status=record['status'],
                acceptance='NOT_EVALUATED',note='Array uniformity does not establish blankness, security state or valid functional firmware')


def export(out,destination):
    import csv
    out=Path(out).resolve();validation=verify(out);record=b.read(out/'result.json')
    destination=Path(destination).resolve()
    if destination.is_relative_to(out):raise ValueError('Export must not modify closed inventory')
    destination.mkdir(parents=True,exist_ok=False)
    if record['status']!='COMPLETE':raise ValueError('Incomplete inventory; raw evidence retained')
    rows=[]
    for nv,sram in zip(record['nv-before'],record['sram']):
        if nv['channel']!=sram['channel']:raise ValueError('NVM/SRAM channel mismatch')
        rows.append(dict(board_uid=record['board_uid'],channel=nv['channel'],usercode=nv['usercode'],
                         nv_pattern=nv['logic_rows_pattern'],sram_pattern=sram['logic_rows_pattern'],
                         nv_array_sha256=nv['array_sha256'],sram_array_sha256=sram['array_sha256'],
                         installed_firmware='NOT_VERIFIED',acquisition_status='COMPLETE'))
    b.write(destination/'inventory.json',dict(validation=validation,channels=rows,
            source=str(out),source_manifest_sha256=b.sha(out/'files.sha256.json')))
    with (destination/'inventory.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    tools=destination/'offline-tools';tools.mkdir()
    for filename in ('cpld_inventory.py','board_session.py','identity.py','lease.py'):
        shutil.copy2(b.HERE/filename,tools/filename)
    b.write(destination/'files.sha256.json',b.files(destination))
    return validation


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--station',type=Path);p.add_argument('--root',type=Path)
    p.add_argument('--verify',type=Path);p.add_argument('--export',type=Path)
    a=p.parse_args()
    if a.verify:
        print(json.dumps(export(a.verify,a.export) if a.export else verify(a.verify),indent=2))
    else:
        if not a.station or not a.root:p.error('--station and --root are required for acquisition')
        raise SystemExit(0 if run(b.read(a.station),a.root)['status']=='COMPLETE' else 1)
