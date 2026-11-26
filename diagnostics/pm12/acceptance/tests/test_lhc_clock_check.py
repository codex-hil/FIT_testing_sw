import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from lhc_clock_check import analyze,analyze_private

class Clock(unittest.TestCase):
    def test_lhc_ratio_wrap_and_standard125_rejection(self):
        start=0xffff0000
        def sample(hz):return [dict(monotonic_s=0,sys_cycles=start,fixed_half=start),
            dict(monotonic_s=2,sys_cycles=(start+2*hz)&0xffffffff,fixed_half=(start+125000000)&0xffffffff)]
        self.assertEqual(analyze(sample(120236100),40.0787)['status'],'PASS')
        self.assertEqual(analyze(sample(125000000),40.0787)['status'],'FAIL')
    def test_stopped_counter_rejected(self):
        with self.assertRaises(ValueError):analyze([dict(monotonic_s=0,sys_cycles=0,fixed_half=1),dict(monotonic_s=2,sys_cycles=10,fixed_half=1)],40.0787)
    def test_private_clocks_use_coherent_window_and_preserve_pcs_errors(self):
        row=dict(sequence_before=4,sequence=4,sequence_after=4,signature=0x434c4b32,flags=3,
                 window_sys_cycles=60000000,tx_half=30000000,rx_half=30000000,
                 fixed_half=round(30000000/60118050*62500000),valid_ci=20000000,invalid_symbols=0)
        self.assertEqual(analyze_private([row],40.0787)['status'],'PASS')
        self.assertEqual(analyze_private([dict(row,invalid_symbols=7)],40.0787)['pcs_window'],'ERROR_OBSERVED')
        self.assertEqual(analyze_private([dict(row,tx_half=row['fixed_half'])],40.0787)['status'],'FAIL')
        self.assertEqual(analyze_private([dict(row,sequence_after=5)],40.0787)['status'],'NOT_READY')

if __name__=='__main__':unittest.main()
