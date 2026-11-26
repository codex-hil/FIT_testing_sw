import io,json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ipbus_trace import TraceSocket

class Socket:
    def send(self,data):self.sent=data;return len(data)
    def recv(self,size):
        if self.fail:raise TimeoutError('native timeout')
        return b'\x20\x01'
    fail=False

class Trace(unittest.TestCase):
    def test_byte_exact_traffic_and_failure_retained(self):
        raw=Socket();stream=io.StringIO();s=TraceSocket(raw,stream,7)
        self.assertEqual(s.send(b'\x00\xff'),2);self.assertEqual(raw.sent,b'\x00\xff')
        self.assertEqual(s.recv(4096),b'\x20\x01')
        raw.fail=True
        with self.assertRaises(TimeoutError):s.recv(4096)
        rows=[json.loads(line) for line in stream.getvalue().splitlines()]
        self.assertEqual([r['direction'] for r in rows],['send','recv','recv-error'])
        self.assertEqual(rows[0]['hex'],'00ff');self.assertEqual(rows[1]['hex'],'2001')
        self.assertTrue(all(r['connection']==7 for r in rows))

if __name__=='__main__':unittest.main()
