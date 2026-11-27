"""Synthetic timing fixtures only, never physical hardware evidence."""
import collections,copy,json,struct,sys,tempfile,unittest,contextlib,gzip,io
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from campaign_timing_adapter import unwrap,fine_statistics,validate_tdc,validate_phase_scan
from phase_scan import run_scan
from phase_estimator import scan_codes

class Timing(unittest.TestCase):
 def test_fine_wrap_and_reserved_bits(self):
  hist,mean,spread=fine_statistics([127,0]*64)
  self.assertAlmostEqual(mean,127.5);self.assertAlmostEqual(spread,.5)
  self.assertEqual(unwrap([100,54,8,90,44],128),[100,54,8,-38,-84])
  for bad in [[],[8192]]:
   with self.assertRaises(ValueError):fine_statistics(bad)
 def fixture(self,root):
  report=dict(expected_channels=[12,11,10,9],sample_hz_assumed=40.0787e6*24,captures=[],statistics=[],final=dict(cfd_enabled=0,selected_port=0,pm_build=0xc7c42d28),directions_final={'6':dict(after=[0,0]),'7':dict(after=[0,0])})
  for port,ch in enumerate(report['expected_channels']):
   for suffix,count,phase in [('quiet-before',0,None),('discover',16,24)]+[(f'phase{k:02d}',128,k) for k in range(24,49)]+[('quiet-after',0,None)]:
    label=f'p{port}-'+suffix;directory=root/label;directory.mkdir();fine=(100-(phase or 24)*46)%128;words=[fine]*count
    counts=[0]*12;counts[ch-1]=count;hist=[{} for _ in range(12)];hist[ch-1]={str(fine):count} if count else {}
    row=dict(label=label,counts=counts,status=1,generation=len(report['captures'])+1,fine_histograms=hist,phase_bin=phase)
    report['captures'].append(row);(directory/'summary.json').write_text(json.dumps(row))
    for index in range(12):(directory/f'tdc{index+1:02d}.bin').write_bytes(struct.pack('<'+'H'*count,*words) if index==ch-1 else b'')
    if count==128:
     histogram,mean,spread=fine_statistics(words);report['statistics'].append(dict(label=label,channel=ch,port=port,count=count,phase_bin=phase,delay_ns=(phase-24)/report['sample_hz_assumed']*1e9,fine_mean_circular=mean,fine_std_circular=spread,fine_histogram={str(k):v for k,v in histogram.items()},coarse_histogram={'0':128}))
  return report
 def test_full_counts_statistics_and_safe_outputs(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);r=self.fixture(root);self.assertEqual(validate_tdc(root,r)['phase_events'],12800)
   for mutate in [lambda r:r['final'].update(cfd_enabled=1),lambda r:r['statistics'][0].update(delay_ns=100),lambda r:r['statistics'][0].update(fine_mean_circular=33),lambda r:r['captures'][1]['counts'].__setitem__(0,1)]:
    bad=copy.deepcopy(r);mutate(bad)
    with self.assertRaises(ValueError):validate_tdc(root,bad)
   path=root/'p0-phase24/tdc12.bin';path.write_bytes(struct.pack('<128H',*([8192]*128)))
   with self.assertRaises(ValueError):validate_tdc(root,r)

 def test_phase_replays_raw_and_rejects_forged_success(self):
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);code=0;start=0;events=[];return_shift=0
   def set_code(value):
    nonlocal code
    code=value
   def acquire():
    nonlocal start
    start+=10000;phase=round(code/65535*10)+(return_shift if start>1030000 else 0);rows=[]
    for lane in (8,9):
     bits=[int((start+i-phase)%48<24) for i in range(768*8)]
     words=[sum(bits[j+b]<<b for b in range(8)) for j in range(0,len(bits),8)]
     previous=int((start-1-phase)%48<24);records=[];prev=previous
     for j in range(0,len(words),3):
      value=sum(words[j+i]<<(8*i) for i in range(3));mask=value&~((value<<1)|prev)&0xffffff
      edges=[i for i in range(24) if mask>>i&1]
      records.append(dict(first_phase_bin=edges[0] if edges else 0,edge_count=len(edges),present=bool(edges),multiple=len(edges)>1));prev=value>>23
     rows.append(dict(logical=lane,slot=7,channel=lane-7,start_sample=start,previous=previous,words=words,phase_records=records))
    return dict(sample_ps=1e12/(40.0787e6*24),period_bins=24,channels=rows)
   def emit(kind,value):
    if kind=='raw':
     token='initial' if value['code'] is None else str(value['code'])
     with gzip.open(root/f"{value['stage']}-{token}-{value['repeat']}.json.gz",'wt') as stream:json.dump(value['capture'],stream)
    else:events.append(dict(kind=kind,**value))
   with contextlib.redirect_stdout(io.StringIO()):
    result=run_scan(set_code,acquire,lambda:None,emit,0,scan_codes(),[8,9],sleep=lambda value:None,initialize_zero=True,clock_mhz=20)
   report=dict(pass_=True,args=dict(restore_code='0',initialize_zero=True,transport='ipbus',held_slot7=True,clock_mhz=20,lanes='8,9',repeats=1),codes=scan_codes(),clock_conversion=dict(configured_sample_hz=40.0787*24e6),result=result)
   (root/'report.json').write_text(json.dumps(report));(root/'events.jsonl').write_text(''.join(json.dumps(row)+'\n' for row in events))
   _,validation,metrics,curves,_=validate_phase_scan(root,40.0787,[8,9])
   self.assertTrue(validation['pass_']);self.assertEqual(validation['captures'],104)
   self.assertEqual(len(curves),2)
   failed=copy.deepcopy(report);failed.update(pass_=False,error='restored phase differs from baseline')
   failed['result']['restore_error']='restored phase differs from baseline'
   (root/'report.json').write_text(json.dumps(failed))
   with self.assertRaisesRegex(ValueError,'not a complete scan with a retained'):
    validate_phase_scan(root,40.0787,[8,9],retain_failed=True)
   (root/'report.json').write_text(json.dumps(report))
   events[2]['estimates']['8' if '8' in events[2]['estimates'] else 8]['mean_bin']+=1
   (root/'events.jsonl').write_text(''.join(json.dumps(row)+'\n' for row in events))
   with self.assertRaisesRegex(ValueError,'differs from raw'):validate_phase_scan(root,40.0787,[8,9])
   events.clear();start=0;return_shift=6
   with contextlib.redirect_stdout(io.StringIO()),self.assertRaisesRegex(RuntimeError,'restored phase differs'):
    run_scan(set_code,acquire,lambda:None,emit,0,scan_codes(),[8,9],sleep=lambda value:None,initialize_zero=True,clock_mhz=20)
   report.update(pass_=False,error='restored phase differs from baseline',result={k:v for k,v in events[-1].items() if k!='kind'})
   (root/'report.json').write_text(json.dumps(report));(root/'events.jsonl').write_text(''.join(json.dumps(row)+'\n' for row in events))
   from fixture_batch import check_phase_return_failure
   retained=check_phase_return_failure(root,40.0787,[8,9])
   self.assertFalse(retained['raw_validation']['pass_']);self.assertEqual(retained['raw_validation']['captures'],104)
   self.assertTrue(all(abs(v-6)<1e-9 for v in retained['restore_phase_deltas_bins'].values()))
   report['result']['restore_command_accepted']=False;(root/'report.json').write_text(json.dumps(report))
   with self.assertRaisesRegex(ValueError,'restoration not verified'):check_phase_return_failure(root,40.0787,[8,9])
   events.clear();start=0;return_shift=0
   with contextlib.redirect_stdout(io.StringIO()):
    result=run_scan(set_code,acquire,lambda:None,emit,0,scan_codes(),[8,9],sleep=lambda value:None,initialize_zero=True,clock_mhz=20,bidirectional=True)
   report.update(pass_=True,error=None,result=result);report['args']['bidirectional']=True
   (root/'report.json').write_text(json.dumps(report));(root/'events.jsonl').write_text(''.join(json.dumps(row)+'\n' for row in events))
   _,validation,metrics,curves,_=validate_phase_scan(root,40.0787,[8,9])
   self.assertEqual(validation['captures'],205);self.assertTrue(validation['pass_'])
   self.assertEqual(len(list(root.glob('*.json.gz'))),205)
   differences=[row for row in metrics if row['name']=='max_abs_up_down_difference']
   self.assertEqual([row['value'] for row in differences],[0,0])
   down=next(row for row in events if row.get('stage')=='sweep-down')
   down['estimates'][8]['mean_bin']+=1
   (root/'events.jsonl').write_text(''.join(json.dumps(row)+'\n' for row in events))
   with self.assertRaisesRegex(ValueError,'differs from raw'):validate_phase_scan(root,40.0787,[8,9])

 def test_explicit_phase_selection_rejects_unfitted_duplicates_and_implicit_continuation(self):
  from fixture_batch import phase_selection
  cfg={'fitted_channels':[1,2,3,4]}
  self.assertEqual(phase_selection(cfg,'phase',[1,2,3],True),[1,2,3])
  for kind,channels,continuation in [('phase',None,True),('phase',[1,1],False),('phase',[5],False),('timing',[1],False)]:
   with self.assertRaises(ValueError):phase_selection(cfg,kind,channels,continuation)
if __name__=='__main__':unittest.main()
