"""Apply a reviewed link artifact to a NEW station configuration, offline only."""
import argparse
import copy
import hashlib
import json
from pathlib import Path


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def apply(cfg, profile):
    if profile.get('schema') != 1 or profile.get('rx_equalization_mode') != 'lpm':
        raise ValueError('Expected reviewed PM12 LPM profile schema1')
    if cfg.get('board_uid') != profile['board_uid']:
        raise ValueError('Link profile belongs to a different FPGA UID')
    clocks = cfg['measurement_configuration']
    if clocks['reference_mhz'] != profile['reference_mhz'] or clocks['kasli_reference_multiplier'] != 3:
        raise ValueError('Clock profile differs; this operation never retunes clocks')
    qualification = json.loads(Path(profile['qualification']).read_text())
    if (not qualification.get('ready') or not qualification.get('rxlpmen_constant_one') or
            qualification['sha256'] != profile['pm_bit_sha256'] or
            sha(profile['pm_bitstream']) != profile['pm_bit_sha256']):
        raise ValueError('Fixed-LPM artifact or implementation admission differs')
    kasli = json.loads(Path(profile['kasli_qualification']).read_text())
    if (not kasli.get('ready') or kasli['sha256'] != profile['kasli_bit_sha256'] or
            sha(kasli['bitstream']) != profile['kasli_bit_sha256']):
        raise ValueError('Kasli companion artifact differs')
    result = copy.deepcopy(cfg)
    result['expected_build_id'] = profile['expected_build_id']
    result['measurement_configuration'].update(
        pm_bit_sha256=profile['pm_bit_sha256'], kasli_bit_sha256=profile['kasli_bit_sha256'],
        rx_equalization_mode='lpm', link_profile=profile['name'])
    result['boundary']['restore_bit'] = profile['pm_bitstream']
    result['link_profile'] = copy.deepcopy(profile)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--station', type=Path, required=True)
    p.add_argument('--profile', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--board-only', action='store_true', help='Clear unverified stimulation declarations')
    p.add_argument('--bind-artifacts-to-board',action='store_true',help='Explicitly bind reviewed artifacts to this enrolled UID; historical qualification is not new-board acceptance')
    p.add_argument('--profile-out',type=Path)
    a = p.parse_args()
    if a.out.exists() or (a.profile_out and a.profile_out.exists()):raise FileExistsError('New station/profile output required')
    enrolled=json.loads(a.station.read_text());profile=json.loads(a.profile.read_text())
    if a.bind_artifacts_to_board:
        import re
        if not a.board_only or not a.profile_out or not re.fullmatch(r'PM12-K7-[0-9A-F]{16}',enrolled.get('board_uid','')):
            raise ValueError('Explicit artifact binding requires enrolled UID, board-only and new profile output')
        profile=dict(profile,artifact_qualification_board_uid=profile['board_uid'],board_uid=enrolled['board_uid'],
                     binding_scope='Reviewed artifact identity only; acceptance of this physical board requires fresh measurements')
    elif a.profile_out:raise ValueError('Profile output requires explicit artifact binding')
    cfg = apply(enrolled,profile)
    if a.board_only:
        cfg.update(fitted_channels=[], stimulated_channel=None,
                   shared_monitors_connected=False, smu_sense=None)
        for route in cfg['channels'].values():
            route.update(analog_connected=False, integrator_connected=False, phase_lanes=[])
    cfg['link_profile_source'] = dict(path=str(a.profile.resolve()), sha256=sha(a.profile),
                                    input_station=str(a.station.resolve()), input_sha256=sha(a.station),
                                    hardware_actions=False)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open('x') as f:
        json.dump(cfg, f, indent=2)
        f.write('\n')
    if a.profile_out:
        with a.profile_out.open('x') as f:json.dump(profile,f,indent=2);f.write('\n')


if __name__ == '__main__':
    main()
