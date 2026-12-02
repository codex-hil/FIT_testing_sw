import sys,json,hashlib,subprocess,datetime,shutil
from pathlib import Path
sys.path[:0]=['/home/codex-hil/lab-instruments','/home/codex-hil/fit-testing-publish/diagnostics/pm12/acceptance','/home/codex-hil/FIT_PM_FW_uPC/tools/hardware']
from labinstruments.eye_pm12_leases import canonical_leases
from station import console,jtag_command
from pm12_console_regression import capture
from pm12_power import wait_power_good
P=Path(__file__).parent;O=P/'program';O.mkdir();cfg=json.loads(Path('/srv/codex-hil-nvme/pm12-eye-map-20261126/station-board-only.json').read_text());cfg['jtag_workspace']=str(O/'work');r={'status':'ERROR','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Read-only config flash backup using SRAM SPI helper. No flash erase/program commands.'}
bit=P/'pm12_lpm_qspi33.bit';shutil.copy2(P/'pm12_lpm_qspi33.bin',O/'pm12_lpm_qspi33.bin');r['bit_sha256']=hashlib.sha256(bit.read_bytes()).hexdigest();r['scope']='JTAG configuration Flash erase/program/verify; approved same routed design QSPIx4 CONFIGRATE33'
try:
 with canonical_leases():
  with console(cfg) as u:r['pgood']=wait_power_good(u,capture);r['bus_release']=capture(u,'@CFG BOOT')
  with jtag_command(cfg,O) as prefix:
   with (O/'readback.log').open('w') as f:subprocess.run(prefix+['-mode','batch','-nolog','-nojournal','-notrace','-source',str(P/'program.tcl'),'-tclargs',cfg['jtag_cable'],cfg['hw_server'],str(O),str(bit)],stdout=f,stderr=subprocess.STDOUT,check=True,timeout=600)
  assert 'QSPI_PROGRAM_VERIFY_COMPLETE' in (O/'readback.log').read_text()
  a=(O/'flash-after.bin').read_bytes();image=(P/'pm12_lpm_qspi33.bin').read_bytes();previous=Path('/srv/codex-hil-nvme/pm12-config-flash-20261201/flash-verify/flash-backup1.bin').read_bytes()
  assert a==image+previous[len(image):]
  r.update(status='PASS_JTAG_FLASH_PROGRAM_FULL_READBACK',bytes=len(a),sha256=hashlib.sha256(a).hexdigest(),image_bytes=len(image))

except BaseException as e:r['error']=repr(e);raise
finally:(O/'result.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(r))
