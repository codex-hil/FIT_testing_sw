import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import board_session as b
from campaign_balance_adapter import context


class BalanceContext(unittest.TestCase):
    def fixture(self,base):
        uid='PM12-K7-2A17A1B40221242B';root=base/uid/'session';root.mkdir(parents=True)
        cfg=dict(board_uid=uid,stimulated_channel=1,fitted_channels=[1,2,3,4],expected_build_id='ff2f746c',
                 channels={'1':dict(integrator_connected=True,integrator_dac_channels=[2,3])})
        b.write(root/'station.json',cfg);source=root/'measurements/balance/balance';(source/'native').mkdir(parents=True)
        b.write(source.parent/'measurement.json',dict(test='balance',status='COMPLETE',board_uid=uid,integrator_channel=1,
                 identity_before={'uid':uid},identity_after={'uid':uid}))
        raw=dict(board_uid=uid,DNA=uid.removeprefix('PM12-K7-'),physical_channel=1,fpga=[0x504d1202,0x10002,0xff2f746c],
                 complete=True,cleanup_errors=[],adc_phase_code=32768,dac_channels=[2,3])
        b.write(source/'native/status.json',raw);b.write(source.parent/'files.sha256.json',b.files(source.parent))
        b.write(root/'session.json',dict(board_uid=uid,status='READY',station_sha256=b.sha(root/'station.json'),measurements=['measurements/balance']))
        return root,source,raw

    def test_integrator_source_requires_native_dna_and_successful_wrapper(self):
        with tempfile.TemporaryDirectory() as directory:
            root,source,raw=self.fixture(Path(directory))
            self.assertEqual(context(root,source)[-1]['physical_channel'],1)
            raw['DNA']='1A17A1B40221242B';b.write(source/'native/status.json',raw)
            b.write(source.parent/'files.sha256.json',b.files(source.parent))
            with self.assertRaisesRegex(ValueError,'physical UID'):context(root,source)

    def test_incomplete_parent_cannot_be_promoted_by_native_complete(self):
        with tempfile.TemporaryDirectory() as directory:
            root,source,_=self.fixture(Path(directory));path=source.parent/'measurement.json';record=b.read(path)
            record['status']='ERROR';b.write(path,record);b.write(source.parent/'files.sha256.json',b.files(source.parent))
            with self.assertRaisesRegex(ValueError,'wrapper'):context(root,source)

if __name__=='__main__':unittest.main()
