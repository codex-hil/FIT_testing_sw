import importlib.util,json,os,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE))
from ipbus_trace import summarize

class Socket:
    def connect(self,peer):self.peer=peer
    def settimeout(self,value):pass
    def send(self,data):return len(data)
    def recv(self,size):return b'\x20\x00'
    def close(self):self.closed=True

class NativeTrace(unittest.TestCase):
    def test_opt_in_trace_preserves_native_socket_bytes(self):
        spec=importlib.util.spec_from_file_location('trace_test_native_client',HERE.parent/'ipbus_adc/client.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,{'FIT_IPBUS_TRACE_DIR':tmp}),patch.object(module.socket,'socket',return_value=Socket()):
            client=module.Client();self.assertEqual(client.s.send(b'\x01\xff'),2)
            self.assertEqual(client.s.recv(4096),b'\x20\x00');client.close()
            paths=list(Path(tmp).glob('*.jsonl'));self.assertEqual(len(paths),1)
            report=summarize(paths[0]);self.assertEqual(report['sent_bytes'],2);self.assertEqual(report['received_bytes'],2)
            self.assertEqual(report['read_retry_events'],0)

if __name__=='__main__':unittest.main()
