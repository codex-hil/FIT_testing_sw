import json,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from station_config import prepare

class MonitorDeclaration(unittest.TestCase):
    def test_smu_route_and_canonical_lease_require_explicit_declaration(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);enrolled=root/'enrolled.json'
            cfg=dict(board_uid='PM12-K7-2A17A1B40221242B',run_leases=['pm12-210249A73E43'],
                     channels={str(ch):{} for ch in range(1,13)})
            enrolled.write_text(json.dumps(cfg));original=enrolled.read_bytes()
            args=SimpleNamespace(enrolled=enrolled,out=root/'declared.json',fitted=[1,2,3,4],usb_channel=1,
                adc_dac=[0,1],integrator_dac=[2,3],note='owner confirmed',restore_bit=None,diagnostic_build=None,
                schematic=None,link_profile=None,shared_monitors_force_local=True,smu_host='192.168.2.19',smu_serial='MY63320299')
            prepare(args);result=json.loads(args.out.read_text())
            self.assertTrue(result['shared_monitors_connected']);self.assertEqual(result['smu_sense'],'local-force-0A')
            self.assertIn('b2910bl-MY63320299',result['run_leases']);self.assertEqual(enrolled.read_bytes(),original)
            args.out=root/'unconfirmed.json';args.shared_monitors_force_local=False
            prepare(args);result=json.loads(args.out.read_text())
            self.assertFalse(result['shared_monitors_connected']);self.assertIsNone(result['smu_sense'])

if __name__=='__main__':unittest.main()
