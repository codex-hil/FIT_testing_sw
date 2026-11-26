#!/usr/bin/env python3
"""Normalize the shared normal20 integrator characterization, strictly offline.

Replays the executed plot_balance20 analysis with its retained decoder. COMPLETE
means characterized with raw revalidation; manufacturing acceptance is separate.
"""
import argparse
import ast
import contextlib
import csv
import json
from pathlib import Path
import shutil
import runpy
import statistics
import struct
import sys
import board_session as b


def context(root,source,retain_failed=False):
    directory,state,cfg=b.load_session(root);b.verify(directory)
    source=Path(source).resolve();parent=source.parent
    if not parent.is_relative_to(directory) or str(parent.relative_to(directory)) not in state['measurements']:
        raise ValueError('Balance source not registered in selected session')
    wrapper=b.read(parent/'measurement.json');channel=cfg.get('stimulated_channel')
    failed=retain_failed and wrapper['status']=='ERROR' and wrapper.get('finished_utc') and wrapper.get('error') and wrapper.get('cleanup')
    if wrapper['test']!='balance' or (wrapper['status']!='COMPLETE' and not failed) or wrapper['board_uid']!=state['board_uid'] or wrapper.get('integrator_channel')!=channel:
        raise ValueError('Incomplete/mismatched balance wrapper')
    final_identity='identity_after' if 'identity_after' in wrapper else 'identity_cleanup'
    if any(wrapper[key]['uid']!=state['board_uid'] for key in ('identity_before',final_identity)):
        raise ValueError('Balance physical identity mismatch')
    if channel not in cfg['fitted_channels'] or not cfg['channels'][str(channel)].get('integrator_connected'):
        raise ValueError('Balance input route not declared connected')
    raw=b.read(source/'native/status.json')
    if raw['board_uid']!=state['board_uid'] or 'PM12-K7-'+raw['DNA']!=state['board_uid'] or raw['physical_channel']!=channel:
        raise ValueError('Balance native physical UID/channel mismatch')
    expected=cfg['expected_build_id'];expected=int(expected,16) if isinstance(expected,str) else expected
    if raw['fpga']!=[0x504d1202,0x10002,expected]:raise ValueError('Balance native FPGA build mismatch')
    native_failed=failed and not raw['complete'] and raw.get('error')
    if (not native_failed and (not raw['complete'] or raw.get('error'))) or raw['cleanup_errors'] or raw['adc_phase_code']!=32768:
        raise ValueError('Balance acquisition/cleanup incomplete')
    if raw['dac_channels']!=cfg['channels'][str(channel)]['integrator_dac_channels']:
        raise ValueError('Balance input DAC route mismatch')
    return directory,state,cfg,wrapper,raw


def replay_failed_buffers(source,raw):
    """Replay the exact retained numerical functions, without hardware imports."""
    import importlib.util
    native=Path(source)/'native'
    for name,expected in raw['sources'].items():
        path=(native/name).resolve()
        if not path.is_relative_to(native.resolve()) or b.sha(path)!=expected:raise ValueError('Executed source snapshot mismatch')
    tree=ast.parse((native/'sources/__main__.py').read_text())
    functions=[node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name in ('align','point_mean')]
    if len(functions)!=2:raise ValueError('Missing retained balance numerical functions')
    scope={'statistics':statistics}
    exec(compile(ast.Module(body=functions,type_ignores=[]),'retained-balance-numerics','exec'),scope)
    spec=importlib.util.spec_from_file_location('retained_balance_adc_decode',native/'sources/adc_decode.py')
    decoder=importlib.util.module_from_spec(spec);spec.loader.exec_module(decoder)
    references={};replayed=[];curves=[]
    if not raw['points']:raise ValueError('No captured balance points')
    for point in raw['points']:
        if sorted(c['bank'] for c in point['captures'])!=[0,0,0,1,1,1]:raise ValueError('Incomplete captured balance point')
        for cap in point['captures']:
            path=(native/cap['file']).resolve()
            if not path.is_relative_to(native.resolve()):raise ValueError('Raw buffer path escapes acquisition')
            words=struct.unpack('<4096H',path.read_bytes());bank=cap['bank'];samples,timing=decoder.decode(words,bank)
            observed={'file':cap['file'],'bank':bank,'minimum':min(samples),'maximum':max(samples)}
            try:
                pair=scope['align'](samples,references.get(bank))
                references.setdefault(bank,pair['template'])
            except ValueError as error:
                if cap['valid'] or cap.get('error')!=str(error):raise ValueError('Invalid-buffer decision differs from retained numerical replay')
                observed.update(valid=False,error=str(error))
            else:
                if not cap['valid'] or pair!=cap['pair'] or json.loads(json.dumps(timing))!=cap['timing']:
                    raise ValueError('Valid-buffer analysis differs from retained numerical replay')
                observed.update(valid=True,pair=pair)
            replayed.append(observed)
            if point['stage']=='baseline' and sum(c['bank']==bank for c in replayed)==1:
                curves.append(dict(name='baseline_waveform',bank='AB'[bank],x=list(range(len(samples))),y=samples,x_unit='sample',y_unit='code'))
        if point['means']!=[scope['point_mean'](point,bank) for bank in (0,1)]:raise ValueError('Point means differ from retained analysis')
    if {str(k):v for k,v in references.items()}!=raw['references']:raise ValueError('Reference templates differ from raw replay')
    return replayed,curves


