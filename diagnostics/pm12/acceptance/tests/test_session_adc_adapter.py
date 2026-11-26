import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import board_session as b
from campaign_adapters import context

class ADCContext(unittest.TestCase):
    def fixture(self,base):
        uid='PM12-K7-2A17A1B40221242B';root=base/uid/'run';root.mkdir(parents=True)
        cfg=dict(board_uid=uid,expected_build_id='ff2f746c',stimulated_channel=1,
                 channels={'1':{'analog_connected':True}},measurement_configuration=dict(
                     reference_mhz=40.0787,kasli_bit_sha256='recorded',rx_equalization_mode='lpm'))
        b.write(root/'station.json',cfg)
        native=root/'measurements/adc-ch1/native';native.mkdir(parents=True)
        b.write(native.parent/'measurement.json',dict(board_uid=uid,test='adc',channel=1,status='COMPLETE',phase_code=0,sample_window='before-str',
                 identity_before={'uid':uid},identity_after={'uid':uid}))
        b.write(native.parent/'files.sha256.json',b.files(native.parent))
        b.write(root/'session.json',dict(board_uid=uid,status='READY',station_sha256=b.sha(root/'station.json'),measurements=['measurements/adc-ch1']))
        return root,native
    def test_registered_physical_parent_and_explicit_build_required(self):
        with tempfile.TemporaryDirectory() as tmp:
            root,native=self.fixture(Path(tmp))
            uid,fixture,hardware=context(root,None,1,0xff2f746c,source=native)
            self.assertEqual(uid,'PM12-K7-2A17A1B40221242B');self.assertIsNone(fixture)
            self.assertEqual(hardware['clock_profile']['reference_mhz'],40.0787)
            with self.assertRaisesRegex(ValueError,'build'):context(root,None,1,0xc7c42d28,source=native)
            with self.assertRaisesRegex(ValueError,'registered'):context(root,None,1,0xff2f746c,source=root/'old/native')
            path=native.parent/'measurement.json';record=b.read(path)
            record['identity_after']['uid']='PM12-K7-3A17A1B402212223';b.write(path,record)
            b.write(native.parent/'files.sha256.json',b.files(native.parent))
            with self.assertRaisesRegex(ValueError,'identity'):context(root,None,1,0xff2f746c,source=native)

if __name__=='__main__':unittest.main()
