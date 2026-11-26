import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('link_profile', Path(__file__).resolve().parents[1]/'link_profile.py')
profile = importlib.util.module_from_spec(spec)
spec.loader.exec_module(profile)


class LinkProfile(unittest.TestCase):
    def test_artifact_identity_and_clock_admission(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bit = root/'pm.bit'; bit.write_bytes(b'fixed-LPM-fixture')
            kasli = root/'kasli.bit'; kasli.write_bytes(b'companion')
            q = root/'q.json'; q.write_text(json.dumps(dict(ready=True, rxlpmen_constant_one=True, sha256=profile.sha(bit))))
            kq = root/'kq.json'; kq.write_text(json.dumps(dict(ready=True, bitstream=str(kasli), sha256=profile.sha(kasli))))
            p = dict(schema=1, rx_equalization_mode='lpm', name='test', board_uid='242B', reference_mhz=40.0787,
                     qualification=str(q), pm_bit_sha256=profile.sha(bit), pm_bitstream=str(bit),
                     kasli_qualification=str(kq), kasli_bit_sha256=profile.sha(kasli), expected_build_id='ff2f746c')
            cfg = dict(board_uid='242B', measurement_configuration=dict(reference_mhz=40.0787, kasli_reference_multiplier=3), boundary={})
            original = copy.deepcopy(cfg)
            result = profile.apply(cfg, p)
            self.assertEqual(cfg, original)
            self.assertEqual(result['measurement_configuration']['rx_equalization_mode'], 'lpm')
            self.assertEqual(result['boundary']['restore_bit'], str(bit))
            for key, value in [('board_uid','wrong'), ('reference_mhz',125), ('rx_equalization_mode','dfe')]:
                with self.subTest(key=key), self.assertRaises(ValueError):
                    profile.apply(cfg, dict(p, **{key:value}))
            q.write_text(json.dumps(dict(ready=True, rxlpmen_constant_one=False, sha256=profile.sha(bit))))
            with self.assertRaises(ValueError):
                profile.apply(cfg, p)
            q.write_text(json.dumps(dict(ready=True, rxlpmen_constant_one=True, sha256=profile.sha(bit))))
            bit.write_bytes(b'drift')
            with self.assertRaises(ValueError):
                profile.apply(cfg, p)
