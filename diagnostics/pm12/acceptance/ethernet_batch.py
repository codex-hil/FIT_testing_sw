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
    timing_sources=[b.HERE/'timing_fixture.py',b.HERE/'link_recovery.py',b.HERE/'uart_trace.py',b.HERE/'board_check.py',b.HERE/'mcu_analysis.py',b.HERE/'endpoint_binding.py',b.HERE/'bind_endpoint.tcl',b.HERE/'production_integrator.py',b.PM/'cfd_simulator/balance20.py',b.PM/'cfd_simulator/plot_balance20.py',b.PM/'cfd_simulator/phase_scan.py',b.PM/'cfd_simulator/phase_estimator.py',b.PM/'tdc_live120/clock40/retest.py',b.PM/'system/hold_spi.py']
    for path in timing_sources:
        shutil.copy2(path,tools/path.name);runtime_sources[str(path.resolve())]=b.sha(path)
    for path in [b.HERE/'fixture_batch.py',*[b.PM/'cfd_simulator'/name for name in ('smu_monitor_scan.py','smu_dac_sweep.py','smu_finish_state.py','smu_voltage.py')]]:
        shutil.copy2(path,tools/path.name);runtime_sources[str(path.resolve())]=b.sha(path)
    shutil.copy2(b.HERE/'lhc_link_status.py',tools/'lhc_link_status.py')
    runtime_sources[str((b.HERE/'lhc_link_status.py').resolve())]=b.sha(b.HERE/'lhc_link_status.py')
    for path in [Path(__file__),b.HERE/'ipbus_trace.py',b.HERE/'lhc_clock_check.py',b.HERE/'analyze_transport.py',b.HERE/'board_session.py',b.HERE/'boundary.py',b.HERE/'station.py',b.HERE/'identity.py',b.HERE/'identity.tcl',b.HERE/'lease.py',b.HERE/'transport_check.py',b.HERE/'link_profile.py',b.PM/'test_board.py',b.PM/'adc/tools/common.tcl',b.PM/'adc/tools/load_fpga.tcl',b.PM/'ipbus_adc/client.py',b.PM/'ipbus_adc/adc_decode.py',*[Path(cfg['kasli_root'])/'host'/name for name in ('lhc_reference.py','device.py','hardware_test.py')],*[Path(cfg['console_tools'])/name for name in ('pm12_console_regression.py','pm12_power.py')],Path('/home/codex-hil/lab-instruments/tools/pm12-eye-scan/load_diagnostic.py')]:
        shutil.copy2(path,tools/path.name)
        runtime_sources[str(path.resolve())]=b.sha(path)
    plan=dict(schema=1,board_uid=uid,artifacts=records,kasli_usb_location='1-6.2',
              kasli_idcode='13636093',baseline_registers=BASELINE,
              external_stimulation=cfg.get('stimulated_channel') is not None,clock_operation='Temporary Kasli Si5324 CKIN1 bypass and SFP1/SFP2 enable, using existing host.lhc_reference.lhc_bypass; saved registers restored; no divider or PM12 PLL changes',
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
    if r.get('lhc_clock_check'):
        from lhc_clock_check import analyze
        cfg=b.read(out/'station.json')['measurement_configuration']
        clock=analyze(r['lhc_clock_check']['samples'],cfg['reference_mhz'],cfg['kasli_reference_multiplier'])
        if clock!=r['lhc_clock_check']:raise ValueError('Clock counter reanalysis differs')
    for field in ('private_clock_check','private_clock_after_preparation'):
      if r.get(field):
        from lhc_clock_check import analyze_private
        cfg=b.read(out/'station.json')['measurement_configuration']
        if analyze_private(r[field]['samples'],cfg['reference_mhz'])!=r[field]:raise ValueError('Private clock window reanalysis differs')
    for key in ('pm_after_failed_discovery','pm_after_followup'):
        if key in r:
            from lhc_link_status import decode_pm
            if [dict(index=row['index'],**decode_pm(row['raw'])) for row in r[key]]!=r[key]:raise ValueError('Passive PM reanalysis differs')
    return dict(board_uid=r['board_uid'],integrity='PASS',acquisition=r['status'],udp_summary=udp,
                note='Integrity is not analog acceptance; preflight timeout remains an error observation')

def dependencies(cfg):
    sys.path[:0]=['/home/codex-hil/lab-instruments',cfg['kasli_root']]
    from station import load_dependencies
    load_dependencies(cfg)
    from host.device import Device
    class Bridge(Device):
        def exchange(self,*args,**kwargs):
            trace=cfg.get('kasli_uart_trace_dir')
            if trace and not getattr(self.serial,'_fit_uart_trace',False):
                from uart_trace import TraceSerial
                directory=Path(trace);directory.mkdir(exist_ok=True)
                self.serial=TraceSerial(self.serial,directory/(uuid.uuid4().hex+'.jsonl'))
            return super().exchange(*args,**kwargs)
        def identify(self):
            if (self.read(0),self.read(4),self.read(0x13c),self.read(0x140))!=(0x52504831,0x10002,0x42524731,0x48444d31):raise ValueError('Unexpected Kasli bridge image')
        def write(self,address,value):
            if address!=0x120 or value not in (0,1):raise ValueError('Only bridge forwarding control permitted')
            super().write(address,value)
        def identity_cursor(self,value):
            if type(value) is not int or not 0<=value<4096:raise ValueError('Only finite RAW read cursor is allowed for identity binding')
            super().write(0x20,value)
        def prepare_private_phy(self,value):
            if type(value) is not int or value not in (0,256):raise ValueError('Only private-PHY request/clear permitted during explicit setup')
            return super().write(0x100,value)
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

def run(planroot,root,allow_clock_bypass,adc_channel=None,adc_points=17,adc_phase=0,adc_window='before-str',startup_probe=False,fixture_kinds=(),repeat_of=None,repeat_reason=None,load_order='kasli-first',prepare_private_link=False,phase_channels=None,continue_phase_returns=False,hdmi_only=False,phase_bidirectional=False):
    if not allow_clock_bypass:raise ValueError('Explicit temporary Kasli clock-bypass authorization required')
    planroot,p,cfg=validate(planroot)
    if phase_bidirectional and tuple(fixture_kinds)!=('phase',):raise ValueError('Bidirectional scan requires only a phase fixture')
    if hdmi_only and (fixture_kinds or adc_channel is not None or cfg.get('fitted_channels') or cfg.get('stimulated_channel') is not None or not cfg.get('hdmi_connection_confirmed')):
        raise ValueError('HDMI-only requires explicit HDMI connection, empty fitting and no ADC/fixture stimulus')
    if phase_channels is not None or continue_phase_returns:
        from fixture_batch import phase_selection
        if tuple(fixture_kinds)!=('phase',):raise ValueError('Selected phase series requires only phase fixture')
        phase_selection(cfg,'phase',phase_channels,continue_phase_returns)
    if load_order not in ('kasli-first','pm-first'):raise ValueError('Unknown SRAM loading order')
    repeat=None
    if bool(repeat_of)!=bool(repeat_reason):raise ValueError('Repeat requires both original batch and reason')
    if repeat_of:
        previous=verify(repeat_of)
        if previous['board_uid']!=b.uid(cfg) or previous['acquisition']=='RUNNING':raise ValueError('Repeat must name a closed same-UID batch')
        repeat=dict(path=str(Path(repeat_of).resolve()),manifest_sha256=b.sha(Path(repeat_of)/'files.sha256.json'),reason=repeat_reason)
    if fixture_kinds:
        from fixture_batch import validate_config
        for kind in fixture_kinds:validate_config(cfg,kind)
    timing=hdmi_only or any(kind in ('timing','phase','balance') for kind in fixture_kinds)
    if prepare_private_link and not timing:raise ValueError('Explicit private-link preparation requires physically bound SFP0 timing fixture')
    if timing and not cfg.get('kasli_sfp0_lan_connected'):raise ValueError('Confirm SFP0 LAN before Ethernet timing measurements')
    if adc_channel is not None:
        # Validate declared wiring, sample window and voltage-grid size offline.
        b.plan(cfg,'adc',adc_channel,Path('/tmp/validate-only'),adc_window,adc_points,None)
        if not 0<=adc_phase<65536:raise ValueError('ADC phase outside16bits')
    for path,sha in p['runtime_sources'].items():
        if b.sha(path)!=sha:raise ValueError('Runtime source changed since plan: '+path)
    if socket.gethostname()!='greg-OptiPlex-3070':raise ValueError('Hardware belongs on owning Optiplex')
    out=directory(root,b.uid(cfg),'ethernet-batch');b.write(out/'station.json',cfg)
    r=dict(board_uid=b.uid(cfg),status='RUNNING',started_utc=b.now(),load_order=load_order,plan=str(planroot),plan_manifest_sha256=b.sha(planroot/'files.sha256.json'),
           temporary_clock_bypass_authorized=True,external_stimulation=False,adc_requested_channel=adc_channel,pm_changed=False,kasli_changed=False)
    r['private_link_preparation_requested']=prepare_private_link
    r['hdmi_only']=hdmi_only
    if repeat:r['repeat_of']=repeat
    def save():b.write(out/'result.json',r)
    save();Bridge=dependencies(dict(cfg,kasli_uart_trace_dir=str(out/'kasli-uart-traces')))
    from boundary import physical_identity
    from station import console
    from pm12_console_regression import capture
    from host.hardware_test import identify
    from host.lhc_reference import lhc_bypass
    from labinstruments.eye_pm12_leases import ENV as EYE_ENV,LOCKS
    from ipbus_trace import record
    from transport_check import run as transport
    from lhc_link_status import bridge_snapshot,read_pm,network_snapshot
    r['host_network_before']=network_snapshot();save()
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
                from timing_fixture import retained_lhc
                clock_context=retained_lhc(r) if timing else lhc_bypass(r,enable_sfp2=True)
                with clock_context:
                    try:
                        if cancellation['signal'] is not None:raise InterruptedError('Cancelled before fixture load')
                        if load_order=='kasli-first':r['kasli_changed']=True;save();load_kasli('kasli-lpm')
                        r['pm_changed']=True;save();load_pm('pm-lpm',fds)
                        if load_order=='pm-first':r['kasli_changed']=True;save();load_kasli('kasli-lpm')
                        with console(cfg) as uart:
                            r['console_lpm']=capture(uart,'RS');r['pll_observation']=capture(uart,'@PLL')
                        if 'PRIMARY' not in r['console_lpm']['reply'] or 'PLL LOCKED' not in r['console_lpm']['reply']:raise ValueError('PM reference not PRIMARY/locked')
                        from lhc_clock_check import measure as measure_clock,measure_private
                        d=Bridge()
                        try:
                            r['lhc_clock_check']=measure_clock(d,cfg['measurement_configuration']['reference_mhz'],cfg['measurement_configuration']['kasli_reference_multiplier'])
                            r['private_clock_check']=measure_private(d,cfg['measurement_configuration']['reference_mhz'])
                        finally:d.close()
                        save()
                        if r['lhc_clock_check']['status']!='PASS':raise ValueError('Kasli clock does not match configured LHC ratio')
                        with record(out/'ipbus-udp.jsonl'):
                            import client
                            d=Bridge()
                            try:
                                d.write(0x120,1)
                                initial=r['private_clock_check']
                                healthy=initial['status']=='PASS' and initial.get('pcs_window')=='PASS'
                                if prepare_private_link and not healthy:
                                    from link_recovery import restart_uart
                                    setup=out/'private-link-preparation';setup.mkdir()
                                    r['private_link_preparation']=dict(status='STARTED',path=str(setup),before=bridge_snapshot(d),
                                        scope='One existing guarded private-PHY preparation before measurements; no PLL/divider/mode/NVM/DIO/MCU writes; initial failure retained');save()
                                    r['private_link_preparation']['result']=restart_uart(d,setup)
                                    r['private_link_preparation']['after']=bridge_snapshot(d)
                                    r['private_link_preparation']['status']='COMPLETE'
                                    r['private_clock_after_preparation']=measure_private(d,cfg['measurement_configuration']['reference_mhz']);save()
                                    selected=r['private_clock_after_preparation']
                                    healthy=selected['status']=='PASS' and selected.get('pcs_window')=='PASS'
                                if not healthy:raise ValueError('Private GTP clock/PCS readiness failed; no measurement stimulus')
                                if timing:
                                    from timing_fixture import check_endpoint
                                    r['kasli_endpoint']={};save();check_endpoint(r['kasli_endpoint'],save,d)
                                r['bridge_before_discovery']=bridge_snapshot(d);save()
                                c=client.Client();c.s.settimeout(.25)
                                try:
                                    r['discovery']=[]
                                    for i in range(3):
                                        try:row=dict(index=i,reply=c.transact(0,0,count=3))
                                        except Exception as error:row=dict(index=i,error=repr(error))
                                        r['discovery'].append(row);save()
                                finally:c.close()
                                expected=[0x504d1202,0x10002,int(cfg['expected_build_id'],16)]
                                r['bridge_after_discovery']=bridge_snapshot(d)
                                r['first_three_discovery_passed']=all(x.get('reply')==expected for x in r['discovery']);save()
                                if startup_probe and any(x.get('reply')!=expected for x in r['discovery'][-2:]):
                                    # Passive observation, then a separately labelled bounded
                                    # discovery block. Never reset PHY or rewrite RX mode.
                                    r['pm_after_failed_discovery']=read_pm(cfg,out/'pm-after-failed-discovery');save()
                                    c=client.Client();c.s.settimeout(.25)
                                    try:
                                        import time
                                        for i in range(10):
                                            try:row=dict(index=3+i,phase='followup-after-passive-observation',reply=c.transact(0,0,count=3))
                                            except Exception as error:row=dict(index=3+i,phase='followup-after-passive-observation',error=repr(error))
                                            r['discovery'].append(row);save();time.sleep(.1)
                                    finally:c.close()
                                    r['bridge_after_followup']=bridge_snapshot(d)
                                    r['pm_after_followup']=read_pm(cfg,out/'pm-after-followup');save()
                                r['startup_first_request_passed']=r['discovery'][0].get('reply')==expected
                                r['host_network_after_discovery']=network_snapshot();save()
                                if any(x.get('reply')!=expected for x in r['discovery'][-2:]):raise ValueError('Explicit discovery failed')
                                if cancellation['signal'] is not None:raise InterruptedError('Cancelled before session')
                                try:session=b.begin(out/'station.json',root)
                                except BaseException as error:
                                    if getattr(error,'session_path',None):r['failed_session']=error.session_path;save()
                                    raise
                                r['session']=str(session);save()
                                if not hdmi_only:
                                    before_measurements=set(b.read(session/'session.json')['measurements'])
                                    r['transport']=transport(session);r['session_integrity']=b.verify(session);save()
                                    if r['transport']['status']!='PASS':raise ValueError('Transport acquisition failed; rejected raw buffers retained')
                                    added=set(b.read(session/'session.json')['measurements'])-before_measurements
                                    if len(added)!=1:raise ValueError('Ambiguous transport receipt registration')
                                    r['transport_path']=str(session/added.pop());save()
                                if timing:
                                    from timing_fixture import prepare_io
                                    r['timing_io']={};save();prepare_io(r['timing_io'],save,d)
                                    from board_check import run as board_checks
                                    r['board_checks']=board_checks(session,12,hdmi_only=True) if hdmi_only else board_checks(session,12)
                                    r['session_integrity']=b.verify(session);save()
                                    if r['board_checks']['status']!='PASS':raise ValueError('Held-HDMI/clock checks failed; no timing stimulus')
                                if adc_channel is not None:
                                    from analyze_transport import compute
                                    check=compute(Path(r['transport_path']),adc_window)
                                    r['adc_buffer_precheck']=[row for row in check['channels'] if row['channel']==adc_channel];save()
                                    if len(r['adc_buffer_precheck'])!=2 or any(row['coherency']!='PASS' for row in r['adc_buffer_precheck']):raise ValueError('Selected ADC channel buffer coherency failed; no external stimulus')
                                    if cancellation['signal'] is not None:raise InterruptedError('Cancelled before ADC stimulus')
                                    r['external_stimulation']=True;save()
                                    r['adc']=b.measure(session,'adc',adc_channel,adc_phase,adc_window,adc_points,None)
                                    r['session_integrity']=b.verify(session);save()
                                    if r['adc']['status']!='COMPLETE':raise ValueError('ADC acquisition did not complete; failed raw data retained')
                                for kind in fixture_kinds:
                                    if cancellation['signal'] is not None:raise InterruptedError('Cancelled before '+kind)
                                    from fixture_batch import run as fixture
                                    if kind in ('timing','balance'):r['external_stimulation']=True
                                    r.setdefault('fixture_results',[]).append(dict(kind=kind,status='STARTED'));save()
                                    options=dict(phase_channels=phase_channels,continue_phase_returns=continue_phase_returns,phase_bidirectional=phase_bidirectional) if kind=='phase' else {}
                                    r['fixture_results'][-1]['result']=fixture(session,kind,100,**options)
                                    r['fixture_results'][-1]['status']=r['fixture_results'][-1]['result']['status']
                                    r['session_integrity']=b.verify(session);save()
                                    if r['fixture_results'][-1]['status']!='COMPLETE':raise ValueError('Fixture '+kind+' failed; raw/cleanup records retained')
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
                        if r.get('timing_io',{}).get('armed'):
                            try:
                                from timing_fixture import restore_io
                                original=Bridge()
                                try:r['timing_io_restoration']=restore_io(r['timing_io'],original)
                                finally:original.close()
                            except BaseException as error:r['timing_io_restoration_error']=repr(error)
                            save()
                r['identity_after']=physical_identity(cfg,out/'identity-after')
                d=Bridge()
                try:r['final_registers']={hex(a):d.read(a) for a in (0x100,0x120,0x138,0x144,0x180)}
                finally:d.close()
                if r['final_registers']!=p['baseline_registers'] or not all(r.get(n+'-verified') for n in ('pm-restore','kasli-restore')):raise ValueError('Final restore state failed')
                if r.get('timing_io_restoration_error'):raise ValueError('Timing I/O restoration failed')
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
    parser.add_argument('--adc-channel',type=int,choices=range(1,13))
    parser.add_argument('--adc-points',type=int,default=17)
    parser.add_argument('--adc-phase',type=int,default=0)
    parser.add_argument('--adc-window',choices=['before-str','str-rise'],default='before-str')
    parser.add_argument('--startup-probe',action='store_true',help='On discovery failure, observe native status and preserve10 separate follow-up reads; never reset PHY')
    parser.add_argument('--fixture-kind',choices=['monitors','dacs','timing','phase','balance'],action='append',default=[])
    parser.add_argument('--phase-channels',type=int,nargs='+',help='Explicit fitted physical channels, phase-only batch')
    parser.add_argument('--continue-phase-return-errors',action='store_true',help='Continue only after complete raw-replayed phase-return failures and checked inhibition; preserve ERROR')
    parser.add_argument('--hdmi-only',action='store_true',help='Only HDMI SPI/clock monitor; no CFD, DAC, ADC or full MCU acceptance sequence')
    parser.add_argument('--phase-bidirectional',action='store_true',help='Full up/down phase sweep on one shared reference, with distinct raw capture names')
    parser.add_argument('--repeat-of',type=Path);parser.add_argument('--repeat-reason')
    parser.add_argument('--load-order',choices=['kasli-first','pm-first'],default='kasli-first')
    parser.add_argument('--prepare-private-link',action='store_true',help='Explicit separate setup: at most one existing guarded SFP1 PHY restart on failed initial clock/PCS readiness, over physically identified UART; network binding still mandatory before measurements')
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
        result=preflight(a.plan,a.root) if a.action=='preflight' else run(a.plan,a.root,a.allow_kasli_clock_bypass,a.adc_channel,a.adc_points,a.adc_phase,a.adc_window,a.startup_probe,a.fixture_kind,a.repeat_of,a.repeat_reason,a.load_order,a.prepare_private_link,a.phase_channels,a.continue_phase_return_errors,a.hdmi_only,a.phase_bidirectional)
        raise SystemExit(0 if result['status']=='COMPLETE' else 1)
