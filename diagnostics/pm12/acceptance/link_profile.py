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
    a = p.parse_args()
    cfg = apply(json.loads(a.station.read_text()), json.loads(a.profile.read_text()))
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


if __name__ == '__main__':
    main()