def normalize_failed(source,output,directory,state,cfg,wrapper,raw):
    replayed,curves=replay_failed_buffers(source,raw)
    output.mkdir(parents=True,exist_ok=False);shutil.copytree(source,output/'acquisition')
    tools=output/'analysis-sources';tools.mkdir();sources=[]
    for name in ('campaign_balance_adapter.py','board_session.py','fixture_batch.py','identity.py','lease.py'):
        shutil.copy2(Path(__file__).with_name(name),tools/name);sources.append('analysis-sources/'+name)
    from fixture_batch import archive_session_context
    sources+=archive_session_context(directory,source,output)
    sources += ['acquisition/'+str(p.relative_to(source)) for p in source.rglob('*') if p.is_file()]
    channel=raw['physical_channel'];check=dict(pass_=True,physical_channel=channel,raw_replay_identical=True,
        acquisition_status='ERROR',captures=replayed,error=raw['error'])
    b.write(output/'validation.json',check)
    metrics=[dict(name='raw_buffers',bank=label,value=sum(c['bank']==bank for c in replayed),unit='buffer') for bank,label in enumerate('AB')]
    metrics += [dict(name='valid_buffers',bank=label,value=sum(c['bank']==bank and c['valid'] for c in replayed),unit='buffer') for bank,label in enumerate('AB')]
    result=dict(mode='LIVE',board_uid=state['board_uid'],test='integrator',channel=channel,fixture_id=None,
        measured_utc=raw['started_utc'],status='ERROR',protocol=dict(method=raw['protocol'],parent_status=wrapper['status'],adc_phase_code=raw['adc_phase_code'],reference_mhz=cfg['measurement_configuration']['reference_mhz'],calibrated=False),
        source_files=sources,validation=[dict(file='validation.json',key='pass_',equals=True)],channel_checks=[dict(file='validation.json',key='physical_channel')],metrics=metrics,curves=curves,
        connections=dict(usb_input='J6',stimulus_channel=channel,dac_channels=raw['dac_channels']),
        notes=[raw['error'],'Raw validation PASS means identical offline replay of the failed acquisition, not integrator acceptance.'],
        limits='Incomplete characterization; original error and every raw buffer retained. No balance root, gain or manufacturing PASS inferred.')
    b.write(output/'campaign-result.json',result);print(json.dumps(dict(test='integrator',channel=channel,status='ERROR')));return result


