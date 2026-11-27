#!/usr/bin/env python3
"""Compare phase returns after moving unchanged tester/cable/Kasli-port paths.

Offline only. Reuses raw phase validation; a persistent path does not identify
the tester separately from its cable or Kasli input. No new DUT PASS is inferred.
"""
import argparse
import csv
import json
from pathlib import Path
import shutil
import board_session as b
import campaign_timing_adapter as timing


def classify(before,after):
    if not before and not after:return 'persists_in_same_fixture_path'
    if not before and after:return 'not_reproduced_with_same_fixture_path'
    if before and not after:return 'new_phase_return_failure'
    return 'return_passed_in_both_fittings'


def load_case(path):
    path=Path(path).resolve();root=path.parent;item=b.read(path)
    cfg=b.read(root/'station.json');parent=b.read(root/'session-source/measurement.json')
    manifest=b.read(root/'session-source/files.sha256.json');uid=item['board_uid'];ch=item['channel']
    if item['test']!='gate-phase' or item['mode']!='LIVE' or item['status'] not in ('PASS','FAIL','COMPLETE'):
        raise ValueError('Expected a normalized live phase receipt')
    if b.uid(cfg)!=uid or parent['board_uid']!=uid or ch not in cfg['fitted_channels']:
        raise ValueError('Phase case configuration/parent UID or fitting mismatch')
    if not parent.get('finished_utc') or parent['status'] not in ('COMPLETE','ERROR'):
        raise ValueError('Phase parent still open or unsupported')
    final='identity_after' if 'identity_after' in parent else 'identity_cleanup'
    if any(parent[key]['uid']!=uid for key in ('identity_before',final)):
        raise ValueError('Phase case physical identity mismatch')
    if b.sha(root/'session-source/measurement.json')!=manifest['measurement.json']:
        raise ValueError('Phase parent receipt hash mismatch')
    conn=item['connections'];port=conn['rj45_port'];lanes=conn['phase_lanes']
    mapping=parent['mapping'][str(port)]
    if conn['slot']!=7 or mapping['physical_channel']!=ch or mapping['phase_lanes']!=lanes:
        raise ValueError('Discovered physical port/lane map mismatch')
    raw=root/'acquisition'
    for file in raw.rglob('*'):
        if file.is_file() and '__pycache__' not in file.parts:
            if b.sha(file)!=manifest.get(f'phase-ch{ch:02d}/'+str(file.relative_to(raw))):
                raise ValueError('Raw phase capture differs from sealed acquisition')
    report,validation,_,_,_=timing.validate_phase_scan(raw,cfg['measurement_configuration']['reference_mhz'],lanes,retain_failed=True)
    if report['args']['afe']!=ch:raise ValueError('Native phase channel mismatch')
    if (item['status']=='FAIL')==validation['pass_']:
        raise ValueError('Receipt decision differs from shared raw revalidation')
    if item['status']=='PASS' and parent['status']!='COMPLETE':raise ValueError('PASS from failed parent')
    deltas=[report['result']['restore_phase_deltas_bins'][str(lane)] for lane in lanes]
    return dict(board_uid=uid,channel=ch,slot=7,port=port,lanes=lanes,status=item['status'],
                reference_mhz=cfg['measurement_configuration']['reference_mhz'],
                pm_bit_sha256=cfg['measurement_configuration']['pm_bit_sha256'],
                kasli_bit_sha256=cfg['measurement_configuration']['kasli_bit_sha256'],
                return_deltas_bins=deltas,return_pass=all(abs(value)<=1 for value in deltas),
                raw_captures=validation['captures'],receipt_sha256=b.sha(path))


