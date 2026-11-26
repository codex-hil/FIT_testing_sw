import unittest,sys,tempfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from endpoint_binding import count,check_delta,retryable_startup,ToolStartupError
import endpoint_binding as binding
class Binding(unittest.TestCase):
 def test_decode_and_wrap(self):
  self.assertEqual(count(f'{(0x504d5a04|(0x504d4442<<208)|(123<<432)):0131x}'),123)
  self.assertEqual(check_delta(0xfffffff0,5,21),21)
 def test_supported_bus_has_four_strobe_cycles_per_register_read(self):
  self.assertEqual(check_delta(19812092,19812216,4*31),124)
 def test_wrong_physical_network_peer_rejected(self):
  with self.assertRaises(ValueError):check_delta(42,42,19)
 def test_unsupported_layout_rejected(self):
  with self.assertRaises(ValueError):count('0')
 def test_tool_retry_cannot_repeat_a_challenge_or_timeout(self):
  with tempfile.TemporaryDirectory() as directory:
   p=Path(directory);(p/'binding-jtag.log').write_text("Error during cs_server initialization\n'connect_hw_server' failed")
   self.assertTrue(retryable_startup(ToolStartupError('exited'),p))
   self.assertFalse(retryable_startup(TimeoutError('late'),p))
   (p/'before.txt').write_text('some physical challenge started')
   self.assertFalse(retryable_startup(ToolStartupError('exited'),p))
 def test_only_one_separate_recorded_tool_repeat(self):
  with tempfile.TemporaryDirectory() as directory:
   out=Path(directory)/'binding'
   def attempt(cfg,path,uart):
    path.mkdir()
    (path/'binding-jtag.log').write_text("Error during cs_server initialization\n'connect_hw_server' failed")
    if path.name=='attempt01':raise ToolStartupError('exited')
    return dict(status='PASS')
   with patch.object(binding,'_bind_once',side_effect=attempt) as call:
    r=binding.bind({},out,None)
   self.assertEqual(call.call_count,2);self.assertEqual(r['status'],'PASS')
   self.assertEqual([a['status'] for a in r['attempts']],['ERROR','PASS'])
 def test_repeat_exhaustion_and_identity_errors_stop(self):
  for error,expected in [(ToolStartupError('tool failed'),2),(ValueError('wrong board'),1)]:
   with tempfile.TemporaryDirectory() as directory:
    out=Path(directory)/'binding'
    def attempt(cfg,path,uart):
     path.mkdir();(path/'binding-jtag.log').write_text("Error during cs_server initialization\n'connect_hw_server' failed")
     raise error
    with patch.object(binding,'_bind_once',side_effect=attempt) as call:
     with self.assertRaises(type(error)):binding.bind({},out,None)
    self.assertEqual(call.call_count,expected)
    self.assertIn('ERROR',(out/'result.json').read_text())
if __name__=='__main__':unittest.main()
