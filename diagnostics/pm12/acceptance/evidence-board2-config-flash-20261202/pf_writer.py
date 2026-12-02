"""Original PM12 PF binary updater. Password is extracted privately from matching firmware.
Only explicit aligned destination/data accepted; caller owns physical leases/backup.
"""
import time,re,json,hashlib
from pathlib import Path

def crc_legacy(data):
 poly=0x04c11db7;table=[]
 for n in range(256):
  x=n<<24
  for _ in range(8):x=((x<<1)^(poly if x&0x80000000 else 0))&0xffffffff
  table.append(x)
 reverse=[int(f'{n:08b}'[::-1],2) for n in range(256)];crc=0xffffffff
 for n in data:crc=((crc<<8)&0xffffffff)^table[(crc>>24)^reverse[n]]
 return crc

def read_exact(u,n,timeout):
 end=time.monotonic()+timeout;b=bytearray()
 while len(b)<n:
  x=u.read(n-len(b))
  if x:b+=x
  elif time.monotonic()>end:raise TimeoutError(f'PF response truncated {len(b)}/{n}')
 return bytes(b)

def line(u,timeout=10):
 end=time.monotonic()+timeout;b=bytearray()
 while len(b)<1024:
  x=u.read(1)
  if x:
   b+=x
   if b.endswith(b'\r\n'):return bytes(b)
  elif time.monotonic()>end:raise TimeoutError('PF line timeout: '+repr(bytes(b)))
 raise ValueError('PF line too long')

def program(u,start,data,progress):
 if not data or start%65536 or start+len(data)>8388608:raise ValueError('Unaligned or out-of-range PF image')
 fw=Path('/home/codex-hil/FIT_PM_FW_uPC/development/build/development.bin').read_bytes();assert hashlib.sha256(fw).hexdigest()=='f49643c80c6189afebdaa3f7301f4ecebacb55645e60456f66831106d38b9464'
 pw=fw[0x2b76:0x2b7e];u.reset_input_buffer();u.write(b'PF\r'+pw);u.flush()
 auth=line(u);assert auth==b'OK\r\n',auth
 ident=line(u);assert ident==b'00176001\r\n',ident
 # A correct authenticated JEDEC response precedes any address/erase command.
 r={'start':start,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'jedec_reply':ident.decode().strip(),'expected_crc':f'{crc_legacy(data):08X}','chunks':0,'started_monotonic':time.monotonic()}
 u.write(start.to_bytes(3,'little')+(start+len(data)-1).to_bytes(3,'little'));u.flush()
 for offset in range(0,len(data),256):
  token=read_exact(u,1,30);assert token==b'\x01',('Bad PF chunk request',offset,token)
  block=data[offset:offset+256];assert u.write(block)==len(block);u.flush();r['chunks']+=1
  if offset==0 or offset//65536!=(offset-256)//65536:progress(dict(r,sent=offset+len(block),elapsed_s=time.monotonic()-r['started_monotonic']))
 response=line(u,180);assert re.fullmatch(b'[0-9A-F]{8}\r\n',response),response;r['reported_crc']=response.decode().strip();r['elapsed_s']=time.monotonic()-r['started_monotonic'];r['crc_match']=r['reported_crc']==r['expected_crc'];progress(r);assert r['crc_match'],r
 return r
