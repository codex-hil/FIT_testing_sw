import sys,json,hashlib,subprocess,datetime,shutil
from pathlib import Path
sys.path[:0]=['/home/codex-hil/lab-instruments','/home/codex-hil/fit-testing-publish/diagnostics/pm12/acceptance','/home/codex-hil/FIT_PM_FW_uPC/tools/hardware']
from labinstruments.eye_pm12_leases import canonical_leases
from station import console,jtag_command
from pm12_console_regression import capture
from pm12_power import wait_power_good
P=Path(__file__).parent;O=P/'flash-verify';O.mkdir();cfg=json.loads(Path('/srv/codex-hil-nvme/pm12-eye-map-20261126/station-board-only.json').read_text());cfg['jtag_workspace']=str(O/'work');r={'status':'ERROR','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Read-only config flash backup using SRAM SPI helper. No flash erase/program commands.'}
bit=Path('/srv/codex-hil-nvme/pm12-default-lpm-20261126/pm/artifacts/pm12_ipbus_adc.bit');assert hashlib.sha256(bit.read_bytes()).hexdigest()=='afb18955d2b6fa6274d4572b7cd274190dc56d83e6606428b80fc4fe8b339942'
try:
 with canonical_leases():
  with console(cfg) as u:r['pgood']=wait_power_good(u,capture);r['bus_release']=capture(u,'@CFG BOOT')
  with jtag_command(cfg,O) as prefix:
   with (O/'readback.log').open('w') as f:subprocess.run(prefix+['-mode','batch','-nolog','-nojournal','-notrace','-source',str(P/'verify_cfgmem.tcl'),'-tclargs',cfg['jtag_cable'],cfg['hw_server'],str(O),str(bit)],stdout=f,stderr=subprocess.STDOUT,check=True,timeout=600)
  assert 'FLASH_BACKUP_COMPLETE' in (O/'readback.log').read_text()
  a=(O/'flash-backup1.bin').read_bytes();image=(P/'flash-backup03/boot-image.bin').read_bytes();backup=(P/'flash-backup03/flash-backup1.bin').read_bytes()
  expected=image+backup[len(image):];assert len(a)==8388608 and a==expected,'Full flash differs from expected image plus untouched tail'
  r.update(readback_pass=True,bytes=len(a),sha256=hashlib.sha256(a).hexdigest(),image_bytes=len(image),unchanged_tail_bytes=len(a)-len(image))
  (O/'result.json').write_text(json.dumps(r,indent=2)+'\n')
  import time,re
  with console(cfg) as u:
   r['preboot_pgood']=wait_power_good(u,capture)
   r['hold']=capture(u,'@CFG HOLD');r['held']=capture(u,'@CFG');r['boot_request']=capture(u,'@CFG BOOT')
   assert re.search(r'IN=[0-9A-F]1',r['held']['reply']),r['held']
   r['boot_polls']=[]
   for _ in range(20):
    row=capture(u,'@CFG');r['boot_polls'].append(row)
    m=re.search(r'IN=([0-9A-F]{2})',row['reply'])
    if m and int(m[1],16)&0x0b==0x0b:break
    time.sleep(.25)
   else:raise RuntimeError('No DONE/INIT/PROGRAM after flash boot')
   r['after_boot']=[capture(u,c) for c in ['RS','@FPGA','@FPGATEST']]
   r['mcu_spi_pass']=any('FPGA TEST PASS 32 RESTORED' in row['reply'] for row in r['after_boot'])
  # Read-only native USER1 report: no FPGA image load after PROGRAM_B boot.
  cfg['jtag_workspace']=str(O/'postboot-work')
  with jtag_command(cfg,O) as prefix:
   with (O/'postboot-jtag.log').open('w') as f:subprocess.run(prefix+['-mode','batch','-nolog','-nojournal','-notrace','-source','/home/codex-hil/fit-testing-publish/diagnostics/pm12/acceptance/probe_bypass.tcl','-tclargs',cfg['jtag_cable'],cfg['hw_server'],str(O),'1000'],stdout=f,stderr=subprocess.STDOUT,check=True,timeout=180)
  from jtag_transport_probe import decode
  r['postboot_jtag']=decode((O/'postboot-jtag.log').read_text());assert r['postboot_jtag']['integrated_states']['AFTER']['supported_integrated_report'],r['postboot_jtag']
  r['status']='PASS_MCU_UPDATE_FULL_READBACK_AND_FLASH_BOOT'
  r['cold_power_cycle']='NOT_RUN; PROGRAM_B reconfiguration and native USER1 functional signature verified'

except BaseException as e:r['error']=repr(e);raise
finally:(O/'result.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(r))
