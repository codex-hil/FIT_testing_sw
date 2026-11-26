import sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import ethernet_batch as e

class EthernetBatch(unittest.TestCase):
    def test_clock_authorization_required_before_any_plan_or_hardware_access(self):
        with patch.object(e,'validate') as validate:
            with self.assertRaisesRegex(ValueError,'authorization'):e.run('unused','unused',False)
            validate.assert_not_called()

if __name__=='__main__':unittest.main()
