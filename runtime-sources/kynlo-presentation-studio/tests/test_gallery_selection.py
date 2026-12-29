import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
NODE=os.environ.get('KYNLO_NODE','node')


class GalleryIntegrityTests(unittest.TestCase):
    def test_cached_visual_choices_match_current_sources(self):
        r=subprocess.run([NODE,str(ROOT/'scripts/template-gallery.mjs'),'--check'],text=True,capture_output=True,timeout=25)
        self.assertEqual(r.returncode,0,r.stderr)
        result=json.loads(r.stdout)
        self.assertEqual(len(result['themes']),15)
        self.assertEqual(set(result['boards']),{'editorial','swiss','opensource','academic'})

    def test_changed_preview_or_renderer_rejects_stale_gallery(self):
        manifest=json.loads((ROOT/'assets/template-gallery/manifest.json').read_text())
        for relative in ['assets/template-gallery/'+manifest['themes'][0]['previews'][0]['file'],'scripts/render-dual.mjs']:
            with self.subTest(path=relative), tempfile.TemporaryDirectory(prefix='kynlo-gallery-integrity-') as tmp:
                target=Path(tmp)
                needed=set(manifest['source_fingerprints'])|{'assets/template-gallery/manifest.json'}|{'assets/template-gallery/'+k for k in manifest['files']}
                for file in needed:
                    dest=target/file;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/file,dest)
                with (target/relative).open('ab') as stream: stream.write(b' changed')
                r=subprocess.run([NODE,str(target/'scripts/template-gallery.mjs'),'--check'],text=True,capture_output=True,timeout=25)
                self.assertNotEqual(r.returncode,0)
                self.assertTrue('stale' in r.stderr or 'changed' in r.stderr,r.stderr)


if __name__=='__main__': unittest.main(verbosity=2)
