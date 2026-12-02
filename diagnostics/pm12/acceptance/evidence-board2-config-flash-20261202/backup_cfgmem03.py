import sys,json,hashlib,subprocess,datetime,shutil
from pathlib import Path
sys.path[:0]=['/home/codex-hil/lab-instruments','/home/codex-hil/fit-testing-publish/diagnostics/pm12/acceptance','/home/codex-hil/FIT_PM_FW_uPC/tools/hardware']
from labinstruments.eye_pm12_leases import canonical_leases
from station import console,jtag_command
from pm12_console_regression import capture
from pm12_power import wait_power_good
P=Path(__file__).parent;O=P/'flash-backup03';O.mkdir();cfg=json.loads(Path('/srv/codex-hil-nvme/pm12-eye-map-20261126/station-board-only.json').read_text());cfg['jtag_workspace']=str(O/'work');r={'status':'ERROR','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Read-only config flash backup using SRAM SPI helper. No flash erase/program commands.'}
bit=Path('/srv/codex-hil-nvme/pm12-default-lpm-20261126/pm/artifacts/pm12_ipbus_adc.bit');assert hashlib.sha256(bit.read_bytes()).hexdigest()=='afb18955d2b6fa6274d4572b7cd274190dc56d83e6606428b80fc4fe8b339942'
try:
 with canonical_leases():
  with console(cfg) as u:r['pgood']=wait_power_good(u,capture);r['bus_release']=capture(u,'@CFG BOOT')
  with jtag_command(cfg,O) as prefix:
   with (O/'readback.log').open('w') as f:subprocess.run(prefix+['-mode','batch','-nolog','-nojournal','-notrace','-source',str(P/'backup_cfgmem.tcl'),'-tclargs',cfg['jtag_cable'],cfg['hw_server'],str(O),str(bit)],stdout=f,stderr=subprocess.STDOUT,check=True,timeout=600)
  assert 'FLASH_BACKUP_COMPLETE' in (O/'readback.log').read_text();a=(O/'flash-backup1.bin').read_bytes();b=(O/'flash-backup2.bin').read_bytes();assert len(a)==len(b)==8388608 and a==b
  r.update(status='PASS',bytes=len(a),sha256=hashlib.sha256(a).hexdigest(),non_ff_bytes=sum(x!=255 for x in a))
except BaseException as e:r['error']=repr(e);raise
finally:(O/'result.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(r))
