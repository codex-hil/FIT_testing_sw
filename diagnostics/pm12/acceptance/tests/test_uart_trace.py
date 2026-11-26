import json
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from uart_trace import TraceSerial

class SerialBytes(unittest.TestCase):
    def test_partial_response_and_native_write_result_retained(self):
        class Serial:
            port='synthetic'
            def write(self,data):return len(data)
            def read(self,size):return b'\x01\xff'
            def close(self):pass
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'serial.jsonl';serial=TraceSerial(Serial(),path)
            self.assertEqual(serial.write(b'\x01\x00'),2);self.assertEqual(serial.read(6),b'\x01\xff');serial.close()
            rows=[json.loads(row) for row in path.read_text().splitlines()]
            self.assertEqual(next(row for row in rows if row['direction']=='read')['hex'],'01ff')
            self.assertEqual(next(row for row in rows if row['direction']=='read')['requested'],6)
            self.assertEqual(rows[-1]['direction'],'close')

if __name__=='__main__':unittest.main()
