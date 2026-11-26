"""Subprocess isolation checks, synthetic inputs; no instrument operations."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOL=Path(__file__).resolve().parents[1]/'offline_replay.py'


class Replay(unittest.TestCase):
    def run_example(self,body,expected_status):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);package=root/'package';package.mkdir();scratch=root/'scratch'
            script=package/'analyze.py';script.write_text(body)
            expected=package/'expected.json';expected.write_text('same')
            actual=scratch/'actual.json';receipt=scratch/'receipt.json'
            command=[sys.executable,str(TOOL),'--package',str(package),'--scratch',str(scratch),'--script',str(script),
                     '--expected',str(expected),'--actual',str(actual),'--receipt',str(receipt),'--',str(actual)]
            process=subprocess.run(command,capture_output=True,text=True)
            result=json.loads(receipt.read_text())
            self.assertEqual(result['status'],expected_status,process.stdout+process.stderr)
            self.assertEqual(process.returncode,0 if expected_status=='PASS' else 1)
            return result

    def test_self_contained_output_matches(self):
        self.run_example("import sys\nfrom pathlib import Path\nPath(sys.argv[1]).write_text('same')\n",'PASS')

    def test_external_project_file_is_rejected(self):
        result=self.run_example("from pathlib import Path\nPath('/home/codex-hil/unavailable-offline-source').read_text()\n",'ERROR')
        self.assertIn('External file access denied',result['error'])

    def test_network_request_is_denied_before_connect(self):
        result=self.run_example("import socket\nsocket.create_connection(('127.0.0.1',9))\n",'ERROR')
        self.assertIn('Network access denied',result['error'])

    def test_result_difference_is_not_a_replay_pass(self):
        result=self.run_example("import sys\nfrom pathlib import Path\nPath(sys.argv[1]).write_text('different')\n",'ERROR')
        self.assertIn('differs byte-for-byte',result['error'])

if __name__=='__main__':unittest.main()
