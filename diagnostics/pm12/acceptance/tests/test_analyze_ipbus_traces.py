import json
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from analyze_ipbus_traces import stream_summary,compute


class TraceAccounting(unittest.TestCase):
    def test_errors_retries_and_unclosed_streams_are_retained(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);events=[dict(direction='open',connection=1,peer=['192.168.2.240',50001]),
                dict(direction='send',connection=1,hex='01020304'),dict(direction='recv-error',connection=1,error='timeout'),
                dict(direction='recv',connection=1,hex='0506'),dict(direction='close',connection=1,read_retry_events=['one']),
                dict(direction='open',connection=2,peer=['192.168.2.241',50001])]
            p=root/'one.jsonl';p.write_text(''.join(json.dumps(row)+'\n' for row in events))
            value=stream_summary(p)
            self.assertEqual(value['counts']['receive_errors'],1);self.assertEqual(value['counts']['read_retry_events'],1)
            self.assertEqual(value['unclosed_connections'],1)
            other=root/'two.jsonl';other.write_bytes(p.read_bytes())
            combined=compute(root,[dict(file=p.name),dict(file=other.name)])
            self.assertEqual(combined['totals']['sent_bytes'],8)
            self.assertEqual(combined['totals']['connections'],4)
            self.assertEqual(combined['unclosed_connections'],2)

if __name__=='__main__':unittest.main()
