import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
MODULE=Path(os.environ.get('JAMES_SIMPLISTIC_PPT_ROOT',str(Path.home()/'.agents/skills/james-simplistic-ppt-skill'))).resolve()
NODE=os.environ.get('JAMES_NODE','node')


class PresentationStudioTests(unittest.TestCase):
    def run_studio(self,*args):
        return subprocess.run([sys.executable,str(ROOT/'scripts/presentation_studio.py'),'--module-root',str(MODULE),'--node',NODE,*map(str,args)],text=True,capture_output=True,timeout=40)

    def test_visual_choice_build_retains_native_objects_notes_and_music(self):
        with tempfile.TemporaryDirectory(prefix='theory-presentation-') as tmp:
            choice=Path(tmp)/'choice.json';out=Path(tmp)/'deck'
            r=self.run_studio('select','--theme','forest-ink','--selected-by','user','--out',choice)
            self.assertEqual(r.returncode,0,r.stderr)
            r=self.run_studio('build','--spec',MODULE/'examples/listening-example.spec.json','--selection',choice,'--out',out)
            self.assertEqual(r.returncode,0,r.stderr)
            receipt=json.loads((out/'template-selection.json').read_text())
            self.assertEqual((receipt['style'],receipt['theme']),('editorial','forest-ink'))
            self.assertEqual(json.loads((out/'manifest.json').read_text())['template_selection'],receipt)
            inspect=subprocess.run([sys.executable,str(MODULE/'scripts/inspect-pptx.py'),str(out)],text=True,capture_output=True,timeout=20)
            self.assertEqual(inspect.returncode,0,inspect.stdout+inspect.stderr)
            self.assertIn('"native_tables": 1',inspect.stdout)
            self.assertTrue(list((out/'sources').glob('*.musicxml')))

    def test_missing_selection_never_builds(self):
        with tempfile.TemporaryDirectory(prefix='theory-no-choice-') as tmp:
            out=Path(tmp)/'deck';r=self.run_studio('build','--spec',MODULE/'examples/listening-example.spec.json','--out',out)
            self.assertNotEqual(r.returncode,0);self.assertIn('--selection',r.stderr);self.assertFalse(out.exists())

    def test_changed_preview_receipt_never_builds(self):
        with tempfile.TemporaryDirectory(prefix='theory-wrong-preview-') as tmp:
            choice=Path(tmp)/'choice.json';out=Path(tmp)/'deck'
            r=self.run_studio('select','--theme','ikb','--selected-by','user','--out',choice);self.assertEqual(r.returncode,0,r.stderr)
            value=json.loads(choice.read_text());value['preview_sha256']='0'*64;choice.write_text(json.dumps(value))
            r=self.run_studio('build','--spec',MODULE/'examples/listening-example.spec.json','--selection',choice,'--out',out)
            self.assertNotEqual(r.returncode,0);self.assertIn('does not match',r.stderr);self.assertFalse(out.exists())


if __name__=='__main__':unittest.main(verbosity=2)
