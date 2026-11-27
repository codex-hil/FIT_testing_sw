"""Offline partial dossier for an explicitly selected board or transport acquisition.

Keeps the full 89-case matrix. NOT_RUN is evidence of a gap, never a passed
measurement. No historical board results are imported and no hardware is opened.
"""
import argparse
import json
import shutil
import subprocess
from pathlib import Path

import board_session as b
import board_check
import transport_check
import dossier

BOARD = ('jtag', 'mcu', 'i2c', 'hdmi', 'ethernet')
CHANNEL = ('cfd-monitor', 'cfd-dacs', 'gate-phase', 'tdc', 'adc-dc', 'adc-lines', 'integrator')


def matrix():
    return [(test + ':board', test, None) for test in BOARD] + [
        (f'{test}:{ch}', test, ch) for test in CHANNEL for ch in range(1, 13)]


def build(session, measurement, out, related=(), additional=(), boundary_measurement=None, failed_sessions=(), related_sessions=(), unbound_enrollments=()):
    session, state, cfg = b.load_session(session)
    b.verify(session)
    measurement = Path(measurement).resolve()
    if not measurement.is_relative_to(session) or str(measurement.relative_to(session)) not in state['measurements']:
        raise ValueError('Select an explicit registered measurement from this session')
    record = b.read(measurement / 'measurement.json')
    if record['test'] not in ('board-final','transport','hdmi-connector') or record['board_uid'] != state['board_uid']:
        raise ValueError('Expected board-final/transport receipt for this UID')
    if not record.get('finished_utc'):
        raise ValueError('Acquisition still open')
    # Re-run the shared analysis, including all binary buffers. An ERROR never
    # inherits a PASS from some successful intermediate field.
    validation=None
    transport_only=record['test']=='transport'
    hdmi_only=record['test']=='hdmi-connector'
    if record['status']=='PASS':
        if transport_only:
            transport_check.validate_transport(record,measurement)
            validation=dict(transport_bytes_compared=record['bytes_compared'],scope=record['scope'])
        else:validation=board_check.validate(measurement)
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    source = out / 'source'
    shutil.copytree(session, source / 'session', ignore=shutil.ignore_patterns('jtag-work', '__pycache__'))
    related_records=[];related_findings=[];session_records=[]
    for path in map(lambda p:Path(p).resolve(),unbound_enrollments):
        item=b.read(path/'enrollment.json')
        if item.get('board_uid') is not None or item.get('status')!='ERROR' or not item.get('finished_utc'):
            raise ValueError('Expected a closed unbound enrollment error, not a DUT measurement')
        if b.read(path/'files.sha256.json')!=b.files(path):raise ValueError('Unbound enrollment evidence changed')
        if out.is_relative_to(path):raise ValueError('Output inside enrollment evidence')
        target=source/'unbound-enrollments'/path.name
        shutil.copytree(path,target,ignore=shutil.ignore_patterns('jtag-work','__pycache__'))
        related_records.append(dict(path=str(target.relative_to(source)),manifest_sha256=b.sha(path/'files.sha256.json'),scope='Unbound admission error; no measured DUT UID and no acceptance inferred'))
        related_findings.append('Unbound admission '+path.name+': '+item.get('error','see raw log')+'; not assigned as a DUT measurement')
    for other in map(lambda p:Path(p).resolve(),related_sessions):
        directory,other_state,_=b.load_session(other);b.verify(directory)
        if other_state['board_uid']!=state['board_uid'] or other_state['status']!='READY':raise ValueError('Expected guarded same-UID related session')
        if out.is_relative_to(directory):raise ValueError('Output must be outside related session')
        registered=set(other_state['measurements'])
        if any(str(path.relative_to(directory)) not in registered for path in (directory/'measurements').iterdir() if path.is_dir()):raise ValueError('Related session contains unregistered acquisition')
        dest=source/'related-sessions'/state['board_uid']/directory.name
        shutil.copytree(directory,dest,ignore=shutil.ignore_patterns('jtag-work','__pycache__'))
        session_records.append(dict(original=str(directory),copied=str(dest.relative_to(source)),station_sha256=other_state['station_sha256']))
    for failed in map(lambda p:Path(p).resolve(),failed_sessions):
        directory,failed_state,_=b.load_session(failed);b.verify(directory)
        if failed_state['board_uid']!=state['board_uid'] or failed_state['status']!='ERROR':
            raise ValueError('Expected failed session of the same physical UID')
        if out.is_relative_to(directory):raise ValueError('Output must be outside failed session')
        manifest=directory/'files.sha256.json'
        if manifest.exists() and b.read(manifest)!=b.files(directory):raise ValueError('Failed-session manifest differs')
        dest=source/'failed-sessions'/state['board_uid']/directory.name
        shutil.copytree(directory,dest,ignore=shutil.ignore_patterns('jtag-work','__pycache__'))
        related_records.append(dict(path=str(dest.relative_to(source)),
            integrity_scope='Original error-session manifest verified' if manifest.exists() else 'Historical failed session has no original root manifest; package hashes the retained copy, not a successful acquisition'))
        related_findings.append('Failed session '+directory.name+': '+failed_state.get('error','see raw logs'))
    for path in map(lambda p:Path(p).resolve(),related):
        if out.is_relative_to(path):raise ValueError('Output must be outside related evidence')
        if b.read(path/'files.sha256.json')!=b.files(path):raise ValueError('Related evidence modified')
        descriptor=next((path/name for name in ('result.json','plan.json','coherency.json','enrollment.json') if (path/name).is_file()),None)
        if descriptor is None or b.read(descriptor)['board_uid']!=state['board_uid']:raise ValueError('Related evidence UID missing/different')
        item=b.read(descriptor)
        if item.get('status')=='ERROR':related_findings.append('Related batch ERROR: '+path.name+'; '+item.get('error','see raw receipt'))
        if item.get('startup_first_request_passed') is False:related_findings.append('First startup request failed in '+path.name+'; later discovery never qualifies first-startup reliability')
        if item.get('private_clock_check',{}).get('status') in ('FAIL','NOT_READY'):
            related_findings.append('Initial private clock readiness '+item['private_clock_check']['status']+' in '+path.name+'; any later prepared warm link never qualifies unassisted startup')
        if item.get('private_link_preparation',{}).get('status'):
            related_findings.append('Explicit private-PHY setup preparation '+item['private_link_preparation']['status']+' in '+path.name+'; initial failure retained separately')
        if item.get('buffer_coherency')=='FAIL':
            related_findings.extend('Retained analysis '+path.name+': ADC buffer coherency ch'+str(row['channel'])+' bank'+str(row['bank'])+': '+row['coherency']+'; '+row.get('error','see raw evidence') for row in item['channels'] if row['coherency']!='PASS')
        target=source/'related'/path.name
        shutil.copytree(path,target,ignore=shutil.ignore_patterns('jtag-work','__pycache__'))
        related_records.append(dict(path=str(target.relative_to(source)),manifest_sha256=b.sha(path/'files.sha256.json')))
    tools = source / 'offline-tools'
    tools.mkdir()
    for name in ('board_session.py', 'board_check.py', 'transport_check.py','mcu_analysis.py', 'identity.py', 'lease.py', 'dossier.py', 'session_board_export.py','offline_replay.py','SESSION_ANALYSIS.md'):
        shutil.copy2(b.HERE / name, tools / name)
    repo = b.HERE.parents[2]
    provenance = {'git_head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=repo, text=True).strip(),
                  'selected_measurement': str(measurement.relative_to(session)),
                  'station_sha256': state['station_sha256'],
                  'offline_analysis': validation}
    provenance['related_evidence']=related_records
    provenance['primary_session_name']=session.name
    provenance['related_sessions']=session_records
    import importlib.metadata
    import sys
    provenance['analysis_environment']=dict(python=sys.version,packages={})
    for package in ('numpy','matplotlib'):
        try:provenance['analysis_environment']['packages'][package]=importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:pass
    (source / 'git-diff.patch').write_bytes(subprocess.check_output(['git', 'diff', '--binary'], cwd=repo))
    b.write(source / 'provenance.json', provenance)
    if validation is not None:b.write(source/'board-validation.json',validation)
    required = matrix()
    extra={}
    boundary_selected=None
    if boundary_measurement is not None:
        import boundary
        path=Path(boundary_measurement).resolve()
        native=b.read(path/'result.json')
        if native['board_uid']!=state['board_uid'] or native['test']!='jtag' or not native.get('finished_utc'):
            raise ValueError('Boundary acquisition UID/test/completion mismatch')
        checked=boundary.verify(path)
        dest=source/'selected-boundary'
        shutil.copytree(path,dest,ignore=shutil.ignore_patterns('jtag-work','__pycache__'))
        for name in ('boundary.py','station.py','test_board.py'):
            shutil.copy2((b.PM if name=='test_board.py' else b.HERE)/name,tools/name)
        shutil.copy2(b.PM/'pinmap.json',tools/'pinmap.json')
        metrics=[]
        for stage in ('gateware','boundary','controls'):
            for field,unit in (('matched','connection'),('total','connection'),('vectors','vector'),('repeats','cycle')):
                value=checked.get('stages',{}).get(stage,{}).get(field)
                if value is not None:metrics.append(dict(name=stage+'_'+field,value=value,unit=unit))
        boundary_selected=dict(native,measured_utc=native['finished_utc'],
            offline_validation=checked,curves=[],metrics=metrics,
            basis='Explicit same-UID boundary acquisition revalidated offline; native/restoration ERROR remains ERROR',
            original_summary='selected-boundary/result.json',
            source_files=['selected-boundary/'+str(p.relative_to(dest)) for p in dest.rglob('*') if p.is_file()]+['provenance.json'])
    for entry in additional:
        case,path=entry.split('=',1);path=Path(path).resolve()
        if case in extra or case not in {row[0] for row in required}:raise ValueError('Unknown/duplicate explicit additional case')
        item=b.read(path);test,channel=case.split(':',1)
        if channel=='board':raise ValueError('Additional channel receipts cannot replace board checks')
        if item.get('board_uid')!=state['board_uid'] or item.get('test')!=test or item.get('channel')!=int(channel):raise ValueError('Additional receipt UID/test/channel mismatch')
        if out.is_relative_to(path.parent):raise ValueError('Output must be outside additional receipt source')
        dest=source/'additional'/case.replace(':','-')
        shutil.copytree(path.parent,dest,ignore=shutil.ignore_patterns('jtag-work','__pycache__'))
        extra[case]=(item,str(dest.relative_to(source)),path.name)
    selections = []
    for case, test, channel in required:
        status = 'NOT_RUN'
        basis = ('No stimulated channel measurement selected in this batch' if channel else
                 'Boundary scan not executed; DNA identification does not substitute for boundary scan')
        metrics = []
        if test in (('hdmi',) if hdmi_only else ('mcu','i2c','ethernet') if transport_only else ('mcu', 'i2c', 'hdmi', 'ethernet')):
            status = 'PASS_FUNCTIONAL' if validation else record['status']
            basis = ('Shared transport_check.validate_transport; finite frozen-buffer functional scope only'
                     if transport_only else 'Shared board_check.validate; finite functional scope only')
            if test == 'i2c':
                # INA replies are retained observations, with no calibrated
                # rail/current acceptance or fitting assumptions introduced here.
                status = 'COMPLETE' if validation else record['status']
                basis = 'Sensor replies recorded; numerical rail/current acceptance not evaluated'
            if validation and test == 'ethernet':
                metrics = [{'name': 'transport_bytes_compared', 'value': validation['transport_bytes_compared'], 'unit': 'byte'}]
            if validation and test == 'hdmi':
                metrics = [{'name': 'signature_trials', 'value': validation['hdmi_trials'], 'unit': 'trial'}]
        relative = 'receipts/' + case.replace(':', '-') + '.json'
        (source / 'receipts').mkdir(exist_ok=True)
        receipt = {'board_uid': state['board_uid'], 'channel': channel, 'test': test,
                   'status': status, 'method': 'session-transport-partial-v1' if transport_only else 'session-board-check-partial-v1', 'basis': basis,
                   'measured_utc': record['finished_utc'] if status != 'NOT_RUN' else None,
                   'source_files': ['session/session.json', 'session/station.json',
                                    'session/' + str(measurement.relative_to(session)) + '/measurement.json',
                                    'provenance.json'],
                   'metrics': metrics, 'curves': [],
                   'scope': 'No boundary links, calibrated analog acceptance, BER, jitter or power fault injection'}
        if case in extra:
            item,prefix,filename=extra[case]
            receipt=dict(item,method=item.get('method',item.get('protocol',{}).get('method')),
                         basis='Explicit shared offline normalization selected for this case; see original method/limits',
                         original_summary=prefix+'/'+filename,
                         source_files=[prefix+'/'+name for name in item.get('source_files',[])]+[prefix+'/'+filename,'provenance.json'])
            if not receipt['method']:raise ValueError('Additional receipt lacks method')
            status=receipt['status'];basis=receipt['basis']
        if case=='jtag:board' and boundary_selected is not None:
            receipt=boundary_selected;status=receipt['status'];basis=receipt['basis']
        b.write(source / relative, receipt)
        selections.append(dict(case=case, test=test, channel=channel, source=str(source.relative_to(out)),
                               receipt=relative, status=status, method=receipt['method'],
                               basis=basis, measured_utc=receipt['measured_utc']))
    gaps = [r['case'] + ': ' + r['status'] for r in selections if r['status'] not in ('PASS', 'PASS_FUNCTIONAL')]
    spec = {'board_uid': state['board_uid'], 'scope': 'PARTIAL current-session '+('transport' if transport_only else 'board')+' checks; full 89-case matrix retained',
            'required_cases': [c for c, _, _ in required], 'selections': selections,
            'open_items': gaps + related_findings + ['Fixture factory labels/photos and independent physical wiring verification incomplete; owner-declared routes recorded, no channel acceptance inferred from transport'],
            'scope_exclusions': ['No other-board results imported', 'No automatic clock/CPLD/MCU programming'],
            'identities': [state['identity']]}
    if any(row.get('command')=='RS' and 'FPGA not ready' in row.get('reply','') for row in record.get('mcu',{}).get('records',[])):
        spec['open_items'].append('MCU RS reports FPGA not ready although endpoint binding passes; raw reply retained')
    b.write(out / 'EXPLICIT_SELECTION.json', spec)
    result = dossier.build(out / 'EXPLICIT_SELECTION.json', out / 'dossier')
    dossier.export(out / 'dossier', out / 'report-inputs')
    return result


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--session', type=Path, required=True)
    p.add_argument('--measurement', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--related',type=Path,action='append',default=[],help='Explicit same-UID hashed batch/plan/analysis evidence')
    p.add_argument('--case-receipt',action='append',default=[],help='Explicit case=normalized-receipt.json; no newest-file selection')
    p.add_argument('--boundary',type=Path,help='Explicit closed same-UID JTAG acquisition, including failed restoration')
    p.add_argument('--failed-session',type=Path,action='append',default=[],help='Explicit failed same-UID session, including raw identity/tool logs')
    p.add_argument('--related-session',type=Path,action='append',default=[],help='Complete guarded same-UID session needed to replay selected cases from another session')
    p.add_argument('--unbound-enrollment',type=Path,action='append',default=[],help='Closed admission error with no DUT UID; preserve as explicitly unbound context')
    a = p.parse_args()
    print(json.dumps(build(a.session, a.measurement, a.out,a.related,a.case_receipt,a.boundary,a.failed_session,a.related_session,a.unbound_enrollment), indent=2))
