#!/usr/bin/env python3
"""Offline raw TDC/ISERDES validation and physical-channel campaign receipts."""
import argparse,collections,gzip,json,math,shutil,statistics,struct,sys
from pathlib import Path
from campaign import Campaign,read,write,digest
P=Path(__file__).resolve().parents[1]
CFD=P/'cfd_simulator'
if not CFD.exists():CFD=Path(__file__).resolve().parent
sys.path[:0]=[str(CFD),'/home/codex-hil/kasli-phase-tester']
from phase_estimator import estimate,scan_codes,wrapped_delta,hysteresis
try:
    from host.hdmi_check import check_phase_records
except ModuleNotFoundError:
    from hdmi_check import check_phase_records
HDMI_CHECK=Path(sys.modules[check_phase_records.__module__].__file__)

def clock40_analysis_source():
    source=P/'tdc_live120/clock40/analyze.py'
    return source if source.exists() else Path(__file__).with_name('analyze.py')


def unwrap(values,period):
    output=[]
    for value in values:
        output.append(value+period*round((output[-1]-value)/period) if output else value)
    return output


def fine_statistics(words):
    if not words or any(w>0x1fff for w in words):raise ValueError('Invalid13-bit TDC records')
    histogram=collections.Counter(w&127 for w in words)
    sx=sum(n*math.cos(2*math.pi*k/128) for k,n in histogram.items());sy=sum(n*math.sin(2*math.pi*k/128) for k,n in histogram.items())
    mean=(math.atan2(sy,sx)*128/(2*math.pi))%128
    spread=math.sqrt(sum(n*((k-mean+64)%128-64)**2 for k,n in histogram.items())/len(words))
    return histogram,mean,spread


def validate_tdc(source,report):
    clock40='expected_build' in report
    mapping=report['expected_channels'];statistics_by_label={p['label']:p for p in report['statistics']}
    if len(mapping)!=4 or len(set(mapping))!=4 or len(report['captures'])!=(128 if clock40 else 112) or len(statistics_by_label)!=100:raise ValueError('Incomplete four-port TDC scan')
    if clock40:
        expected_labels=[]
        for port in range(4):expected_labels += [f'p{port}-quiet-before',f'p{port}-discover']+[f'p{port}-count{n}' for n in [1,64,512,1024]]+[f'p{port}-phase{n:02d}' for n in range(24,49)]+[f'p{port}-quiet-after']
        if [row['label'] for row in report['captures']]!=expected_labels:raise ValueError('Missing/duplicate clock40 count/phase controls')
    previous=None;quiet=events=0
    for row in report['captures']:
        label=row['label'];summary=read(source/label/'summary.json')
        if any(row[k]!=v for k,v in summary.items()):raise ValueError('Capture summary differs from native receipt')
        port=int(label.split('-')[0][1:]);channel=mapping[port];expected=[0]*12
        if '-quiet-' in label:quiet+=1
        else:expected[channel-1]=(int(label.split('count')[1]) if '-count' in label else (16 if label.endswith('discover') else 128))
        if row['counts']!=expected or row['status']&0x23!=1:raise ValueError('TDC count/crosstalk/freeze error')
        if previous is not None and row['generation']!=(previous+1)&0xffffffff:raise ValueError('Discontinuous TDC generations')
        previous=row['generation']
        selected=None
        for index,count in enumerate(expected):
            data=(source/label/f'tdc{index+1:02d}.bin').read_bytes()
            if len(data)!=count*2:raise ValueError('Raw length/count mismatch')
            words=list(struct.unpack('<'+'H'*count,data));hist=collections.Counter(w&127 for w in words)
            if any(w>0x1fff for w in words) or dict(hist)!={int(k):v for k,v in row['fine_histograms'][index].items()}:raise ValueError('Raw fine histogram mismatch')
            if count:selected=words
        if label in statistics_by_label:
            stat=statistics_by_label[label];hist,mean,spread=fine_statistics(selected)
            coarse=collections.Counter(w>>7 for w in selected)
            if stat['channel']!=channel or stat['port']!=port or stat['count']!=128 or abs(mean-stat['fine_mean_circular'])>1e-9 or abs(spread-stat['fine_std_circular'])>1e-9 or dict(coarse)!={int(k):v for k,v in stat['coarse_histogram'].items()}:raise ValueError('TDC statistics disagree with raw data')
            if dict(hist)!={int(k):v for k,v in stat['fine_histogram'].items()}:raise ValueError('TDC statistics histogram mismatch')
            if stat['phase_bin']!=row['phase_bin'] or abs(stat['delay_ns']-(stat['phase_bin']-24)/report['sample_hz_assumed']*1e9)>1e-9:raise ValueError('Stimulus phase mismatch')
            events+=len(selected)
    if quiet!=8 or events!=12800:raise ValueError('Missing quiet/phase acquisitions')
    final=report['final']
    if final['cfd_enabled'] or final['selected_port'] or final['pm_build']!=(int(report['expected_build'],16) if clock40 else 0xc7c42d28):raise ValueError('TDC restoration mismatch')
    if clock40:
        if final['frontend_ready']!=0xfff or final['kasli_hdmi_enable']!=1 or final['kasli_hdmi_state']&15!=9:raise ValueError('Clock40 frontend/SPI state mismatch')
        import importlib.util
        analysis=clock40_analysis_source()
        spec=importlib.util.spec_from_file_location('tdc_clock40_analysis',analysis);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);module.curves(source/'status.json')
    else:
        for row in report['directions_final'].values():
            if row['after']!=[0,0]:raise ValueError('DIO not in input mode')
    return dict(raw_valid=True,captures=len(report['captures']),quiet_windows=quiet,phase_events=events,discovery_events=64,total_events=sum(sum(x['counts']) for x in report['captures']))


