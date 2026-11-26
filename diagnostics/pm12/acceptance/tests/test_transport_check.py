import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from transport_check import validate_transport, run, check_buffer


class TransportEvidence(unittest.TestCase):
    def test_failed_buffer_is_preserved_with_generation_and_both_reads(self):
        import json
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            words = [0x1000]*4096
            with self.assertRaisesRegex(ValueError, 'raw evidence'):
                check_buffer(root, 1, 0, 7, words, words, [7])
            raw = json.loads((root/'raw-ch01-bank0.json').read_text())
            self.assertEqual(raw['words'], words)
            self.assertEqual(raw['repeated_words'], words)
            self.assertEqual(raw['observed_generation'], [7])

    def test_complete_buffers_and_reject_identity_data_coverage_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            result = dict(board_uid='242B', identity_before={'uid':'242B','mcu_eeprom_serial':'1803'}, identity_after={'uid':'242B'},
                          mcu=json.loads((Path(__file__).with_name('fixtures')/'mcu-pass-20261126.json').read_text()), bytes_compared=393216, buffers=[])
            for bank in (0, 1):
                for channel in range(1, 13):
                    name = f'{channel}-{bank}.bin'
                    data = struct.pack('<4096H', *([100 | (bank << 12)]*4096))
                    (root/name).write_bytes(data)
                    result['buffers'].append(dict(file=name, channel=channel, bank=bank, sha256=hashlib.sha256(data).hexdigest()))
            validate_transport(result, root)
            result['identity_after']['uid'] = 'other'
            with self.assertRaisesRegex(ValueError, 'identities'):
                validate_transport(result, root)
            result['identity_after']['uid'] = '242B'
            result['buffers'].append(result['buffers'][0])
            with self.assertRaisesRegex(ValueError, 'Duplicate'):
                validate_transport(result, root)
            result['buffers'].pop()
            (root/result['buffers'][0]['file']).write_bytes(bytes(8192))
            with self.assertRaisesRegex(ValueError, 'Invalid'):
                validate_transport(result, root)

    def test_unverified_session_cannot_start_hardware(self):
        with patch('transport_check.session.load_session', return_value=(Path('unused'), {'status':'ERROR'}, {})), patch('transport_check.session.locks') as locks:
            with self.assertRaisesRegex(ValueError, 'Verified'):
                run('unused')
            locks.assert_not_called()
