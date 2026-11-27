"""Identity-bound four-CFD timing/phase or SMU batches. No CPLD programming."""
import argparse,contextlib,importlib.util,json,subprocess,sys,uuid,shutil
from pathlib import Path
import board_session as b

def load_timing():
 path=b.PM/'tdc_live120/clock40/retest.py';spec=importlib.util.spec_from_file_location('pm12_clock40_retest',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def validate_config(cfg,kind):
 fitted=cfg.get('fitted_channels',[])
 if len(fitted)!=4 or len(set(fitted))!=4 or any(type(ch)is not int or ch not in range(1,13) for ch in fitted):raise ValueError('Declare four distinct fitted physical channels')
 if kind in ('monitors','dacs'):
  if not cfg.get('shared_monitors_connected') or cfg.get('smu_sense')!='local-force-0A':raise ValueError('Explicit shared-monitor connection and Force0A voltmeter configuration required')
  if not cfg.get('smu_host') or not cfg.get('smu_serial'):raise ValueError('Explicit SMU endpoint/identity required')
 if kind in ('timing','phase','balance') and not cfg.get('timing_connections_confirmed'):raise ValueError('Explicit timing cable confirmation required')
 if kind=='balance':
  ch=cfg.get('stimulated_channel');route=cfg.get('channels',{}).get(str(ch),{})
  if ch not in fitted or not route.get('integrator_connected'):raise ValueError('Explicit selected J6 integrator route required')
  pair=route.get('integrator_dac_channels')
  if not isinstance(pair,list) or len(pair)!=2 or len(set(pair))!=2 or any(type(v)is not int or v not in range(8) for v in pair):raise ValueError('Explicit distinct integrator DAC pair required')
  if cfg.get('routing_backend','fixed')!='fixed':raise ValueError('Unsupported integrator routing backend')
 return fitted

def offline_context(root,source,kind):
 """Bind a native monitor/DAC result to its registered physical session parent."""
 directory,state,cfg=b.load_session(root);b.verify(directory)
 source=Path(source).resolve();parent=source.parent
 if source.name!='native' or not parent.is_relative_to(directory) or str(parent.relative_to(directory)) not in state['measurements']:
  raise ValueError('Native fixture source not explicitly registered in this session')
 record=b.read(parent/'measurement.json');fitted=validate_config(cfg,kind)
 if record['test']!=kind or record['status']!='COMPLETE' or record['board_uid']!=state['board_uid'] or set(record['channels'])!=set(fitted):
  raise ValueError('Incomplete/mismatched fixture wrapper')
 if any(record[key]['uid']!=state['board_uid'] for key in ('identity_before','identity_after')):raise ValueError('Fixture physical identity mismatch')
 return directory,state,cfg,record

def archive_session_context(directory,source,destination):
 """Copy guarded parent data so normalization is reproducible without hardware."""
 destination=Path(destination);source=Path(source)
 shutil.copytree(source.parent,destination/'session-source',ignore=shutil.ignore_patterns('jtag-work','__pycache__'))
 shutil.copy2(Path(directory)/'station.json',destination/'station.json')
 return ['station.json']+[str(path.relative_to(destination)) for path in (destination/'session-source').rglob('*') if path.is_file()]

def phase_selection(cfg,kind,channels,continue_returns):
 if channels is None:
  if continue_returns:raise ValueError('Explicit phase channels required for bounded continuation')
  return None
 if kind!='phase' or not channels or len(set(channels))!=len(channels) or any(type(ch)is not int or ch not in cfg['fitted_channels'] for ch in channels):raise ValueError('Select distinct fitted physical phase channels')
 return list(channels)

def check_phase_return_failure(path,reference_mhz,lanes):
 # Only a complete raw-replayed return failure may permit the next channel.
 from campaign_timing_adapter import validate_phase_scan
 report,validation,_,_,_=validate_phase_scan(path,reference_mhz,lanes,retain_failed=True)
 if report['pass_'] or not report.get('error') or validation['pass_'] or not report['result'].get('restore_error'):
  raise ValueError('Not a complete retained phase-return failure')
 return dict(error=report['error'],restore_phase_deltas_bins=report['result']['restore_phase_deltas_bins'],raw_validation=validation)

def run(root,kind,intervals,settle=1.0,phase_channels=None,continue_phase_returns=False,phase_bidirectional=False):
 if not 1<=intervals<=1000:raise ValueError('Phase intervals1..1000')
 if not .01<=settle<=10:raise ValueError('Phase settle outside.01..10s')
 root,s,cfg=b.load_session(root);fitted=validate_config(cfg,kind);selected=phase_selection(cfg,kind,phase_channels,continue_phase_returns)
 if phase_bidirectional and kind!='phase':raise ValueError('Bidirectional sweep is a phase-only characterization')
 out=root/'measurements'/(kind+'-'+uuid.uuid4().hex[:8]);out.mkdir(parents=True);shutil.copy2(Path(__file__),out/'executed-fixture-batch.py')
 r={'board_uid':s['board_uid'],'test':kind,'channel':None,'channels':fitted,'started_utc':b.now(),'status':'ERROR','commands':[],'note':'Four-CFD fitting, actual TDC port discovery for timing; finite functional tests'}
 if selected is not None:r.update(selected_phase_channels=selected,continue_phase_return_errors=continue_phase_returns)
 if phase_bidirectional:r['phase_bidirectional']=True
 def save():b.write(out/'measurement.json',r)
 try:
  with b.locks(cfg) as fds:
   r['identity_before']=b.identity(cfg,out/'identity-before')['identity']
   try:
    r['setup']=b.inhibit(cfg)
    def command(cmd):
     r['commands'].append(cmd);save()
     snapshot=out/'command-sources'/str(len(r['commands']));snapshot.mkdir(parents=True)
     for label,source in [('cfd',b.PM/'cfd_simulator'),('ipbus',b.PM/'ipbus_adc'),('host',Path(cfg['kasli_root'])/'host'),('mcu',Path(cfg['console_tools']))]:
      dest=snapshot/label;dest.mkdir()
      for file in source.glob('*.py'):shutil.copy2(file,dest/file.name)
     b.write(snapshot/'sources.sha256.json',b.files(snapshot))
     import os
     env=dict(os.environ,FIT_IPBUS_TRACE_DIR=str(out/'ipbus-traces'/('command'+str(len(r['commands'])))))
     with (out/f'command{len(r["commands"]):02d}.log').open('w') as log:subprocess.run(cmd,env=env,stdout=log,stderr=subprocess.STDOUT,pass_fds=fds,check=True)
    if kind in ('timing','phase','balance'):
     from station import console
     m=load_timing();mapping={};discovery=out/'discovery';discovery.mkdir()
     import client
     with contextlib.ExitStack() as st:
      d=m.GatePhaseIPbusDevice(client=client.Client('192.168.2.241'));st.callback(d.close);c=client.Client();st.callback(c.close)
      if c.read(0x205)!=[0xfff]:raise ValueError('TDC frontends not ready')
      try:
       with m.dio_directions(m.Slot7Inputs(d),0):pass
       for port in range(4):
        burst=m.RoutedBurst(d,port)
        with m.dio_directions(burst,burst.mask):
         quiet=m.acquire(c,discovery,f'port{port}-quiet')
         if any(quiet['counts']):raise ValueError('Nonempty quiet TDC window')
         burst.upload_patch(m.pattern_words(1200,24,20));row=m.acquire(c,discovery,f'port{port}-discovery',burst,16,24)
         hit=[i+1 for i,n in enumerate(row['counts']) if n==16]
         if len(hit)!=1 or sum(row['counts'])!=16:raise ValueError('Ambiguous/crosstalk TDC mapping')
         mapping[port]=hit[0]
       if set(mapping.values())!=set(fitted):raise ValueError('Actual TDC cable map differs from declared fitted channels')
       r['mapping']={str(port):{'physical_channel':ch,'phase_lanes':[8+2*port,9+2*port]} for port,ch in mapping.items()};save()
       if kind=='timing':
        with console(cfg) as u:
         expected=cfg['expected_build_id'];expected=int(expected,16) if isinstance(expected,str) else expected
         result=m.run(d,c,u,out/'tdc',expected,tuple(mapping[p] for p in range(4)),str(cfg['board_serial']))
         if not result['pass']:raise ValueError('TDC batch did not pass')
      finally:d.write(0xe0,0);m.HeldAdapter(d).stop()
     if kind=='balance':
      ch=cfg['stimulated_channel'];r['integrator_channel']=ch;save()
      local=json.loads(json.dumps(cfg))
      for port,physical in mapping.items():local['channels'][str(physical)]['phase_lanes']=[8+2*port,9+2*port]
      b.write(out/'balance-station.json',local)
      command([cfg['python'],str(b.HERE/'production_integrator.py'),'--board',s['board_uid'],'--channel',str(ch),
               '--station',str(out/'balance-station.json'),'--out',str(out/'balance')])
     for port,ch in (mapping.items() if kind!='balance' else []):
      if selected is not None and ch not in selected:continue
      lanes=f'{8+2*port},{9+2*port}'
      try:
       command([cfg['python'],str(b.PM/'cfd_simulator/phase_scan.py'),'--afe',str(ch),'--lanes',lanes,'--restore-code','0','--initialize-zero','--held-slot7','--clock-mhz','20','--reference-mhz',str(cfg['measurement_configuration']['reference_mhz']),'--transport','ipbus','--intervals',str(intervals),'--settle',str(settle),'--board-serial',str(cfg['board_serial']),'--out',str(out/f'phase-ch{ch:02d}')]+(['--bidirectional'] if phase_bidirectional else []))
      except subprocess.CalledProcessError:
       if not continue_phase_returns:raise
       failure=check_phase_return_failure(out/f'phase-ch{ch:02d}',cfg['measurement_configuration']['reference_mhz'],[8+2*port,9+2*port])
       failure['physical_channel']=ch
       failure['cleanup']=b.inhibit(cfg,phase=0,channel=ch)
       r.setdefault('phase_return_errors',[]).append(failure);save()
    else:
     script='smu_monitor_scan.py' if kind=='monitors' else 'smu_dac_sweep.py'
     cmd=[cfg['python'],str(b.PM/'cfd_simulator'/script),'--out',str(out/'native'),'--connected',*map(str,fitted),'--board-serial',str(cfg['board_serial']),'--smu-host',cfg['smu_host'],'--smu-serial',cfg['smu_serial']]
     if kind=='dacs':cmd+=['--confirm-force-voltmeter']
     command(cmd)
     if kind=='dacs':
      command([cfg['python'],str(b.PM/'cfd_simulator/smu_finish_state.py'),'--directory',str(out/'native'),'--connected',*map(str,fitted),
               '--board-serial',str(cfg['board_serial']),'--smu-host',cfg['smu_host'],'--smu-serial',cfg['smu_serial']])
    r['identity_after']=b.identity(cfg,out/'identity-after')['identity'];r['status']='COMPLETE'
    if r.get('phase_return_errors'):r.update(status='ERROR',error='Phase return criterion failed on '+','.join(str(x['physical_channel']) for x in r['phase_return_errors'])+'; all selected channels attempted under explicit bounded continuation')
   finally:
    if 'identity_after' not in r:r['identity_cleanup']=b.identity(cfg,out/'identity-cleanup')['identity']
    r['cleanup']=b.inhibit(cfg)
 except BaseException as error:r.update(status='ERROR',error=repr(error))
 finally:
  r['finished_utc']=b.now();save();b.write(out/'files.sha256.json',b.files(out));s['measurements'].append(str(out.relative_to(root)));b.write(root/'session.json',s)
 print(json.dumps({'path':str(out),'status':r['status']}));return r
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--session',type=Path,required=True);p.add_argument('--kind',choices=['timing','phase','balance','monitors','dacs'],required=True);p.add_argument('--phase-intervals',type=int,default=100);p.add_argument('--settle',type=float,default=1.0)
 p.add_argument('--phase-channels',type=int,nargs='+');p.add_argument('--continue-phase-return-errors',action='store_true')
 p.add_argument('--phase-bidirectional',action='store_true')
 a=p.parse_args();raise SystemExit(0 if run(a.session,a.kind,a.phase_intervals,a.settle,a.phase_channels,a.continue_phase_return_errors,a.phase_bidirectional)['status']=='COMPLETE' else 1)
