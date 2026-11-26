#!/usr/bin/env python3
"""Prepare and run a bounded Ethernet batch using the qualified LPM fixture.

Preflight is read-only. Run requires explicit temporary Kasli clock-bypass
authorization; always restore both original SRAM images and saved clock path.
No CPLD/MCU/flash programming, PM12 PLL changes or divider retuning.
"""
import argparse
from contextlib import contextmanager
import datetime
import json
import os
from pathlib import Path
import re
import shutil
import signal
import socket
import subprocess
import sys
import uuid
import board_session as b
import link_profile

PM_RESTORE=Path('/home/codex-hil/fit-bringup/gateware/pm12_ipbus_adc/build/pm12_ipbus_adc.bit')
KASLI_RESTORE=Path('/srv/codex-hil-nvme/pm12-cfd-four-20261110/kasli-qualified/gate_phase_qualified.bit')
RESTORE_HASHES={'pm-restore':'d4026ffe30109672224951a61c43d0d6b0b5272bf9b22c9ec0d4cfc5e4ea199d',
                'kasli-restore':'a71a08a258620b0e5a52c5d03aefd8c69040c9d15e8de6391c484ac182b7173b'}
BASELINE={'0x100':0,'0x120':0,'0x138':4096,'0x144':0,'0x180':0xffffffff}

@contextmanager
def deferred_cancellation():
    state={'signal':None}
    def cancel(signum,frame):state['signal']=signum
    previous={s:signal.signal(s,cancel) for s in (signal.SIGINT,signal.SIGTERM)}
    try:yield state
    finally:
        for sig,handler in previous.items():signal.signal(sig,handler)

def directory(root,uid,label):
    out=Path(root).resolve()/uid/'setup'/(datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+label+'-'+uuid.uuid4().hex[:8])
    out.mkdir(parents=True,exist_ok=False);return out

def prepare(station,profile,root):
    cfg=link_profile.apply(b.read(station),b.read(profile));uid=b.uid(cfg)
    out=directory(root,uid,'ethernet-plan');b.write(out/'station.json',cfg)
    artifacts=out/'artifacts';artifacts.mkdir()
    p=cfg['link_profile'];q=b.read(p['kasli_qualification'])
    inputs={'pm-lpm':(Path(p['pm_bitstream']),p['pm_bit_sha256']),
            'kasli-lpm':(Path(q['bitstream']),p['kasli_bit_sha256']),
            'pm-restore':(PM_RESTORE,RESTORE_HASHES['pm-restore']),
            'kasli-restore':(KASLI_RESTORE,RESTORE_HASHES['kasli-restore'])}
    records={}
    for name,(path,sha) in inputs.items():
        if b.sha(path)!=sha:raise ValueError('Artifact differs: '+name)
        dest=artifacts/(name+'.bit');shutil.copy2(path,dest)
        records[name]=dict(path=str(dest.relative_to(out)),sha256=sha,source=str(path))
    for name in ('qualification','kasli_qualification'):shutil.copy2(p[name],artifacts/(name+'.json'))
    tools=out/'sources';tools.mkdir()
    runtime_sources={}
    for path in [Path(__file__),b.HERE/'ipbus_trace.py',b.HERE/'board_session.py',b.HERE/'boundary.py',b.HERE/'station.py',b.HERE/'identity.py',b.HERE/'identity.tcl',b.HERE/'lease.py',b.HERE/'transport_check.py',b.HERE/'link_profile.py',b.PM/'test_board.py',b.PM/'adc/tools/common.tcl',b.PM/'adc/tools/load_fpga.tcl',b.PM/'ipbus_adc/client.py',b.PM/'ipbus_adc/adc_decode.py',*[Path(cfg['kasli_root'])/'host'/name for name in ('lhc_reference.py','device.py','hardware_test.py')],*[Path(cfg['console_tools'])/name for name in ('pm12_console_regression.py','pm12_power.py')],Path('/home/codex-hil/lab-instruments/tools/pm12-eye-scan/load_diagnostic.py')]:
        shutil.copy2(path,tools/path.name)
        runtime_sources[str(path.resolve())]=b.sha(path)
    plan=dict(schema=1,board_uid=uid,artifacts=records,kasli_usb_location='1-6.2',
              kasli_idcode='13636093',baseline_registers=BASELINE,
              external_stimulation=False,clock_operation='Temporary Kasli Si5324 CKIN1 bypass and SFP1/SFP2 enable, using existing host.lhc_reference.lhc_bypass; saved registers restored; no divider or PM12 PLL changes',
              data_path='Host Ethernet/IPbus -> Kasli SFP2 LAN / SFP1 custom-rate link -> PM12; UART/JTAG for setup and identity only',
              restoration='Original PM12 and Kasli volatile SRAM images; saved Si/PCA/mux state; do not modify approved CPLDs',
              created_utc=b.now(),source_station=str(Path(station).resolve()),source_station_sha256=b.sha(station))
    plan['runtime_sources']=runtime_sources
    b.write(out/'plan.json',plan);b.write(out/'files.sha256.json',b.files(out));print(out);return out