def normalize(source,output,root,retain_failed=False):
    source=Path(source);output=Path(output)
    directory,state,cfg,wrapper,raw=context(root,source,retain_failed)
    if not raw['complete']:return normalize_failed(source,output,directory,state,cfg,wrapper,raw)
    output.mkdir(parents=True,exist_ok=False);shutil.copytree(source,output/'acquisition')
    tools=output/'analysis-sources';tools.mkdir();sources=[]
    for path in [Path(__file__)]+[Path(__file__).with_name(name) for name in ('campaign.py','fixture_batch.py','board_session.py','identity.py','lease.py')]:
        shutil.copy2(path,tools/path.name);sources.append('analysis-sources/'+path.name)
    for name,expected in raw['sources'].items():
        if b.sha(source/'native'/name)!=expected:raise ValueError('Balance executed-source snapshot mismatch')
        sources.append('acquisition/native/'+name)
    decoders=[name for name in raw['sources'] if Path(name).name=='adc_decode.py']
    if len(decoders)!=1:raise ValueError('Missing/ambiguous executed ADC decoder')
    shutil.copy2(source/'native'/decoders[0],tools/'adc_decode.py')
    shutil.copy2(source/'analysis/executed-analysis.py',tools/'plot_balance20.py')
    sources+=['analysis-sources/adc_decode.py','analysis-sources/plot_balance20.py']
    previous_argv=sys.argv;sys.path.insert(0,str(tools))
    try:
        sys.argv=[str(tools/'plot_balance20.py'),'--run',str(output/'acquisition/native'),'--out',str(output/'recomputed-analysis')]
        with (output/'replay.log').open('w') as log,contextlib.redirect_stdout(log):
            runpy.run_path(str(tools/'plot_balance20.py'),run_name='__main__')
    finally:sys.argv=previous_argv;sys.path.remove(str(tools))
    calculated=b.read(output/'recomputed-analysis/summary.json')
    if calculated!=b.read(source/'analysis/summary.json'):raise ValueError('Balance analysis differs when rebuilt from raw buffers')
    from fixture_batch import archive_session_context
    sources+=archive_session_context(directory,source,output)
    channel=raw['physical_channel'];metrics=[];curves=[]
    with (output/'recomputed-analysis/measurements.csv').open() as stream:rows=list(csv.DictReader(stream))
    for bank,label in enumerate('AB'):
        for name,value in calculated['fits'][label].items():
            metrics.append(dict(name=name,bank=label,value=value,unit='code/V' if 'slope' in name else 'V' if name.endswith('_V') else 'code'))
        metrics.append(dict(name='common_translation_gain',bank=label,
            value=calculated['common_fits'][label]['slope_code_per_common_V'],unit='code/V'))
        for stage,xkey,curve in [('fine','delta_V','ramp_response'),('common','common_translation_V','common_translation')]:
            selected=[row for row in rows if row['stage']==stage and row['bank']==label and row['target_bank']==str(bank)]
            curves.append(dict(name=curve,bank=label,x=[float(row[xkey]) for row in selected],
                y=[float(row['mean_change_code']) for row in selected],x_unit='commanded V',y_unit='code'))
    check=dict(pass_=True,physical_channel=channel,raw_replay_identical=True,validated_buffers=calculated['validated_buffers'],
               acquisition_status='COMPLETE',acceptance='NOT_EVALUATED: manufacturing tolerances not specified for this characterization')
    b.write(output/'validation.json',check)
    result=dict(mode='LIVE',board_uid=state['board_uid'],test='integrator',channel=channel,fixture_id=None,
        measured_utc=raw['started_utc'],status='COMPLETE',
        protocol=dict(method='normal20-reference-registered-balance-v1',adc_phase_code=32768,
            reference_mhz=cfg['measurement_configuration']['reference_mhz'],adc_sample_hz_assumed=cfg['measurement_configuration']['reference_mhz']*2e6,
            dac_channels=raw['dac_channels'],fine_step_V=.0001,repeats=3,calibrated=False),
        source_files=sources,validation=[dict(file='validation.json',key='pass_',equals=True)],
        channel_checks=[dict(file='validation.json',key='physical_channel')],
        metrics=metrics,curves=curves,connections=dict(usb_input='J6',stimulus_channel=channel,dac_channels=raw['dac_channels']),
        limits='Characterization of registered adjacent-sample balance with signed fine crossing, common translation and returns. COMPLETE is not manufacturing PASS. Configured LHC timebase and commanded voltages; no calibrated current null, intrinsic bias or jitter claim.')
    b.write(output/'campaign-result.json',result);print(json.dumps(dict(test='integrator',channel=channel,status='COMPLETE')))
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('source','out','root'):parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--retain-failed',action='store_true',help='Replay captured buffers of a closed ERROR acquisition and preserve ERROR')
    args=parser.parse_args();normalize(args.source,args.out,args.root,args.retain_failed)
