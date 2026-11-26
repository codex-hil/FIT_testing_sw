#!/usr/bin/env python3
"""Explicit UID/SHA-authorized all12 CPLD provisioning; no retries or rollback.

Native vendor verification plus independent double-pass JEDEC fuse comparison.
No FPGA/MCU programming or clock changes. Raw data support offline verification.
"""
import argparse
import datetime
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import uuid
import board_session as b
import cpld_inventory as inventory
import cpld_candidate as candidate
sys.path.insert(0,str(b.PM/'adc/tools'))
import jedlib
from make_rows import mapped_rows,DEFAULT_MAP

def compare(text,marker,jed,mapping):
    summary=inventory.parse(text,marker)
    rows,masks=mapped_rows(jedlib.read(jed)['fuses'],mapping)
    raw={(int(ch),int(row)):int(value,16) for ch,p,row,value in
         re.findall(r'^ARRAY (\d+) ([AB]) (\d+) ([0-9a-fA-F]+)$',text,re.M) if p=='A'}
    return [dict(channel=ch['channel'],checked_fuses=sum(m.bit_count() for m in masks),
                 mismatched_fuses=sum(((raw[ch['channel'],r]^v)&m).bit_count()
                                      for r,(v,m) in enumerate(zip(rows,masks))),
                 array_sha256=ch['array_sha256']) for ch in summary]

def verify(out):
    out=Path(out).resolve();r=b.read(out/'result.json')
    if b.read(out/'files.sha256.json')!=b.files(out):raise ValueError('Provisioning evidence modified')
    for key,marker in [('nv-after','CPLD_READ_PASS'),('sram-after','CPLD_SRAM_READ_PASS')]:
        if key in r:
            observed=compare((out/(key+'.log')).read_text(),marker,out/'proposal/adc_mux_normal20.jed',out/'sources/xc2c128.map')
            if observed!=r[key]:raise ValueError('Raw/summary mismatch: '+key)
    if r['status']=='COMPLETE':
        if any(c['mismatched_fuses'] for key in ('nv-after','sram-after') for c in r[key]):raise ValueError('Readback differs from approved JEDEC')
        if any(r[k]['uid']!=r['board_uid'] for k in ('identity_before','identity_after')):raise ValueError('Wrong identity')
        if not r.get('functional_mode_returned'):raise ValueError('Functional return missing')
        if 'NATIVE_EXECUTE_PASS' not in (out/'program.log').read_text():raise ValueError('Vendor verification missing')
    return dict(board_uid=r['board_uid'],integrity='PASS',acquisition=r['status'],
                firmware_verification=r.get('firmware_verification','NOT_VERIFIED'),analog_acceptance='NOT_EVALUATED')

