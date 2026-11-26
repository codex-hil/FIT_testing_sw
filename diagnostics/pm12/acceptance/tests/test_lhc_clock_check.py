import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from lhc_clock_check import analyze

class Clock(unittest.TestCase):
    def test_lhc_ratio_wrap_and_standard125_rejection(self):
        start=0xffff0000
        def sample(hz):return [dict(monotonic_s=0,sys_cycles=start,fixed_half=start),
            dict(monotonic_s=2,sys_cycles=(start+2*hz)&0xffffffff,fixed_half=(start+125000000)&0xffffffff)]
        self.assertEqual(analyze(sample(120236100),40.0787)['status'],'PASS')
        self.assertEqual(analyze(sample(125000000),40.0787)['status'],'FAIL')
    def test_stopped_counter_rejected(self):
        with self.assertRaises(ValueError):analyze([dict(monotonic_s=0,sys_cycles=0,fixed_half=1),dict(monotonic_s=2,sys_cycles=10,fixed_half=1)],40.0787)

if __name__=='__main__':unittest.main()
