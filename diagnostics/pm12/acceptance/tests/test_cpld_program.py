"""Exercise JEDEC comparison against archived physical native-adapter data."""
import gzip
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import cpld_program as p

class Provisioning(unittest.TestCase):
    @unittest.skipUnless(p.DEFAULT_MAP.exists(),'Vendor XC2C128 map unavailable')
    def test_historical_read_matches_and_uniform_before_does_not(self):
        fixture=p.b.PM/'cfd_simulator/evidence-original20-phase-20261106/cpld'
        with tempfile.TemporaryDirectory() as tmp:
            jed=Path(tmp)/'design.jed'
            jed.write_bytes(gzip.decompress((fixture/'design.jed.gz').read_bytes()))
            after=gzip.decompress((fixture/'after-nv.log.gz').read_bytes()).decode()
            rows=p.compare(after,'CPLD_READ_PASS',jed,p.DEFAULT_MAP)
            self.assertEqual(len(rows),12)
            self.assertTrue(all(r['checked_fuses']==55341 and r['mismatched_fuses']==0 for r in rows))
            before=gzip.decompress((fixture/'before-nv.log.gz').read_bytes()).decode()
            self.assertTrue(all(r['mismatched_fuses']>0 for r in p.compare(before,'CPLD_READ_PASS',jed,p.DEFAULT_MAP)))

    def test_wrong_uid_or_sha_rejected_before_hardware(self):
        uid='PM12-K7-2A17A1B40221242B'
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);proposal=root/'proposal';proposal.mkdir()
            p.b.write(proposal/'candidate.json',dict(board_uid=uid,jed_sha256='approved',target_channels=list(range(1,13))))
            with patch.object(p.candidate,'verify'),patch.object(p.b,'locks') as lock:
                for wrong_uid,wrong_sha in [('PM12-K7-3A17A1B402212223','approved'),(uid,'wrong')]:
                    with self.assertRaisesRegex(ValueError,'Authorization'):
                        p.run({'board_uid':uid},proposal,root,wrong_uid,wrong_sha)
                lock.assert_not_called()

if __name__=='__main__':unittest.main()
