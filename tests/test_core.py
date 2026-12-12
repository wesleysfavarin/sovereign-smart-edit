import os, tempfile, unittest, shutil
from pathlib import Path
from unittest.mock import patch
from smartedit import core
class CoreTests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory(); self.root=Path(self.t.name); self.env=patch.dict(os.environ,{'SMARTEDIT_WORKSPACE':str(self.root)}); self.env.start()
    def tearDown(self): self.env.stop(); self.t.cleanup()
    def test_ranges(self): self.assertEqual(core.normalize_ranges([[2,3],[1,2.5]],5),[[1,3]])
    def test_complement(self): self.assertEqual(core.complement([[1,2],[3,4]],5),[[0,1],[2,3],[4,5]])
    def test_invalid_range(self):
        with self.assertRaises(ValueError): core.normalize_ranges([[1,9]],5)
    def test_traversal(self):
        with self.assertRaises(ValueError): core.path('../evil.mp4',output=True)
    def test_symlink(self):
        (self.root/'outside').symlink_to('/tmp',target_is_directory=True)
        with self.assertRaises(ValueError): core.path('outside/test.mp4',output=True)
    def test_overwrite(self):
        (self.root/'out.mp4').touch()
        with self.assertRaises(FileExistsError): core.path('out.mp4',output=True)
    def sample_srt(self):
        (self.root/'a.srt').write_text('1\n00:00:00,000 --> 00:00:02,000\nEu eu quero falar\n\n2\n00:00:02,000 --> 00:00:04,000\nEu quero falar agora\n',encoding='utf8')
    def test_speech(self):
        self.sample_srt(); r=core.speech_review('a.srt'); self.assertTrue(r); self.assertFalse(r[0]['auto_remove'])
    def test_subtitles(self):
        self.sample_srt(); r=core.remap_subtitles('a.srt',[[1,2],[3,4]]); self.assertEqual([(s['start'],s['end']) for s in r],[(0,1),(1,2)])
    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'FFmpeg required')
    def test_real_video(self):
        p=self.root/'input.mp4'; core.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=size=320x180:rate=30:duration=4','-f','lavfi','-i','aevalsrc=if(lt(t\\,1)+gt(t\\,3)\\,0.25*sin(440*2*PI*t)\\,0):s=48000:d=4','-c:v','libx264','-c:a','aac','-shortest',str(p)])
        cuts=core.silence_ranges('input.mp4'); self.assertTrue(cuts); self.assertAlmostEqual(cuts[0][0],1.18,delta=.15)
        r=core.render('input.mp4','out.mp4',keep=[[0,1],[3,4]],title='Teste: edição',github='GitHub 100%',github_at=.6,normalize=True)
        self.assertTrue(r['video'] and r['audio']); self.assertEqual((r['width'],r['height']),(1280,720)); self.assertAlmostEqual(r['duration'],2,delta=.25)
        self.assertIn(r['overlay_renderer'],('pillow','drawtext')); self.assertEqual(r['warnings'],[])
        with patch.object(core,'overlay_renderer',return_value='none'):
            skipped=core.render('input.mp4','no-overlay.mp4',keep=[[0,1]],title='Sem renderizador')
        self.assertIsNone(skipped['overlay_renderer']); self.assertTrue(skipped['warnings'])
        r=core.render('input.mp4','vertical.mp4',keep=[[0,1]],aspect='9:16',outro='out.mp4',normalize=False)
        self.assertEqual((r['width'],r['height']),(720,1280)); self.assertAlmostEqual(r['duration'],3,delta=.25)
if __name__=='__main__': unittest.main()
