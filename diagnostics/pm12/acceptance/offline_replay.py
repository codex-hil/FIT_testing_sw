#!/usr/bin/env python3
"""Replay a packaged analyzer with project/network/device access denied.

Python/scientific dependencies come from the caller's installed environment.
All project inputs must come from --package, all outputs from --scratch.
This checks dependency closure for trusted analysis code; it is not a sandbox
for untrusted programs. Original package files are never modified.
"""
import argparse
import hashlib
import importlib.machinery
import json
import os
from pathlib import Path
import runpy
import sys


def inside(path,roots):
    return any(path.is_relative_to(root) for root in roots)


def replay(package,scratch,script,arguments,expected,actual,receipt):
    package=Path(package).resolve();scratch=Path(scratch).resolve();script=Path(script).resolve()
    expected=Path(expected).resolve();actual=Path(actual).resolve();receipt=Path(receipt).resolve()
    if not script.is_relative_to(package) or not expected.is_relative_to(package):raise ValueError('Script/expected result must be packaged inputs')
    if scratch.is_relative_to(package) or not actual.is_relative_to(scratch) or not receipt.is_relative_to(scratch):raise ValueError('Separate scratch outputs required')
    scratch.mkdir(parents=True,exist_ok=True)
    for name in ('tmp','matplotlib'):(scratch/name).mkdir(exist_ok=True)
    os.environ['TMPDIR']=str(scratch/'tmp');os.environ['MPLCONFIGDIR']=str(scratch/'matplotlib')
    os.environ['PYTHONDONTWRITEBYTECODE']='1';sys.dont_write_bytecode=True
    python_roots=[Path(sys.prefix).resolve(),Path(sys.base_prefix).resolve()]
    input_roots=[package,scratch,*python_roots,*map(Path,('/etc','/lib','/lib64','/proc','/sys'))]
    denied_imports=[]
    class Finder:
        @classmethod
        def find_spec(cls,fullname,path=None,target=None):
            spec=importlib.machinery.PathFinder.find_spec(fullname,path,target)
            if spec is not None:
                origins=([spec.origin] if spec.origin and spec.origin not in ('built-in','frozen') else
                         list(spec.submodule_search_locations or []))
                if any(not inside(Path(origin).resolve(),[package,*python_roots]) for origin in origins):
                    denied_imports.append(fullname)
                    raise ModuleNotFoundError('External project import denied: '+fullname)
            return spec
    sys.meta_path=[Finder if finder is importlib.machinery.PathFinder else finder for finder in sys.meta_path]
    def audit(event,args):
        if event in ('socket.connect','socket.connect_ex','socket.sendto','socket.bind'):
            raise PermissionError('Network access denied during offline replay')
        if event not in ('open','os.scandir') or not args or not isinstance(args[0],(str,bytes,os.PathLike)):return
        path=Path(os.fsdecode(args[0])).resolve()
        if str(path) in ('/dev/null','/dev/urandom','/dev/random'):return
        writing=(event=='open' and ((isinstance(args[1],str) and any(c in args[1] for c in 'wa+x')) or
                 (len(args)>2 and isinstance(args[2],int) and args[2]&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC))))
        if not inside(path,[scratch] if writing else input_roots):
            raise PermissionError('External file access denied during offline replay: '+str(path))
    sys.addaudithook(audit);sys.path.insert(0,str(script.parent));sys.argv=[str(script),*arguments]
    result=dict(status='ERROR',script=str(script.relative_to(package)),network='DENIED',external_project_files='DENIED')
    try:
        try:runpy.run_path(str(script),run_name='__main__')
        except SystemExit as error:
            if error.code not in (None,0):raise
        wanted=expected.read_bytes();observed=actual.read_bytes()
        if wanted!=observed:raise ValueError('Recomputed result differs byte-for-byte from packaged receipt')
        result.update(status='PASS',sha256=hashlib.sha256(observed).hexdigest(),bytes=len(observed))
    except BaseException as error:result['error']=repr(error)
    result['blocked_external_imports']=denied_imports
    receipt.parent.mkdir(parents=True,exist_ok=True);receipt.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result));return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('package','scratch','script','expected','actual','receipt'):parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('arguments',nargs=argparse.REMAINDER);args=parser.parse_args()
    arguments=args.arguments[1:] if args.arguments[:1]==['--'] else args.arguments
    result=replay(args.package,args.scratch,args.script,arguments,args.expected,args.actual,args.receipt)
    raise SystemExit(0 if result['status']=='PASS' else 1)
