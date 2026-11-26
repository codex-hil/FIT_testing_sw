"""Synthetic raw fixture: failure replay must reject forged decisions and tags."""
import copy
import shutil
import struct
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import board_session as b
from campaign_balance_adapter import replay_failed_buffers


class FailedBalance(unittest.TestCase):
    def test_ambiguous_raw_is_preserved_and_forged_success_is_rejected(self):
        pm=Path(__file__).resolve().parents[2]
        with tempfile.TemporaryDirectory() as directory:
            source=Path(directory);native=source/'native';tools=native/'sources';tools.mkdir(parents=True)
            shutil.copy2(pm/'cfd_simulator/balance20.py',tools/'__main__.py')
            shutil.copy2(pm/'ipbus_adc/adc_decode.py',tools/'adc_decode.py')
            raw=dict(sources={str(p.relative_to(native)):b.sha(p) for p in tools.iterdir()},references={},points=[])
            point=dict(stage='baseline',captures=[],means=[None,None]);raw['points'].append(point)
            for bank in (0,1):
                for repeat in range(3):
                    name=f'b{bank}-{repeat}.bin';words=[1000|(bank<<12)|((i%4>=2)<<13) for i in range(4096)]
                    (native/name).write_bytes(struct.pack('<4096H',*words))
                    point['captures'].append(dict(bank=bank,file=name,valid=False,error='Ambiguous reference integration pair'))
            captures,curves=replay_failed_buffers(source,raw)
            self.assertEqual(len(captures),6);self.assertTrue(all(not c['valid'] for c in captures));self.assertEqual(len(curves),2)
            forged=copy.deepcopy(raw);forged['points'][0]['captures'][0]['valid']=True
            with self.assertRaisesRegex(ValueError,'decision differs'):replay_failed_buffers(source,forged)
            path=native/'b0-0.bin';path.write_bytes(struct.pack('<4096H',*([0xffff]*4096)))
            with self.assertRaisesRegex(ValueError,'reserved-bit'):replay_failed_buffers(source,raw)


if __name__=='__main__':unittest.main()
