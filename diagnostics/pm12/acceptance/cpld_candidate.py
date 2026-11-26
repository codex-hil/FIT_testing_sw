#!/usr/bin/env python3
"""Prepare a concrete normal20MHz ADC-mux CPLD proposal; never access the DUT.

Reuses an existing reviewed artifact, its historical qualification and native
vendor programming vectors. Copying a candidate is not permission to program.
"""
import argparse
import json
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import board_session as b
sys.path.insert(0,str(b.PM/'adc/tools'))
import jedlib


def prepare(cfg,reference,out,host,remote):
    uid=b.uid(cfg);reference=Path(reference).resolve();out=Path(out).resolve()
    if uid not in out.parts:raise ValueError('Proposal output must include the target UID')
    jed=reference/'cpld/build/design.jed'
    parsed=jedlib.read(jed)
    expected='bbcae0c51ae947ee73ea7c2ab94821edae838a865bea243278ffaa04f8e58726'
    old=b.read(reference/'hardware/status.json')
    if parsed['sha256']!=expected or parsed['qf']!=55341 or not parsed['checksum_valid'] or not old.get('pass_') or old['new_jed_sha256']!=expected:
        raise ValueError('Reference artifact/qualification differs from reviewed normal20 image')
    if not any('XC2C128-7-VQ100' in row for row in parsed['records']):raise ValueError('Wrong JEDEC device')
    ssh=['ssh','-i','/home/codex-hil/.ssh/dell_build','-o','IdentitiesOnly=yes','-o','BatchMode=yes',
         '-o','HostKeyAlias=192.168.2.7','-o','StrictHostKeyChecking=yes',host]
    identity=subprocess.check_output(ssh+['hostname; cat /sys/class/net/eno1/address'],text=True).splitlines()
    if identity!=['codex-hil-Precision-5820-Tower-X-Series','e4:54:e8:65:f9:fa']:
        raise ValueError('Remote source host identity differs')
    remote=Path(remote)
    remote_sha=subprocess.check_output(ssh+['sha256sum '+shlex.quote(str(remote/'build/design.jed'))],text=True).split()[0]
    if remote_sha!=expected:raise ValueError('Remote build differs from local reference')
    source={name:subprocess.check_output(ssh+['cat '+shlex.quote(str(remote/name))]) for name in ('adc_mux.vhd','pins.ucf')}
    vhdl=source['adc_mux.vhd'].decode()
    for signature in ('CLK20_P <= count(1);','CLK20_N <= clk20n_reg;','EV_out <= EV;','DOUT(12) <= EV;','DV <= CLK80;'):
        if signature not in vhdl:raise ValueError('Unreviewed source behavior: '+signature)
    out.mkdir(parents=True,exist_ok=False)
    shutil.copy2(jed,out/'adc_mux_normal20.jed')
    shutil.copy2(reference/'work/program-vendor.tcl',out/'program-vendor.tcl')
    shutil.copy2(reference/'cpld/build/design.rpt',out/'design.rpt')
    shutil.copy2(reference/'hardware/status.json',out/'historical-reference-status.json')
    shutil.copy2(b.PM/'adc/tools/jedlib.py',out/'jedlib.py')
    for name,data in source.items():(out/name).write_bytes(data)
    shutil.copy2(Path(__file__),out/Path(__file__).name)
    result=dict(schema=1,kind='OFFLINE_FIRMWARE_PROPOSAL',status='READY_FOR_REVIEW',board_uid=uid,
                target_channels=list(range(1,13)),device='XC2C128-7-VQ100',fuse_count=parsed['qf'],
                jed_sha256=expected,jed_checksum_valid=parsed['checksum_valid'],
                function='ADC A/B mux; EV forwarding/tag; STR fromCLK80; normal nominal20MHz INTA/INTB gates',
                historical_qualification=dict(source=str(reference/'hardware/status.json'),sha256=b.sha(reference/'hardware/status.json'),
                    scope='Historical reference only; not acceptance or firmware identity of this DUT'),
                source_host=dict(host=host,hostname=identity[0],mac=identity[1],remote_directory=str(remote)),
                files={p.name:b.sha(p) for p in out.iterdir() if p.is_file()},
                hardware_actions=False,programming_authorized=False,
                proposed_action='After explicit approval, replace configuration in all12 CPLDs with this exact artifact, preserving fresh pre/post readback and identity checks',
                excludes=['MCU/EEPROM/fuse programming','PLL/divider changes','2MHz or held-reset diagnostic modes'])
    b.write(out/'candidate.json',result);b.write(out/'files.sha256.json',b.files(out))
    print(json.dumps({'path':str(out),'status':result['status'],'jed_sha256':expected,'target_channels':result['target_channels'],'hardware_actions':False},indent=2))
    return result


def verify(out):
    """Verify the packaged proposal without SSH, hardware or its original paths."""
    out=Path(out).resolve()
    if b.read(out/'files.sha256.json')!=b.files(out):raise ValueError('Proposal evidence modified')
    result=b.read(out/'candidate.json')
    if result['hardware_actions'] or result['programming_authorized']:
        raise ValueError('Unexpected hardware action/authorization claim')
    for name,sha in result['files'].items():
        if b.sha(out/name)!=sha:raise ValueError('Proposal file changed: '+name)
    parsed=jedlib.read(out/'adc_mux_normal20.jed')
    if not parsed['checksum_valid'] or parsed['sha256']!=result['jed_sha256']:
        raise ValueError('Invalid JEDEC proposal')
    return dict(integrity='PASS',kind=result['kind'],board_uid=result['board_uid'],
                jed_sha256=parsed['sha256'],programming_authorized=False)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--station',type=Path);p.add_argument('--reference',type=Path);p.add_argument('--out',type=Path)
    p.add_argument('--verify',type=Path)
    p.add_argument('--source-host',default='codex-hil@192.168.2.20')
    p.add_argument('--remote-source',default='/srv/nvme-fast-4/simulations/pm12-original-gates-20261106-01/cpld')
    a=p.parse_args()
    if a.verify:print(json.dumps(verify(a.verify),indent=2))
    else:
        if not a.station or not a.reference or not a.out:p.error('--station, --reference and --out are required')
        prepare(b.read(a.station),a.reference,a.out,a.source_host,a.remote_source)
