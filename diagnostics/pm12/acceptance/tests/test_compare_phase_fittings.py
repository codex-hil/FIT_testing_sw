"""Synthetic fixture associations; no hardware acceptance evidence."""
import copy
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from compare_phase_fittings import compare


class PhaseAssociations(unittest.TestCase):
    def fixtures(self):
        before=[dict(board_uid='PM12-K7-0000000000000123',channel=4-port,slot=7,port=port,
            lanes=[8+2*port,9+2*port],status='FAIL' if port==0 else 'PASS',reference_mhz=40.0787,
            pm_bit_sha256='pm',kasli_bit_sha256='kasli',return_deltas_bins=[6,6] if port==0 else [0,0],
            return_pass=port!=0) for port in range(4)]
        after=copy.deepcopy(before)
        for item in after:item['channel']+=4
        return before,after

    def test_failure_tracks_fixed_path_and_can_be_not_reproduced(self):
        before,after=self.fixtures();result=compare(before,after,True)
        row=result['rows'][0];self.assertEqual((row['before_channel'],row['after_channel']),(4,8))
        self.assertEqual(row['classification'],'persists_in_same_fixture_path')
        after[0].update(return_pass=True,return_deltas_bins=[0,0],status='PASS')
        self.assertEqual(compare(before,after,True)['rows'][0]['classification'],'not_reproduced_with_same_fixture_path')

    def test_refuses_unconfirmed_mixed_or_duplicate_mapping(self):
        before,after=self.fixtures()
        with self.assertRaisesRegex(ValueError,'Explicit'):compare(before,after,False)
        mixed=copy.deepcopy(after);mixed[1]['board_uid']='PM12-K7-0000000000000456'
        with self.assertRaisesRegex(ValueError,'Mixed DUT'):compare(before,mixed,True)
        bad=copy.deepcopy(after);bad[1].update(port=0,lanes=bad[0]['lanes'])
        with self.assertRaisesRegex(ValueError,'Duplicate'):compare(before,bad,True)
        bad=copy.deepcopy(after);bad[0]['kasli_bit_sha256']='different'
        with self.assertRaisesRegex(ValueError,'artifact differs'):compare(before,bad,True)


if __name__=='__main__':unittest.main()
