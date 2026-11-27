"""Synthetic plot inputs: branch offsets must remain visible, not re-zeroed."""
import csv
import json
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'cfd_simulator'))
from plot_phase_scan import summarize


class PlotBranches(unittest.TestCase):
    def test_common_reference_preserves_three_ns_loop_offset(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            (root/'report.json').write_text(json.dumps(dict(pass_=False,result={'baseline':{'8':{'period_ns':50}}})))
            rows=[]
            for stage,codes,values in [('sweep',[0,100,200],[0,1,2]),('sweep-down',[200,100,0],[5,4,3]),('restored',[0],[3])]:
                for code,value in zip(codes,values):
                    rows.append(dict(stage=stage,code=code,logical=8,slot=7,channel=1,mean_ns=value,relative_ns=value,spread_bins=0,rising_edges=128))
            with (root/'phase.csv').open('w',newline='') as stream:
                writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
            result=summarize(root)['lanes'][8]
            self.assertEqual(result['down_relative_ns'],[5,4,3])
            self.assertEqual(result['hysteresis']['down_minus_up_ns'],[3,3,3])
            self.assertEqual(result['return_to_zero_relative_ns'],3)


if __name__=='__main__':unittest.main()
