"""Identity-bound MCU and frozen ADC transport checks without external stimulus.

This deliberately excludes HDMI, analog transfer, timing and power transitions.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
import uuid

import board_session as session


def check_buffer(out, channel, bank, generation, words, again, observed):
    # Preserve a failed acquisition too: format/tag failures must remain
    # diagnosable rather than disappearing behind a summary exception.
    raw = dict(channel=channel, bank=bank, expected_generation=generation,
               observed_generation=observed, words=words, repeated_words=again)
    name = f'raw-ch{channel:02d}-bank{bank}.json'
    session.write(out/name, raw)
    if (words != again or observed != [generation] or
            len(words) != 4096 or any(w >= 16384 or w < 0 or ((w >> 12) & 1) != bank for w in words)):
        raise ValueError(f'Frozen ADC transport mismatch; raw evidence: {name}')


def run(root):
    root, state, cfg = session.load_session(root)
    if state['status'] != 'READY':
        raise ValueError('Verified session required')
    out = root/'measurements'/('transport-'+uuid.uuid4().hex[:8])
    out.mkdir(parents=True)
    source = out/'controller-sources'; source.mkdir()
    for path in (Path(__file__), Path(session.__file__), Path(session.__file__).with_name('station.py'),Path(session.__file__).with_name('mcu_analysis.py')):
        shutil.copy2(path, source/path.name)
    result = dict(schema=1, board_uid=state['board_uid'], test='transport', channel=None,
                  status='ERROR', started_utc=session.now(), buffers=[], bytes_compared=0,
                  scope='MCU SPI scratch restoration, sensor observations, frozen ADC transport; no analog, HDMI, timing or BER acceptance')
    def save():
        session.write(out/'measurement.json', result)
    with session.locks(cfg):
        try:
            result['identity_before'] = session.identity(cfg, out/'identity-before')['identity']
            save()
            from station import mcu
            from client import Client
            (out/'mcu').mkdir()
            result['mcu'] = mcu(cfg, out/'mcu')
            if result['mcu']['status'] != 'PASS':
                raise ValueError('MCU checks failed')
            c = Client()
            try:
                for bank in (0, 1):
                    generation, status = c.acquire(bank, False)
                    for channel in range(1, 13):
                        address = 0x10000 + ((channel-1) << 12)
                        words = c.block(address, 4096)
                        again = c.block(address, 4096)
                        check_buffer(out, channel, bank, generation, words, again, c.read(0x12))
                        data = struct.pack('<4096H', *words)
                        name = f'ch{channel:02d}-bank{bank}.bin'
                        (out/name).write_bytes(data)
                        result['buffers'].append(dict(channel=channel, bank=bank, file=name,
                                                      generation=generation, sha256=hashlib.sha256(data).hexdigest()))
                        result['bytes_compared'] += 2*len(data)
                        save()
            finally:
                c.close()
            result['identity_after'] = session.identity(cfg, out/'identity-after')['identity']
            validate_transport(result, out)
            result['status'] = 'PASS'
        except BaseException as error:
            result['error'] = repr(error)
        finally:
            result['finished_utc'] = session.now()
            save()
            session.write(out/'files.sha256.json', session.files(out))
            state['measurements'].append(str(out.relative_to(root)))
            session.write(root/'session.json', state)
    print(json.dumps(dict(path=str(out), status=result['status'])))
    return result


def validate_transport(result, out):
    if any(result[key]['uid'] != result['board_uid'] for key in ('identity_before', 'identity_after')):
        raise ValueError('Mixed board identities')
    if result['mcu']['status'] != 'PASS':
        raise ValueError('MCU tests incomplete')
    from mcu_analysis import analyze
    if analyze(result['mcu'],result['identity_before'].get('mcu_eeprom_serial'))['status']!='PASS':raise ValueError('MCU raw reply reanalysis failed')
    seen = set()
    for row in result['buffers']:
        data = (out/row['file']).read_bytes()
        words = struct.unpack('<4096H', data)
        if (hashlib.sha256(data).hexdigest() != row['sha256'] or
                any(w >= 16384 or (w >> 12) & 1 != row['bank'] for w in words)):
            raise ValueError('Invalid frozen ADC buffer')
        key = (row['channel'], row['bank'])
        if key in seen:
            raise ValueError('Duplicate transport buffer')
        seen.add(key)
    if seen != {(ch, bank) for ch in range(1, 13) for bank in (0, 1)} or result['bytes_compared'] != 393216:
        raise ValueError('Incomplete transport coverage')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--session', type=Path, required=True)
    args = p.parse_args()
    raise SystemExit(0 if run(args.session)['status'] == 'PASS' else 1)
