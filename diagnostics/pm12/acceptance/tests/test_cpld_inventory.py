"""Strict two-pass native-adapter format; uniform data is not an acceptance verdict."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from cpld_inventory import parse


class Inventory(unittest.TestCase):
    def log(self):
        rows=[]
        for p in 'AB':
            for ch in range(1,13):
                rows.append(f'USERCODE {ch} ffffffff')
                for i in range(82):rows.append(f'ARRAY {ch} {p} {i} '+('f'*188))
        return '\n'.join(rows)+'\nCPLD_READ_PASS\n'
    def test_complete_uniform_read_has_no_blank_or_firmware_pass_claim(self):
        result=parse(self.log(),'CPLD_READ_PASS')
        self.assertEqual(len(result),12)
        self.assertEqual(result[0]['logic_rows_pattern'],'all_ones')
        self.assertNotIn('firmware_pass',result[0]);self.assertNotIn('blank',result[0])
    def test_two_pass_difference_rejected(self):
        text=self.log().replace('ARRAY 1 B 0 '+('f'*188),'ARRAY 1 B 0 0')
        with self.assertRaisesRegex(ValueError,'two-pass'):parse(text,'CPLD_READ_PASS')
    def test_truncated_and_duplicate_rejected(self):
        with self.assertRaises(ValueError):parse(self.log().replace('ARRAY 1 B 0','BAD 1 B 0'),'CPLD_READ_PASS')
        with self.assertRaisesRegex(ValueError,'Duplicate'):parse(self.log()+'ARRAY 1 A 0 0\n','CPLD_READ_PASS')
    def test_marker_and_usercode_required(self):
        with self.assertRaises(ValueError):parse(self.log().replace('CPLD_READ_PASS',''),'CPLD_READ_PASS')
        with self.assertRaises(ValueError):parse(self.log().replace('USERCODE 1 ffffffff',''),'CPLD_READ_PASS')


if __name__=='__main__':unittest.main()
