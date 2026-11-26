import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import board_session as b
from fixture_batch import offline_context

class Context(unittest.TestCase):
    def test_fixture_result_requires_registered_complete_guarded_parent(self):
        with tempfile.TemporaryDirectory() as tmp:
            uid='PM12-K7-2A17A1B40221242B';root=Path(tmp)/uid/'run';root.mkdir(parents=True)
            cfg=dict(board_uid=uid,fitted_channels=[1,2,3,4],shared_monitors_connected=True,
                smu_sense='local-force-0A',smu_host='192.168.2.5',smu_serial='MY63320299')
            b.write(root/'station.json',cfg)
            source=root/'measurements/monitor/native';source.mkdir(parents=True)
            record=dict(board_uid=uid,test='monitors',status='COMPLETE',channels=[1,2,3,4],
                identity_before={'uid':uid},identity_after={'uid':uid})
            b.write(source.parent/'measurement.json',record);b.write(source.parent/'files.sha256.json',b.files(source.parent))
            b.write(root/'session.json',dict(board_uid=uid,status='READY',station_sha256=b.sha(root/'station.json'),measurements=['measurements/monitor']))
            self.assertEqual(offline_context(root,source,'monitors')[1]['board_uid'],uid)
            with self.assertRaisesRegex(ValueError,'mismatched'):offline_context(root,source,'dacs')
            record['status']='ERROR';b.write(source.parent/'measurement.json',record)
            b.write(source.parent/'files.sha256.json',b.files(source.parent))
            with self.assertRaisesRegex(ValueError,'Incomplete'):offline_context(root,source,'monitors')

if __name__=='__main__':unittest.main()