def validate_gate(source,report):
    channels=report['channels'];points=report['points'];grid=scan_codes(100)
    if len(channels)!=4 or len(set(channels))!=4 or len(points)!=404 or set(report['restored_zero'])!=set(channels):raise ValueError('Incomplete four-CFD gate sweep')
    for channel in channels:
        selected=[p for p in points if p['afe']==channel]
        if [p['code'] for p in selected]!=grid:raise ValueError('Gate DAC grid mismatch')
    errors=[];bits=records=0
    for point in points:
        path=source/f"ch{point['afe']:02d}-{point['index']:03d}-{point['code']:05d}.json.gz"
        with gzip.open(path,'rt') as stream:data=json.load(stream)
        if sorted(lane['logical'] for lane in data['channels'])!=list(range(8,16)):raise ValueError('Missing/duplicate phase receiver')
        for lane in data['channels']:
            check_phase_records(lane);bits+=len(lane['words'])*8;records+=len(lane['phase_records'])
            try:value=estimate([lane],1e12/(40.0787e6*24),24,edge_period_bins=48)
            except ValueError as error:
                value=dict(error=str(error),high_samples=sum(w.bit_count() for w in lane['words']));errors.append(dict(channel=point['afe'],code=point['code'],lane=lane['logical'],error=str(error)))
            if json.loads(json.dumps(value))!=point['lanes'][str(lane['logical'])]:raise ValueError('Gate statistics differ from raw ISERDES samples')
    for row in report['final_directions'].values():
        if row['after']!=[0,0]:raise ValueError('DIO not in input mode')
    if set(report['tca_final'].values())!={0}:raise ValueError('TCA masks not zero')
    return dict(raw_valid=True,captures=len(points),sampled_bits=bits,checked_phase_records=records,estimator_errors=errors,all_eight_valid=not errors)