def validate(planroot):
    root=Path(planroot).resolve()
    if b.read(root/'files.sha256.json')!=b.files(root):raise ValueError('Plan modified')
    p=b.read(root/'plan.json');cfg=b.read(root/'station.json')
    if p['board_uid']!=b.uid(cfg):raise ValueError('Plan/config UID differs')
    for item in p['artifacts'].values():
        if b.sha(root/item['path'])!=item['sha256']:raise ValueError('Plan artifact differs')
    return root,p,cfg

def verify(out):
    from ipbus_trace import summarize
    out=Path(out).resolve();r=b.read(out/'result.json')
    if b.read(out/'files.sha256.json')!=b.files(out):raise ValueError('Batch evidence modified')
    if b.uid(b.read(out/'station.json'))!=r['board_uid']:raise ValueError('Wrong batch UID')
    udp=summarize(out/'ipbus-udp.jsonl') if (out/'ipbus-udp.jsonl').exists() else None
    if r.get('udp_summary') and udp!=r['udp_summary']:raise ValueError('Raw UDP counts differ')
    return dict(board_uid=r['board_uid'],integrity='PASS',acquisition=r['status'],udp_summary=udp,
                note='Integrity is not analog acceptance; preflight timeout remains an error observation')

def dependencies(cfg):
    sys.path[:0]=['/home/codex-hil/lab-instruments',cfg['kasli_root']]
    from station import load_dependencies
    load_dependencies(cfg)
    from host.device import Device
    class Bridge(Device):
        def identify(self):
            if (self.read(0),self.read(4),self.read(0x13c),self.read(0x140))!=(0x52504831,0x10002,0x42524731,0x48444d31):raise ValueError('Unexpected Kasli bridge image')
        def write(self,address,value):
            if address!=0x120 or value not in (0,1):raise ValueError('Only bridge forwarding control permitted')
            super().write(address,value)
    return Bridge

def preflight(planroot,root):
    planroot,p,cfg=validate(planroot);out=directory(root,b.uid(cfg),'ethernet-preflight')
    b.write(out/'station.json',cfg)
    r=dict(board_uid=b.uid(cfg),status='ERROR',started_utc=b.now(),hardware_writes=False)
    try:
        Bridge=dependencies(cfg)
        from boundary import physical_identity
        from host.hardware_test import identify
        from client import Client
        from ipbus_trace import record
        with b.locks(cfg):
            r['identity']=physical_identity(cfg,out/'physical-identity')
            r['kasli_usb']=identify()
            if Path(r['kasli_usb']['sysfs']).name!=p['kasli_usb_location']:raise ValueError('Kasli USB location changed')
            d=Bridge()
            try:r['kasli_registers']={hex(a):d.read(a) for a in (0x100,0x120,0x138,0x144,0x180)}
            finally:d.close()
            # No discovery writes or forwarding enable during preflight.
            with record(out/'ipbus-udp.jsonl'):
                import client
                c=client.Client();c.s.settimeout(.25)
                try:r['ipbus_identity']=c.transact(0,0,count=3)
                except Exception as error:r['ipbus_error']=repr(error)
                finally:c.close()
            r['status']='COMPLETE'
    except BaseException as error:r['error']=repr(error)
    finally:
        from ipbus_trace import summarize
        if (out/'ipbus-udp.jsonl').exists():r['udp_summary']=summarize(out/'ipbus-udp.jsonl')
        r['finished_utc']=b.now();b.write(out/'result.json',r);b.write(out/'files.sha256.json',b.files(out))
    print(json.dumps(dict(path=str(out),**r),indent=2));return r

