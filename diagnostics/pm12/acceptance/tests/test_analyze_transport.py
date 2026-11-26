import sys,unittest,tempfile,struct
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from analyze_transport import analyze_words,compute,export,verify,b

class Coherency(unittest.TestCase):
    def fixture(self,root):
        uid='PM12-K7-2A17A1B40221242B';buffers=[]
        for bank in (0,1):
            for ch in range(1,13):
                words=[ch|(bank<<12)|((i%4>=2)<<13) for i in range(4096)]
                path=root/f'ch{ch:02d}-bank{bank}.bin';path.write_bytes(struct.pack('<4096H',*words))
                buffers.append(dict(channel=ch,bank=bank,file=path.name,generation=bank+1,sha256=b.sha(path)))
                b.write(root/f'raw-ch{ch:02d}-bank{bank}.json',dict(channel=ch,bank=bank,words=words,repeated_words=words,
                        expected_generation=bank+1,observed_generation=[bank+1]))
        b.write(root/'measurement.json',dict(test='transport',status='PASS',board_uid=uid,
                identity_before={'uid':uid},identity_after={'uid':uid},buffers=buffers,finished_utc='2026-11-26T00:00:00Z'))
        b.write(root/'files.sha256.json',b.files(root))

    def test_complete_raw_format_and_independent_repeat_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.fixture(root)
            result=compute(root,'before-str')
            self.assertEqual(len(result['channels']),24);self.assertEqual(result['buffer_coherency'],'PASS')
            self.assertEqual(result['analog_acceptance'],'NOT_EVALUATED')
            path=root/'raw-ch01-bank0.json';raw=b.read(path);raw['repeated_words'][0]^=1;b.write(path,raw)
            b.write(root/'files.sha256.json',b.files(root))
            with self.assertRaisesRegex(ValueError,'generation differs'):compute(root,'before-str')

    def test_export_reanalysis_survives_json_integer_key_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);root=base/'raw';root.mkdir();self.fixture(root)
            cfg=base/'station.json';b.write(cfg,dict(board_uid='PM12-K7-2A17A1B40221242B',measurement_configuration={'reference_mhz':40.0787}))
            out=base/'export';export(root,out,cfg,'before-str')
            self.assertEqual(verify(out)['integrity'],'PASS')

    def test_stable_four_sample_strobe_and_both_ev_tags(self):
        for bank in (0,1):
            words=[0x321|(bank<<12)|((i%4>=2)<<13) for i in range(4096)]
            r=analyze_words(words,bank,'before-str')
            self.assertEqual(r['coherency'],'PASS');self.assertEqual(r['mean_code'],0x321)
            self.assertEqual(r['selected_count'],1023)
            self.assertEqual(r['timing']['rising_edges'],1024)
    def test_constant_ffff_failure_is_not_analog_pass(self):
        r=analyze_words([0x3fff]*4096,0,'before-str')
        self.assertEqual(r['coherency'],'FAIL');self.assertIn('EV selector',r['error'])
        r=analyze_words([0x3fff]*4096,1,'before-str')
        self.assertEqual(r['coherency'],'FAIL');self.assertIn('strobe edge',r['error'])

if __name__=='__main__':unittest.main()