def session_context_for(root,source,retain_failed=False):
    import board_session as b
    directory,state,cfg=b.load_session(root);b.verify(directory)
    source=Path(source).resolve();parent=source.parent
    if not parent.is_relative_to(directory) or str(parent.relative_to(directory)) not in state['measurements']:
        raise ValueError('Timing source not registered in selected session')
    wrapped=b.read(parent/'measurement.json')
    failed=retain_failed and wrapped['status']=='ERROR' and wrapped.get('finished_utc') and wrapped.get('error') and wrapped.get('cleanup')
    if wrapped['test'] not in ('timing','phase') or (wrapped['status']!='COMPLETE' and not failed) or wrapped['board_uid']!=state['board_uid']:
        raise ValueError('Incomplete/wrong timing wrapper')
    if set(wrapped['channels'])!=set(cfg['fitted_channels']):raise ValueError('Timing fitting mismatch')
    final_identity='identity_after' if 'identity_after' in wrapped else 'identity_cleanup'
    if any(wrapped[key]['uid']!=state['board_uid'] for key in ('identity_before',final_identity)):
        raise ValueError('Timing physical identity mismatch')
    return directory,state,cfg,wrapped


def validate_phase_scan(source,reference_mhz,lanes,retain_failed=False):
    """Replay paired-lane phase_scan raw captures through its shared estimator."""
    source=Path(source);report=read(source/'report.json');args=report['args']
    grid=scan_codes(100);sample_hz=reference_mhz*24e6;sample_ps=1e12/sample_hz
    acquisition_failed=not report['pass_'] or bool(report.get('error'))
    if acquisition_failed and not retain_failed:raise ValueError('Phase acquisition failed')
    if report['codes']!=grid or args['restore_code']!='0' or not args['initialize_zero']:
        raise ValueError('Incomplete phase grid/zero restoration')
    if args['transport']!='ipbus' or not args['held_slot7'] or args['clock_mhz']!=20:
        raise ValueError('Wrong phase transport/held-output protocol')
    if report['clock_conversion']['configured_sample_hz']!=sample_hz:
        raise ValueError('Phase sample clock conversion differs from configured LHC')
    if [int(v) for v in args['lanes'].split(',')]!=lanes:raise ValueError('Phase lane map mismatch')
    points=[row for row in map(json.loads,(source/'events.jsonl').read_text().splitlines()) if row['kind']=='point']
    expected=[('as-found',None),('baseline',0)]+[('sweep',code) for code in grid]
    if args.get('bidirectional',False):expected += [('sweep-down',code) for code in reversed(grid)]
    expected += [('restored',0)]
    if [(p['stage'],p['code']) for p in points]!=expected:raise ValueError('Phase stages incomplete/duplicated')
    previous={};first={};last_start=None;bits=records=0
    for point in points:
        rows={lane:[] for lane in lanes}
        for repeat in range(args['repeats']):
            code='initial' if point['code'] is None else str(point['code'])
            with gzip.open(source/f"{point['stage']}-{code}-{repeat}.json.gz",'rt') as stream:raw=json.load(stream)
            if abs(raw['sample_ps']-sample_ps)>1e-9 or raw['period_bins']!=24:raise ValueError('Raw phase timebase mismatch')
            starts={row['start_sample'] for row in raw['channels']}
            if len(starts)!=1 or set(row['logical'] for row in raw['channels'])!=set(lanes):raise ValueError('Raw phase capture map/start mismatch')
            start=starts.pop()
            if last_start is not None and start<=last_start:raise ValueError('Reused/restarted phase capture')
            last_start=start
            for row in raw['channels']:
                check_phase_records(row);rows[row['logical']].append(row)
                bits+=len(row['words'])*8;records+=len(row['phase_records'])
        for lane in lanes:
            result=estimate(rows[lane],sample_ps,24,edge_period_bins=48)
            if point['stage'] in ('sweep','sweep-down'):
                value=result['mean_bin']
                if lane in previous:value=previous[lane]+wrapped_delta(value,previous[lane],result['period_bins'])
                previous[lane]=value;first.setdefault(lane,value)
                result.update(unwrapped_bin=value,unwrapped_ns=value*sample_ps/1000,
                              relative_ns=(value-first[lane])*sample_ps/1000)
            result.update(slot=rows[lane][0]['slot'],channel=rows[lane][0]['channel'],logical=lane)
            if json.loads(json.dumps(result))!=point['estimates'][str(lane)]:raise ValueError('Phase estimate differs from raw samples')
    result=report['result']
    if not result['restore_command_accepted'] or (result.get('restore_phase_check') is not True and not retain_failed):
        raise ValueError('Phase restoration not verified')
    restoration_pass=True
    for lane in lanes:
        delta=wrapped_delta(points[-1]['estimates'][str(lane)]['mean_bin'],points[1]['estimates'][str(lane)]['mean_bin'],48)
        if abs(delta-result['restore_phase_deltas_bins'][str(lane)])>1e-9:
            raise ValueError('Restoration receipt differs from raw phase')
        restoration_pass &= abs(delta)<=1
        if abs(delta)>1 and not retain_failed:
            raise ValueError('Restored phase differs from zero baseline')
    if acquisition_failed and (restoration_pass or not result.get('restore_error') or 'restored phase differs from baseline' not in str(report.get('error'))):
        raise ValueError('Failed phase is not a complete scan with a retained phase-return failure')
    metrics=[];curves=[];notes=[];passed=restoration_pass and not acquisition_failed
    if not restoration_pass:notes.append('DAC zero command accepted but phase-return criterion failed; original acquisition remains ERROR')
    for bank,lane in zip('AB',lanes):
        metrics.append(dict(name='restore_phase_delta',bank=bank,value=result['restore_phase_deltas_bins'][str(lane)],unit='sample bin'))
    sweep=[p for p in points if p['stage']=='sweep']
    for bank,lane in zip('AB',lanes):
        values=[p['estimates'][str(lane)] for p in sweep];y=[v['relative_ns'] for v in values]
        span=max(y)-min(y);step=max(abs(b-a) for a,b in zip(y,y[1:]));passed &=span>=5
        for name,value,unit in [('valid_points',len(values),'point'),('observed_excursion',span,'ns'),('end_to_end',y[-1],'ns'),('largest_step',step,'ns'),('max_spread',max(v['spread_bins'] for v in values)*sample_ps/1000,'ns')]:
            metrics.append(dict(name=name,bank=bank,value=value,unit=unit))
        curves.append(dict(name='gate_phase',bank=bank,x=grid,y=y,x_unit='DAC code',y_unit='ns'))
        if args.get('bidirectional',False):
            down=[p['estimates'][str(lane)]['relative_ns'] for p in points if p['stage']=='sweep-down']
            loop=hysteresis(grid,y,grid[::-1],down)
            curves.append(dict(name='gate_phase_down',bank=bank,x=grid[::-1],y=down,x_unit='DAC code',y_unit='ns'))
            curves.append(dict(name='hysteresis_down_minus_up',bank=bank,x=grid,y=loop['down_minus_up_ns'],x_unit='DAC code',y_unit='ns'))
            metrics.append(dict(name='max_abs_up_down_difference',bank=bank,value=loop['max_abs_difference_ns'],unit='ns'))
            notes.append(f'Gate{bank}: up/down difference is characterized on one shared phase reference; no hysteresis acceptance limit is specified')
        if step>2*sample_ps/1000:notes.append(f'Gate{bank}: adjacent phase step {step:.3f}ns exceeds two sampler bins; excursion is not a certified continuous tuning range')
    return report,dict(pass_=bool(passed),raw_valid=True,captures=len(points)*args['repeats'],sampled_bits=bits,checked_phase_records=records),metrics,curves,notes


