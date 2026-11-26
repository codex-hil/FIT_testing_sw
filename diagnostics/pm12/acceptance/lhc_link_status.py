"""Passive LPM bridge/PM telemetry and host network observations; no resets."""
import json
from pathlib import Path
import re
import subprocess
import board_session as b

BRIDGE_REGISTERS=dict(private_control=0x100,bridge_control=0x120,status1=0x104,lan_link=0x124,
    to_lan=0x128,to_pm=0x12c,drop_lan=0x130,drop_pm=0x134,diag=0x184,
    ci1=0x188,bad1=0x18c,ci2=0x190,bad2=0x194,restores=0x198,epoch=0x19c)

def bridge_snapshot(device):return {name:device.read(address) for name,address in BRIDGE_REGISTERS.items()}

def decode_pm(text):
    value=int(text,16);mask=0xffffffff
    if value&mask!=0x504d5a04 or (value>>208)&mask!=0x504d4442:raise ValueError('Wrong PM USER1 signatures')
    flags=(value>>240)&mask
    return dict(raw=text,command=(value>>496)&0xffff,sys_tick=(value>>32)&mask,
        net_tick=(value>>464)&mask,flags=flags,rx_frames=(value>>272)&mask,
        tx_frames=(value>>304)&mask,rx_error_samples=(value>>400)&0xffff,
        healthy=(flags&0x3ff)==0x3ef and not bool(flags&0xc10))

def read_pm(cfg,out):
    from station import jtag_command
    out=Path(out);out.mkdir()
    script=out/'passive.tcl'
    script.write_text('source '+str(b.PM/'adc/tools/common.tcl')+'\npm12_open\nscan_ir_hw_jtag 102 -tdi 3fffffffffffffffffffffffc2\nfor {set n 0} {$n<3} {incr n} {\n puts "PM_LINK_STATUS $n [scan_dr_hw_jtag 524 -tdi 0]"\n after 500\n}\npm12_close\nexit\n')
    with jtag_command(dict(cfg,jtag_workspace=str(out/'jtag-work')),out) as prefix:
        with (out/'jtag.log').open('w') as log:
            subprocess.run(prefix+['-mode','batch','-nolog','-nojournal','-notrace','-source',str(script),'-tclargs',cfg['jtag_cable'],cfg.get('hw_server','localhost:3121'),'unused','0'],stdout=log,stderr=subprocess.STDOUT,check=True,timeout=180)
    rows=[dict(index=int(index),**decode_pm(raw)) for index,raw in re.findall(r'^PM_LINK_STATUS (\d+) ([0-9a-fA-F]+)$',(out/'jtag.log').read_text(),re.M)]
    if [r['index'] for r in rows]!=[0,1,2]:raise ValueError('Incomplete passive PM telemetry')
    b.write(out/'telemetry.json',rows);return rows

def network_snapshot():
    result={};interfaces=set()
    for peer in ('192.168.2.240','192.168.2.241'):
        result[peer]={}
        for key,cmd in [('route',['ip','-j','route','get',peer]),('neighbor',['ip','-j','neigh','show','to',peer])]:
            proc=subprocess.run(cmd,capture_output=True,text=True,timeout=5)
            result[peer][key]=json.loads(proc.stdout) if proc.returncode==0 else {'error':proc.stderr}
        if isinstance(result[peer]['route'],list):interfaces.update(row['dev'] for row in result[peer]['route'] if 'dev' in row)
    result['interfaces']={}
    for interface in interfaces:
        data={}
        for name in ('address','speed','duplex','carrier','operstate'):
            try:data[name]=(Path('/sys/class/net')/interface/name).read_text().strip()
            except OSError as error:data[name]={'error':str(error)}
        result['interfaces'][interface]=data
    return result
