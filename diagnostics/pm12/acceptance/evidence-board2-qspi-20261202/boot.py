import sys,json,hashlib,subprocess,datetime,shutil
from pathlib import Path
sys.path[:0]=['/home/codex-hil/lab-instruments','/home/codex-hil/fit-testing-publish/diagnostics/pm12/acceptance','/home/codex-hil/FIT_PM_FW_uPC/tools/hardware']
from labinstruments.eye_pm12_leases import canonical_leases
from station import console,jtag_command
from pm12_console_regression import capture
from pm12_power import wait_power_good
P=Path(__file__).parent;O=P/'boot';O.mkdir();cfg=json.loads(Path('/srv/codex-hil-nvme/pm12-eye-map-20261126/station-board-only.json').read_text());cfg['jtag_workspace']=str(O/'work');r={'status':'ERROR','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Read-only config flash backup using SRAM SPI helper. No flash erase/program commands.'}
bit=Path('/srv/codex-hil-nvme/pm12-default-lpm-20261126/pm/artifacts/pm12_ipbus_adc.bit');assert hashlib.sha256(bit.read_bytes()).hexdigest()=='afb18955d2b6fa6274d4572b7cd274190dc56d83e6606428b80fc4fe8b339942'
try:
 with canonical_leases():
  assert json.loads((P/'program/result.json').read_text())['status']=='PASS_JTAG_FLASH_PROGRAM_FULL_READBACK'
  import time,re
  with console(cfg) as u:
   r['preboot_pgood']=wait_power_good(u,capture)
   r['hold']=capture(u,'@CFG HOLD');r['held']=capture(u,'@CFG');r['boot_start_monotonic']=time.monotonic();r['boot_request']=capture(u,'@CFG BOOT')
   assert re.search(r'IN=[0-9A-F]1',r['held']['reply']),r['held']
   r['boot_polls']=[]
   for _ in range(160):
    row=capture(u,'@CFG');r['boot_polls'].append(row)
    m=re.search(r'IN=([0-9A-F]{2})',row['reply'])
    if m and int(m[1],16)&0x0b==0x0b:break
    time.sleep(.25)
   else:raise RuntimeError('No DONE/INIT/PROGRAM after flash boot')
   r['boot_done_elapsed_s']=time.monotonic()-r['boot_start_monotonic']
   r['after_boot']=[capture(u,c) for c in ['RS','@FPGA','@FPGATEST']]
   r['mcu_spi_pass']=any('FPGA TEST PASS 32 RESTORED' in row['reply'] for row in r['after_boot'])
   assert r['mcu_spi_pass'],r['after_boot']
  # Native alarm clear restarts the standard power/startup sequence when latched.
  with console(cfg) as u:
   r['alarm_clear']=capture(u,'CA');r['restart_gpio']=[]
   for _ in range(60):
    row=capture(u,'@HW');r['restart_gpio'].append(row)
    m=re.search(r'STATE 2157..2162=([0-9A-F]{24})',row['reply'])
    if m and int(m[1][8:10],16)==5:break
    time.sleep(.25)
   r['final_pgood']=wait_power_good(u,capture)
   r['final']=[capture(u,c) for c in ['@HW','RS','@CFG','@FPGA','@FPGATEST','@PLL']]
   hw=r['final'][0]['reply'];m=re.search(r'GPIOR0=([0-9A-F]{2}) A_OUT=([0-9A-F]{2})',hw)
   r['sysfail_off']=bool(m and not(int(m[1],16)&2) and (int(m[2],16)&1));assert r['sysfail_off'],r['final']
   assert any('FPGA TEST PASS 32 RESTORED' in row['reply'] for row in r['final'])
  # Read-only native USER1 report: no FPGA image load after PROGRAM_B boot.
  cfg['jtag_workspace']=str(O/'postboot-work')
  with jtag_command(cfg,O) as prefix:
   with (O/'postboot-jtag.log').open('w') as f:subprocess.run(prefix+['-mode','batch','-nolog','-nojournal','-notrace','-source','/home/codex-hil/fit-testing-publish/diagnostics/pm12/acceptance/probe_bypass.tcl','-tclargs',cfg['jtag_cable'],cfg['hw_server'],str(O),'1000'],stdout=f,stderr=subprocess.STDOUT,check=True,timeout=180)
  from jtag_transport_probe import decode
  r['postboot_jtag']=decode((O/'postboot-jtag.log').read_text());assert r['postboot_jtag']['integrated_states']['AFTER']['supported_integrated_report'],r['postboot_jtag']
  r['status']='PASS_QSPI33_BOOT_AND_SYSFAIL_OFF'
  r['cold_power_cycle']='External supply cold cycle NOT_RUN; PROGRAM_B boot plus native MCU alarm-clear power/startup sequence tested'

except BaseException as e:r['error']=repr(e);raise
finally:(O/'result.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(r))