def normalize_phase_session(source,output,root,retain_failed=False):
    source=Path(source);directory,state,cfg,wrapped=session_context_for(root,source,retain_failed)
    uid=state['board_uid'];output=Path(output);output.mkdir(parents=True,exist_ok=False)
    for port,mapping in wrapped['mapping'].items():
        ch=mapping['physical_channel'];lanes=mapping['phase_lanes'];raw=source.parent/f'phase-ch{ch:02d}'
        if 'selected_phase_channels' in wrapped:
            from fixture_batch import phase_selection
            phase_selection(cfg,'phase',wrapped['selected_phase_channels'],wrapped.get('continue_phase_return_errors',False))
            if ch not in wrapped['selected_phase_channels']:continue
        if retain_failed and wrapped['status']=='ERROR' and not (raw/'report.json').exists():continue
        report,validation,metrics,curves,notes=validate_phase_scan(raw,cfg['measurement_configuration']['reference_mhz'],lanes,retain_failed)
        if report['args']['afe']!=ch:raise ValueError('Phase physical channel mismatch')
        out=output/f'ch{ch:02d}';out.mkdir();shutil.copytree(raw,out/'acquisition')
        from fixture_batch import archive_session_context
        sources=archive_session_context(directory,raw,out)
        tools=out/'analysis-sources';tools.mkdir()
        for path in [Path(__file__),CFD/'phase_estimator.py',HDMI_CHECK]+[Path(__file__).with_name(name) for name in ('campaign.py','fixture_batch.py','board_session.py','identity.py','lease.py')]:
            shutil.copy2(path,tools/path.name);sources.append('analysis-sources/'+path.name)
        validation['physical_channel']=ch;write(out/'validation.json',validation)
        receipt=dict(mode='LIVE',test='gate-phase',board_uid=uid,channel=ch,fixture_id=None,
            measured_utc=wrapped['started_utc'],status=('COMPLETE' if wrapped['status']=='ERROR' else 'PASS') if validation['pass_'] else 'FAIL',
            protocol=dict(method='DAC-A-ISERDES-gate-phase-v1',codes=scan_codes(100),
                sample_hz=cfg['measurement_configuration']['reference_mhz']*24e6,gate_period_bins=48,
                minimum_functional_excursion_ns=5,settling_s=report['args']['settle'],calibrated=False,parent_status=wrapped['status']),
            source_files=sources,validation=[dict(file='validation.json',key='pass_',equals=True)],
            channel_checks=[dict(file='validation.json',key='physical_channel')],
            connections=dict(slot=7,rj45_port=int(port),phase_lanes=lanes),metrics=metrics,curves=curves,notes=notes,
            limits='Occupancy-weighted sampled centroid; configured LHC timebase, not calibrated delay/jitter. Nearest-continuation unwrap; discontinuities retained. DAC-A zero command corroborated by phase return, no hardware code readback.')
        if report['args'].get('bidirectional',False):receipt['protocol']['bidirectional']=True
        write(out/'campaign-result.json',receipt);print('gate-phase',ch,receipt['status'],flush=True)


