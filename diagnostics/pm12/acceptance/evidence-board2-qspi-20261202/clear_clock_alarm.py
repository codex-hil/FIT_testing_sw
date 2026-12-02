import sys,json,time,re,datetime
from pathlib import Path
sys.path[:0]=['/home/codex-hil/lab-instruments','/home/codex-hil/fit-testing-publish/diagnostics/pm12/acceptance','/home/codex-hil/FIT_PM_FW_uPC/tools/hardware']
from labinstruments.eye_pm12_leases import canonical_leases
from station import console
from pm12_console_regression import capture
from pm12_power import wait_power_good,power_good
p=Path(__file__).parent/'clock-alarm-clear';p.mkdir();r={'status':'ERROR'}
cfg=json.loads(Path('/srv/codex-hil-nvme/pm12-eye-map-20261126/station-board-only.json').read_text())
def save():(p/'result.json').write_text(json.dumps(r,indent=2)+'\n')
try:
 with canonical_leases():
  with console(cfg) as u:
   r['pgood']=wait_power_good(u,capture);r['before']=capture(u,'@HW');m=re.search(r'GPIOR0=([0-9A-F]{2})',r['before']['reply']);assert m and int(m[1],16)&3==0,'CA would take power-restart path; abort'
   r['clear']=capture(u,'CA');r['polls']=[];save()
   for _ in range(30):
    row=capture(u,'@HW');r['polls'].append(row);save();assert power_good(row['reply']),row
    time.sleep(1)
   r['final']=[capture(u,c) for c in ['RS','@PLL','@TDC 0 82','@TDC 1 82','@TDC 2 82','@FPGATEST']]
   r['status']='COMPLETE';save()
except BaseException as e:r['error']=repr(e);raise
finally:save()
print(json.dumps(r['final']))
