import json
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mcu_analysis import capture_query,validate_reply,analyze


class MCUAnalysis(unittest.TestCase):
    def test_busy_sensor_read_is_separate_and_bounded(self):
        replies=iter(['ERR I2C BUSY\r\n','INA observed\r\n']);attempts=[];queries=[];delays=[]
        def capture(uart,command):
            queries.append(command)
            return dict(command=command,reply='I2C OWNER=80\r\n' if command=='@I2C' else next(replies))
        result=capture_query(None,'@POWER',capture,attempts,delays.append)
        self.assertEqual(result['reply'],'INA observed\r\n');self.assertEqual(len(attempts),2)
        self.assertEqual(attempts[0]['response']['reply'],'ERR I2C BUSY\r\n');self.assertEqual(delays,[.25])
        self.assertEqual(queries,['@POWER','@I2C','@POWER'])

    def test_other_errors_and_scratch_test_never_repeat(self):
        for command,reply in [('@POWER','ERR I2C NACK\r\n'),('@FPGATEST','ERR I2C BUSY\r\n')]:
            attempts=[]
            capture_query(None,command,lambda uart,cmd:dict(command=cmd,reply=reply),attempts,lambda seconds:None)
            self.assertEqual(len(attempts),1)

    def test_busy_exhaustion_stays_error(self):
        attempts=[]
        result=capture_query(None,'@INA 4',lambda uart,cmd:dict(command=cmd,reply='ERR I2C BUSY\r\n'),attempts,lambda seconds:None)
        self.assertEqual(len(attempts),3)
        with self.assertRaises(RuntimeError):validate_reply('@INA 4',result['reply'],'1803')

    def test_reported_pass_without_raw_sequence_is_not_evidence(self):
        self.assertEqual(analyze(dict(status='PASS'),1803)['status'],'ERROR')

    def test_captured_transcript_replays_but_wrong_chip_id_does_not(self):
        record=json.loads((Path(__file__).with_name('fixtures')/'mcu-pass-20261126.json').read_text())
        self.assertEqual(analyze(record,'1803')['status'],'PASS')
        row=next(row for row in record['records'] if row['command']=='@TEMP');row['reply']='TEMP REG=03 FF\r\n'
        self.assertEqual(analyze(record,'1803')['status'],'ERROR')

if __name__=='__main__':unittest.main()