def normalize(kind,source,output,root,bid,retain_failed=False):
    if kind=='gate-phase' and (Path(root)/'session.json').is_file():
        return normalize_phase_session(source,output,root,retain_failed)
    report=read(source/'status.json')
    clock40=kind=='tdc' and 'expected_build' in report
    if clock40:
        report['pass_']=report['pass'];report['normalization_schema']='clock40 aliases; native status retained separately'
        report['executed_sources']={'sources/'+name+'.py':v['sha256'] for name,v in report['source_versions'].items()}
        report['final']['cfd_enabled']=report['final']['cfd_enable'];report['final']['selected_port']=report['final']['cfd_port']
        for point in report['statistics']:
            point.update(fine_mean_circular=point['fine']['mean_circular'],fine_std_circular=point['fine']['std_circular'],fine_histogram=point['fine']['histogram'],coarse_histogram=point['coarse']['histogram'])
    if not report['pass_'] or not report.get('finished_utc'):raise ValueError('Native acquisition incomplete')
    session_context=None
    if (Path(root)/'session.json').is_file():
        directory,state,cfg,wrapped=session_context_for(root,source,retain_failed)
        session_context=directory;uid=state['board_uid']
        channels=report['expected_channels']
        assignments={str(ch):None for ch in channels}
        if set(channels)!=set(wrapped['channels']):raise ValueError('Wrong session fitting inventory')
        for port,ch in enumerate(channels):
            if wrapped['mapping'][str(port)]['physical_channel']!=ch:raise ValueError('Discovery/TDC physical map mismatch')
    else:
        c=Campaign(root)
        with c.locked():
            directory,batch=c.batch(bid);c.check_identity(directory,batch);cfg=read(directory/'station.json');uid=c.data['board_uid']
        channels=report['expected_channels'] if kind=='tdc' else report['channels']
        assignments=batch['assignments']
        if set(channels)!=set(batch['channels']):raise ValueError('Wrong fitting inventory')
        for port,ch in enumerate(channels):
            if batch['connections'][str(ch)]['rj45_port']!=port:raise ValueError('Physical channel/port order differs from confirmed fitting')
    validation=validate_tdc(source,report) if kind=='tdc' else validate_gate(source,report)
    for name,expected in report['executed_sources'].items():
        if digest(source/name)!=expected:raise ValueError('Executed source snapshot mismatch')
    hardware=dict(pm_build=f"{(report['final']['pm_build'] if kind=='tdc' else report['pm_identity'][2]):08x}",kasli_build=dict(ABI='CFD4',expected_bit_sha256=cfg['measurement_configuration']['kasli_bit_sha256']),clock_profile=dict(reference_mhz=cfg['measurement_configuration']['reference_mhz'],adc_rate='2x reference',kasli_rate='3x reference'),cpld_gate_mode='original INTA/INTB enabled, nominal20MHz')
    output.mkdir(parents=True,exist_ok=False)
    for port,ch in enumerate(channels):
        out=output/f'ch{ch:02d}';acq=out/'acquisition';acq.mkdir(parents=True);shutil.copy2(source/'status.json',acq/'native-status.json');write(acq/'status.json',report);shutil.copytree(source/'sources',acq/'sources')
        sources=['acquisition/'+name for name in report['executed_sources']]
        (out/'analysis-sources').mkdir()
        for name in [Path(__file__),CFD/'phase_estimator.py',HDMI_CHECK]+([clock40_analysis_source()] if clock40 else []):
            shutil.copy2(name,out/'analysis-sources'/name.name);sources.append('analysis-sources/'+name.name)
        if session_context is not None:
            from fixture_batch import archive_session_context
            sources+=archive_session_context(session_context,source,out)
            for filename in ('campaign.py','fixture_batch.py','board_session.py','identity.py','lease.py'):
                shutil.copy2(Path(__file__).with_name(filename),out/'analysis-sources'/filename);sources.append('analysis-sources/'+filename)
        metrics=[];curves=[];notes=[];passed=True
        if kind=='tdc':
            labels=[row['label'] for row in report['captures'] if row['label'].startswith(f'p{port}-')]
            for label in labels:shutil.copytree(source/label,acq/label)
            points=sorted([p for p in report['statistics'] if p['channel']==ch],key=lambda p:p['phase_bin'])
            if [p['phase_bin'] for p in points]!=list(range(24,49)):raise ValueError('Missing TDC phase positions')
            x=[p['delay_ns'] for p in points];y=unwrap([p['fine_mean_circular'] for p in points],128);y=[v-y[0] for v in y];fit=statistics.linear_regression(x,y);residual=max(abs(v-(fit.slope*t+fit.intercept)) for t,v in zip(x,y))
            passed=-60<fit.slope< -20 and residual<10
            for name,value,unit in [('slope',fit.slope,'fine code/ns'),('max_fit_residual',residual,'fine code'),('max_circular_spread',max(p['fine_std_circular'] for p in points),'fine code'),('events',3200,'event')]:metrics.append(dict(name=name,value=value,unit=unit))
            curves=[dict(name='tdc_response',x=x,y=y,x_unit='ns',y_unit='fine code'),dict(name='tdc_spread',x=x,y=[p['fine_std_circular'] for p in points],x_unit='ns',y_unit='fine code')]
            protocol=dict(method='finite-OSERDES-TDC-phase-v1',hardware_configuration=hardware,phase_slots=list(range(24,49)),sample_hz=report['sample_hz_assumed'],events_per_phase=128,discovery_events=16,response_slope_window=[-60,-20],maximum_residual_fine_codes=10)
            limits='Fine modulo128 unwrapped by nearest continuation; coarse fields retained without repair. Programmed slot1.0396ns assumes40.0787MHz; not calibrated TDC timing or intrinsic jitter'
        else:
            selected=[p for p in report['points'] if p['afe']==ch]
            for point in selected:
                name=f"ch{ch:02d}-{point['index']:03d}-{point['code']:05d}.json.gz";shutil.copy2(source/name,acq/name)
            for bank,lane in zip('AB',[8+2*port,9+2*port]):
                values=[p['lanes'][str(lane)] for p in selected]
                valid=[(point,value) for point,value in zip(selected,values) if 'mean_bin' in value]
                metrics.append(dict(name='valid_points',bank=bank,value=len(valid),unit='point'))
                if len(valid)!=101:passed=False
                if not valid:continue
                y=unwrap([v['mean_bin'] for p,v in valid],48);y=[(v-y[0])*1e9/(40.0787e6*24) for v in y];span=max(y)-min(y);step=max(abs(b-a) for a,b in zip(y,y[1:]));passed &= span>=5
                for name,value,unit in [('observed_excursion',span,'ns'),('end_to_end',y[-1],'ns'),('largest_step',step,'ns'),('max_spread',max(v['spread_bins'] for p,v in valid)*1e9/(40.0787e6*24),'ns')]:metrics.append(dict(name=name,bank=bank,value=value,unit=unit))
                curves.append(dict(name='gate_phase',bank=bank,x=[p['code'] for p,v in valid],y=y,x_unit='DAC code',y_unit='ns'))
                if step>2e9/(40.0787e6*24):notes.append(f'Gate{bank}: adjacent phase step {step:.3f}ns exceeds two sampler bins. Retained observed excursion is not a certified continuous tuning range')
            protocol=dict(method='DAC-A-ISERDES-gate-phase-v1',hardware_configuration=hardware,codes=scan_codes(100),sample_hz=40.0787e6*24,gate_period_bins=48,capture_words=4095,minimum_functional_excursion_ns=5)
            limits='Occupancy-weighted sampled phase centroid; nominal1.0396ns bins and49.9ns gate period. Nearest-continuation unwrap; discontinuities retained. No calibrated sub-bin precision or independent-edge sqrt(N) uncertainty. DAC A commanded0000 at cleanup, without hardware code readback'
        checks=dict(pass_=bool(passed),physical_channel=ch,raw=validation);write(out/'validation.json',checks)
        receipt=dict(mode='LIVE',test=kind,board_uid=uid,channel=ch,fixture_id=assignments[str(ch)],measured_utc=report['started_utc'],status='PASS' if passed else 'FAIL',protocol=protocol,source_files=sources,validation=[dict(file='validation.json',key='pass_',equals=True)],channel_checks=[dict(file='validation.json',key='physical_channel'),dict(file='acquisition/status.json',key='expected_channels' if kind=='tdc' else 'channels')],connections=dict(slot=7,rj45_port=port,phase_lanes=[8+2*port,9+2*port],stimulus_dio=4*port),metrics=metrics,curves=curves,limits=limits,notes=notes)
        if session_context is not None and wrapped['status']=='ERROR':
            receipt['status']='COMPLETE'
            receipt['protocol']['parent_status']='ERROR'
            receipt['notes'].append('Complete TDC raw stage revalidated; parent timing batch failed later. No acceptance promotion from an ERROR parent.')
        write(out/'campaign-result.json',receipt);print(kind,ch,receipt['status'],flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('kind',choices=['tdc','gate-phase'])
    for key in ['source','out','root']:p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--batch',required=True)
    p.add_argument('--retain-failed-parent',action='store_true',help='Revalidate complete raw stages from a closed ERROR parent; never promote its cases to PASS')
    a=p.parse_args();normalize(a.kind,a.source,a.out,a.root,a.batch,a.retain_failed_parent)
if __name__=='__main__':main()