def compare(before,after,continuity):
    if not continuity:raise ValueError('Explicit unchanged tester/cable/Kasli-port declaration required')
    if len({case['board_uid'] for case in before+after})!=1:raise ValueError('Mixed DUT identities across fixture paths')
    def indexed(cases):
        result={}
        for case in cases:
            key=(case['slot'],case['port'],tuple(case['lanes']))
            if key in result:raise ValueError('Duplicate fixture path')
            result[key]=case
        return result
    old,new=indexed(before),indexed(after)
    if len(old)!=4 or set(old)!=set(new):raise ValueError('Four identical physical fixture paths required')
    rows=[]
    for key in sorted(old):
        a,c=old[key],new[key]
        for field in ('board_uid','reference_mhz','pm_bit_sha256','kasli_bit_sha256'):
            if a[field]!=c[field]:raise ValueError('DUT/clock/artifact differs between fittings: '+field)
        if a['channel']==c['channel']:raise ValueError('Fixture was not moved to another physical channel')
        rows.append(dict(slot=key[0],rj45_port=key[1],phase_lanes=list(key[2]),
            before_channel=a['channel'],after_channel=c['channel'],before_status=a['status'],after_status=c['status'],
            before_return_deltas_bins=a['return_deltas_bins'],after_return_deltas_bins=c['return_deltas_bins'],
            classification=classify(a['return_pass'],c['return_pass'])))
    return dict(board_uid=before[0]['board_uid'],status='COMPLETE',operator_declared_same_fixture_paths=True,
        rows=rows,limits='Association with the whole tester/cable/Kasli-port path only; no isolation of an individual component. One before/after trial does not establish intermittent-fault probability. Configured LHC timebase, no calibrated delay claim.')


def snapshot(path,destination):
    source=Path(path).parent;destination.mkdir(parents=True)
    shutil.copy2(path,destination/'campaign-result.json');shutil.copy2(source/'station.json',destination/'station.json')
    (destination/'session-source').mkdir()
    for name in ('measurement.json','files.sha256.json'):
        shutil.copy2(source/'session-source'/name,destination/'session-source'/name)
    shutil.copytree(source/'acquisition',destination/'acquisition',ignore=shutil.ignore_patterns('__pycache__'))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--before',type=Path,nargs=4);parser.add_argument('--after',type=Path,nargs=4)
    parser.add_argument('--same-fixture-paths',action='store_true');parser.add_argument('--out',type=Path)
    parser.add_argument('--verify',type=Path);args=parser.parse_args()
    if args.verify:
        root=args.verify;result=b.read(root/'result.json')
        if b.read(root/'files.sha256.json')!=b.files(root):raise ValueError('Comparison evidence changed')
        before=[load_case(p) for p in sorted((root/'before').glob('*/campaign-result.json'))]
        after=[load_case(p) for p in sorted((root/'after').glob('*/campaign-result.json'))]
        if compare(before,after,result['operator_declared_same_fixture_paths'])!=result:raise ValueError('Comparison raw replay differs')
        if args.out:
            if args.out.resolve().is_relative_to(root.resolve()):raise ValueError('Replay output must be outside closed comparison')
            with args.out.open('x') as stream:json.dump(result,stream,indent=2);stream.write('\n')
        print(json.dumps(dict(board_uid=result['board_uid'],integrity='PASS',rows=result['rows']),indent=2));return
    if not args.before or not args.after or not args.out:parser.error('before/after/out required')
    before=[load_case(p) for p in args.before];after=[load_case(p) for p in args.after]
    result=compare(before,after,args.same_fixture_paths)
    root=args.out.resolve()
    if any(root.is_relative_to(p.resolve().parent) for p in args.before+args.after):raise ValueError('Output inside source case')
    root.mkdir(parents=True,exist_ok=False)
    for label,paths in [('before',args.before),('after',args.after)]:
        for p in paths:snapshot(p,root/label/p.parent.name)
    tools=root/'offline-tools';tools.mkdir()
    for p in [Path(__file__),Path(timing.__file__),timing.CFD/'phase_estimator.py',timing.HDMI_CHECK]+[Path(__file__).with_name(n) for n in ('board_session.py','identity.py','lease.py','campaign.py')]:shutil.copy2(p,tools/p.name)
    b.write(root/'result.json',result)
    with (root/'comparison.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(result['rows'][0]));writer.writeheader();writer.writerows(result['rows'])
    b.write(root/'files.sha256.json',b.files(root));print(json.dumps(result,indent=2))


if __name__=='__main__':main()
