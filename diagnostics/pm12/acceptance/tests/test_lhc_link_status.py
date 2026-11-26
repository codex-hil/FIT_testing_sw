import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from lhc_link_status import decode_pm

class NativeLink(unittest.TestCase):
    def test_measured_load_snapshot_and_signature_rejection(self):
        raw='0000000206df1073000000000000000000000000000000000000000000000000000003ef504d44420002000000000000000000000000000000070268e64f504d5a04'
        r=decode_pm(raw);self.assertEqual(r['flags'],0x3ef);self.assertTrue(r['healthy'])
        self.assertEqual(r['rx_frames'],0);self.assertEqual(r['tx_frames'],0)
        with self.assertRaises(ValueError):decode_pm('0')
        self.assertFalse(decode_pm(hex(int(raw,16)|(1<<250))[2:])['healthy'])

if __name__=='__main__':unittest.main()
