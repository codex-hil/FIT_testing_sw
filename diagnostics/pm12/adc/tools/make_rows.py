import argparse
from pathlib import Path
import jedlib
DEFAULT_MAP=Path('/home/codex-hil/.local/opt/xilinx/14.7/ISE_DS/ISE/xbr/data/xc2c128.map')

def mapped_rows(fuses,mapping):
 rows=[0]*80;masks=[0]*80;seen=[]
 lines=Path(mapping).read_text().splitlines()
 if len(lines)!=752:raise ValueError('Expected 752 map columns')
 for col,line in enumerate(lines):
  empty=True
  for row,t in enumerate(line.split('\t')[:80]):
   if t:
    empty=False
    if t.isdigit():
     idx=int(t);v=fuses[idx];seen.append(idx);masks[row]|=1<<(751-col)
    elif t.startswith('spare'):v=1
    else:raise ValueError((col,row,t))
   else:v=0 if empty else 1
   rows[row]|=v<<(751-col)
 if len(set(seen))!=len(fuses) or len(seen)!=len(fuses):raise ValueError('Incomplete or duplicate fuse map')
 return rows,masks

if __name__=='__main__':
 root=Path(__file__).resolve().parents[1]
 parser=argparse.ArgumentParser()
 parser.add_argument('--map',type=Path,default=DEFAULT_MAP)
 parser.add_argument('--jed',type=Path,default=root/'cpld/build/design.jed')
 parser.add_argument('--out',type=Path,default=root/'work/sram-rows.txt')
 args=parser.parse_args();parsed=jedlib.read(args.jed)
 rows,masks=mapped_rows(parsed['fuses'],args.map)
 args.out.parent.mkdir(parents=True,exist_ok=True)
 args.out.write_text(''.join(f'{r:0188x} {m:0188x}\n' for r,m in zip(rows,masks)))
 print('mapped',len(parsed['fuses']),'fuses; JEDEC sha256',parsed['sha256'])