def run(cfg,proposal,root,approved_uid,approved_sha):
    from boundary import physical_identity
    from station import jtag_command
    from identity import board_uid
    uid=b.uid(cfg);proposal=Path(proposal).resolve()
    candidate.verify(proposal);p=b.read(proposal/'candidate.json')
    if approved_uid!=uid or p['board_uid']!=uid or approved_sha!=p['jed_sha256'] or p['target_channels']!=list(range(1,13)):
        raise ValueError('Authorization must match UID, JEDEC hash and all12 targets')
    out=Path(root).resolve()/uid/'setup'/(datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-cpld-program-'+uuid.uuid4().hex[:8])
    out.mkdir(parents=True,exist_ok=False);shutil.copytree(proposal,out/'proposal')
    b.write(out/'station.json',cfg)
    sources=out/'sources';sources.mkdir();tools=b.PM/'adc/tools'
    names=['cpld_inventory.py','cpld_candidate.py','board_session.py','identity.py','identity.tcl','lease.py','station.py','boundary.py']
    for source in [Path(__file__),*[b.HERE/n for n in names],*[tools/n for n in ('common.tcl','cpld.tcl','execute_native.tcl','read_cplds.tcl','read_sram.tcl','jedlib.py','make_rows.py')],DEFAULT_MAP]:
        shutil.copy2(source,sources/source.name)
    r=dict(board_uid=uid,status='ERROR',started_utc=b.now(),method='pm12-authorized-cpld-program-v1',
           approved_uid=approved_uid,approved_jed_sha256=approved_sha,
           authorization='Owner explicitly approved this proposal for all12 CPLDs in this conversation',
           programming_attempted=False,fpga_programming=False,clock_changes=False,mcu_programming=False)
    def save():b.write(out/'result.json',r)
    save()
    try:
        with b.locks(cfg):
            r['identity_before']=physical_identity(cfg,out/'identity-before');save()
            local=dict(cfg,jtag_workspace=str(out/'jtag-work'))
            with jtag_command(local,out) as prefix:
                def command(name,script,marker,args=None,timeout=300):
                    args=args or [cfg['jtag_cable'],cfg.get('hw_server','localhost:3121'),'unused','0']
                    cmd=prefix+['-mode','batch','-nolog','-nojournal','-notrace','-source',str(script),'-tclargs',*args]
                    r.setdefault('commands',[]).append(cmd);save();print(name,flush=True)
                    with (out/(name+'.log')).open('w') as log:
                        subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=timeout)
                    text=(out/(name+'.log')).read_text()
                    if marker not in text:raise ValueError('Missing '+marker)
                    return text
                def dna_guard(name):
                    text=command(name,sources/'identity.tcl','FIT_DNA',args=[cfg['jtag_cable'],cfg.get('hw_server','localhost:3121')])
                    match=re.search(r'^FIT_DNA (\S+)$',text,re.M)
                    if not match or board_uid(match[1])!=uid:raise ValueError('DNA differs; write/mode return inhibited')
                try:
                    r['nv-before']=inventory.parse(command('nv-before',sources/'read_cplds.tcl','CPLD_READ_PASS'),'CPLD_READ_PASS');save()
                    dna_guard('identity-before-write')
                    if b.sha(out/'proposal/program-vendor.tcl')!=p['files']['program-vendor.tcl']:raise ValueError('Vendor vectors changed')
                    r['programming_attempted']=True;save()
                    command('program',sources/'execute_native.tcl','NATIVE_EXECUTE_PASS',
                            args=[cfg['jtag_cable'],cfg.get('hw_server','localhost:3121'),str(out/'proposal/program-vendor.tcl'),'0'],timeout=600)
                    for name,script,marker in [('nv-after','read_cplds.tcl','CPLD_READ_PASS'),('sram-after','read_sram.tcl','CPLD_SRAM_READ_PASS')]:
                        text=command(name,sources/script,marker)
                        r[name]=compare(text,marker,out/'proposal/adc_mux_normal20.jed',sources/'xc2c128.map');save()
                    if any(c['mismatched_fuses'] for key in ('nv-after','sram-after') for c in r[key]):raise ValueError('Readback differs from approved JEDEC; no retry/rollback')
                    r['firmware_verification']='PASS';save()
                finally:
                    dna_guard('identity-before-mode-return')
                    script=out/'return-functional.tcl'
                    script.write_text('source '+str(sources/'common.tcl')+'\npm12_open\nsource '+str(sources/'cpld.tcl')+'\nfor {set ch 1} {$ch<=12} {incr ch} {cpld_ir $ch 192}\nscan_ir_hw_jtag 102 -tdi 3fffffffffffffffffffffffff\npm12_close\nputs "CPLD_FUNCTIONAL_MODE_RETURNED"\nexit\n')
                    command('return-functional',script,'CPLD_FUNCTIONAL_MODE_RETURNED')
                    r['functional_mode_returned']=True;save()
            r['identity_after']=physical_identity(cfg,out/'identity-after');r['status']='COMPLETE'
    except BaseException as error:r['error']=repr(error)
    finally:r['finished_utc']=b.now();save();b.write(out/'files.sha256.json',b.files(out))
    print(json.dumps(dict(path=str(out),status=r['status'],firmware_verification=r.get('firmware_verification'),error=r.get('error')),indent=2))
    return r

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('station','proposal','root','verify'):parser.add_argument('--'+name,type=Path)
    parser.add_argument('--approve-uid');parser.add_argument('--approve-jed-sha256')
    a=parser.parse_args()
    if a.verify:print(json.dumps(verify(a.verify),indent=2))
    else:
        if not all((a.station,a.proposal,a.root,a.approve_uid,a.approve_jed_sha256)):parser.error('Station, proposal, root and explicit UID/SHA approval are required')
        raise SystemExit(0 if run(b.read(a.station),a.proposal,a.root,a.approve_uid,a.approve_jed_sha256)['status']=='COMPLETE' else 1)
