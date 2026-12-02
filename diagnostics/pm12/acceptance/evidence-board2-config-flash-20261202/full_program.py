import sys,json,hashlib,datetime
from pathlib import Path
sys.path[:0]=[str(Path(__file__).parent),'/home/codex-hil/lab-instruments','/home/codex-hil/fit-testing-publish/diagnostics/pm12/acceptance','/home/codex-hil/FIT_PM_FW_uPC/tools/hardware']
from labinstruments.eye_pm12_leases import canonical_leases
from station import console,read_dna
from pm12_console_regression import capture
from pm12_power import wait_power_good
from pf_writer import program
P=Path(__file__).parent;O=P/'full-program';O.mkdir();cfg=json.loads(Path('/srv/codex-hil-nvme/pm12-eye-map-20261126/station-board-only.json').read_text());cfg['jtag_workspace']=str(O/'work');r={'status':'ERROR','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'target':'Approved LPM image at flash address zero through native ATxmega PF','writes':[]}
def save():(O/'result.json').write_text(json.dumps(r,indent=2)+'\n')
backup=(P/'flash-backup03/flash-backup1.bin').read_bytes();assert backup==(P/'flash-backup03/flash-backup2.bin').read_bytes() and backup==b'\xff'*8388608
try:
 with canonical_leases():
  r['dna']=read_dna(cfg,O);assert r['dna']=='2A17A1B40221242B';save()
  with console(cfg) as u:
   r['pgood']=wait_power_good(u,capture);r['before']=capture(u,'RS');save()
   data=(P/'flash-backup03/boot-image.bin').read_bytes();r['image_sha256']=hashlib.sha256(data).hexdigest();r['image_bytes']=len(data);save()
   r['writes'].append(program(u,0,data,lambda v:(O/'progress.json').write_text(json.dumps(v,indent=2)+'\n')));save()
   import time
   time.sleep(2)
   r['after_program']=[capture(u,c) for c in ['@CFG','RS','@FPGATEST']];save()
   r['status']='PASS_NATIVE_PF_FULL_IMAGE_CRC'
except BaseException as e:r['error']=repr(e);raise
finally:save()
print(json.dumps(r))