def run(planroot,root,allow_clock_bypass):
    if not allow_clock_bypass:raise ValueError('Explicit temporary Kasli clock-bypass authorization required')
    planroot,p,cfg=validate(planroot)
    for path,sha in p['runtime_sources'].items():
        if b.sha(path)!=sha:raise ValueError('Runtime source changed since plan: '+path)
    if socket.gethostname()!='greg-OptiPlex-3070':raise ValueError('Hardware belongs on owning Optiplex')
    out=directory(root,b.uid(cfg),'ethernet-batch');b.write(out/'station.json',cfg)
    r=dict(board_uid=b.uid(cfg),status='RUNNING',started_utc=b.now(),plan=str(planroot),plan_manifest_sha256=b.sha(planroot/'files.sha256.json'),
           temporary_clock_bypass_authorized=True,external_stimulation=False,pm_changed=False,kasli_changed=False)
    def save():b.write(out/'result.json',r)
    save();Bridge=dependencies(cfg)
    from boundary import physical_identity
    from station import console
    from pm12_console_regression import capture
    from host.hardware_test import identify
    from host.lhc_reference import lhc_bypass
    from labinstruments.eye_pm12_leases import ENV as EYE_ENV,LOCKS
    from ipbus_trace import record
    from transport_check import run as transport
    loader=Path('/home/codex-hil/lab-instruments/tools/pm12-eye-scan/load_diagnostic.py')
    def bit(name):return planroot/p['artifacts'][name]['path']
    def load_pm(name,fds):
        command=[cfg['python'],str(loader),'--station',str(out/'station.json'),'--fit-root',str(b.PM.parents[1]),'--target-uid',b.uid(cfg),'--bit',str(bit(name)),'--sha256',p['artifacts'][name]['sha256'],'--output',str(out/name)]
        with (out/(name+'.log')).open('w') as log:subprocess.run(command,pass_fds=fds,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=600)
        item=b.read(out/name/'load-result.json')
        if item['status']!='SRAM_LOAD_ACKNOWLEDGED':raise ValueError('PM SRAM load not acknowledged')
        r[name]=item;save()
    def load_kasli(name):
        command=['/home/codex-hil/kasli-diot-bringup/tools/openocd/bin/openocd','-f','/home/codex-hil/kasli-diot-bringup/tools/board.cfg','-c','adapter usb location '+p['kasli_usb_location']+'; init; irscan xc7.tap 0x09; set id [drscan xc7.tap 32 0]; if {$id ne "'+p['kasli_idcode']+'"} {error "Wrong FPGA"}; pld load 0 {'+str(bit(name))+'}; set stat [virtex2 read_stat 0]; echo CFGSTAT=$stat; irscan xc7.tap 0x3f; shutdown']
        proc=subprocess.run(command,capture_output=True,text=True,timeout=90);text=proc.stdout+proc.stderr;(out/(name+'.log')).write_text(text)
        match=re.search(r'CFGSTAT=virtex2 status register: 0x([0-9a-fA-F]+)',text)
        if proc.returncode or not match or int(match[1],16)&0x4010!=0x4010:raise ValueError('Kasli SRAM load not acknowledged')
        r[name]=dict(sha256=p['artifacts'][name]['sha256'],load_ack=True);save()
    try:
        with deferred_cancellation() as cancellation,b.locks(cfg) as fds:
            inherited=json.loads(os.environ[b.ENV]);previous=os.environ.get(EYE_ENV)
            os.environ[EYE_ENV]=json.dumps({n:inherited[str(Path.home()/'.cache'/(n+'.lock'))] for n in LOCKS})
            try:
                r['identity_before']=physical_identity(cfg,out/'identity-before');r['kasli_usb']=identify();save()
                if Path(r['kasli_usb']['sysfs']).name!=p['kasli_usb_location']:raise ValueError('Wrong Kasli USB')
                d=Bridge()
                try:r['baseline_registers']={hex(a):d.read(a) for a in (0x100,0x120,0x138,0x144,0x180)}
                finally:d.close()
                if r['baseline_registers']!=p['baseline_registers']:raise ValueError('Baseline state changed; no automatic takeover')
                with lhc_bypass(r,enable_sfp2=True):
                    try:
                        if cancellation['signal'] is not None:raise InterruptedError('Cancelled before fixture load')
                        r['kasli_changed']=True;save();load_kasli('kasli-lpm')
                        r['pm_changed']=True;save();load_pm('pm-lpm',fds)
                        with console(cfg) as uart:
                            r['console_lpm']=capture(uart,'RS');r['pll_observation']=capture(uart,'@PLL')
                        if 'PRIMARY' not in r['console_lpm']['reply'] or 'PLL LOCKED' not in r['console_lpm']['reply']:raise ValueError('PM reference not PRIMARY/locked')
                        with record(out/'ipbus-udp.jsonl'):
                            import client
                            d=Bridge()
                            try:
                                d.write(0x120,1)
                                c=client.Client();c.s.settimeout(.25)
                                try:
                                    r['discovery']=[]
                                    for i in range(3):
                                        try:row=dict(index=i,reply=c.transact(0,0,count=3))
                                        except Exception as error:row=dict(index=i,error=repr(error))
                                        r['discovery'].append(row);save()
                                finally:c.close()
                                expected=[0x504d1202,0x10002,int(cfg['expected_build_id'],16)]
                                if any(x.get('reply')!=expected for x in r['discovery'][-2:]):raise ValueError('Explicit discovery failed')
                                if cancellation['signal'] is not None:raise InterruptedError('Cancelled before session')
                                session=b.begin(out/'station.json',root);r['session']=str(session);save()
                                r['transport']=transport(session);r['session_integrity']=b.verify(session);save()
                                if r['transport']['status']!='PASS':raise ValueError('Transport acquisition failed; rejected raw buffers retained')
                            finally:
                                d.write(0x120,0);d.close()
                    except BaseException as error:
                        r['measurement_error']=repr(error);save()
                    finally:
                        for name,changed,load in [('pm-restore','pm_changed',lambda:load_pm('pm-restore',fds)),('kasli-restore','kasli_changed',lambda:load_kasli('kasli-restore'))]:
                            if r[changed]:
                                try:load();r[name+'-verified']=True
                                except BaseException as error:r[name+'-error']=repr(error)
                                save()
                r['identity_after']=physical_identity(cfg,out/'identity-after')
                d=Bridge()
                try:r['final_registers']={hex(a):d.read(a) for a in (0x100,0x120,0x138,0x144,0x180)}
                finally:d.close()
                if r['final_registers']!=p['baseline_registers'] or not all(r.get(n+'-verified') for n in ('pm-restore','kasli-restore')):raise ValueError('Final restore state failed')
                if r.get('measurement_error'):raise RuntimeError(r['measurement_error'])
                r['status']='COMPLETE'
            finally:
                if previous is None:os.environ.pop(EYE_ENV,None)
                else:os.environ[EYE_ENV]=previous
    except BaseException as error:r.update(status='ERROR',error=repr(error))
    finally:
        from ipbus_trace import summarize
        if (out/'ipbus-udp.jsonl').exists():r['udp_summary']=summarize(out/'ipbus-udp.jsonl')
        r['finished_utc']=b.now();save();b.write(out/'files.sha256.json',b.files(out))
    print(json.dumps(dict(path=str(out),status=r['status'],session=r.get('session'),error=r.get('error')),indent=2));return r

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['prepare','preflight','run','verify'])
    for name in ('station','profile','plan','root','batch'):parser.add_argument('--'+name,type=Path)
    parser.add_argument('--allow-kasli-clock-bypass',action='store_true')
    a=parser.parse_args()
    if a.action=='verify':
        if not a.batch:parser.error('--batch required')
        print(json.dumps(verify(a.batch),indent=2))
    elif a.action=='prepare':
        if not a.root:parser.error('--root required')
        if not a.station or not a.profile:parser.error('--station and --profile required')
        prepare(a.station,a.profile,a.root)
    else:
        if not a.plan or not a.root:parser.error('--plan and --root required')
        result=preflight(a.plan,a.root) if a.action=='preflight' else run(a.plan,a.root,a.allow_kasli_clock_bypass)
        raise SystemExit(0 if result['status']=='COMPLETE' else 1)
