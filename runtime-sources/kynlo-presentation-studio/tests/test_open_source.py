import hashlib
import html as html_lib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
NODE = os.environ.get('KYNLO_NODE', 'node')
STUDIO = Path(os.environ.get('KYNLO_STUDIO_PRESENTATION_ADAPTER', str(ROOT.parents[1]/'scripts/presentation_studio.py')))
N = {'p':'http://schemas.openxmlformats.org/presentationml/2006/main', 'a':'http://schemas.openxmlformats.org/drawingml/2006/main'}
THEMES = ('sc-paper-ink','sc-swiss-modern','sc-notebook-tabs','sc-electric-studio','ed-white-red')

def invoke(*args):
    return subprocess.run(list(map(str,args)),capture_output=True,text=True,timeout=40)

class OpenSourceTests(unittest.TestCase):
    def test_reference_files_match_pinned_git_blobs_and_license(self):
        for source in ('slidecraft','editorial-pptx-deck'):
            base=ROOT/'vendor/open-source'/source
            data=json.loads((base/'SOURCE.json').read_text())
            self.assertEqual(data['license'],'MIT')
            self.assertIn('MIT License',(base/'LICENSE').read_text())
            for name,meta in data['files'].items():
                raw=(base/name).read_bytes()
                blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
                self.assertEqual(blob,meta['git_blob_sha1'],name)
                self.assertEqual(hashlib.sha256(raw).hexdigest(),meta['sha256'],name)

    def test_source_colors_are_attributed_to_correct_styles(self):
        catalog=json.loads((ROOT/'assets/guizang-style-catalog.json').read_text())['themes']
        text=(ROOT/'vendor/open-source/slidecraft/references/STYLE_PRESETS.md').read_text().lower()
        for name,title in [('sc-paper-ink','paper & ink'),('sc-swiss-modern','swiss modern'),('sc-notebook-tabs','notebook tabs'),('sc-electric-studio','electric studio')]:
            section=text.split('. '+title,1)[1].split('\n---',1)[0]
            self.assertIn(catalog[name]['accent'],section)
            self.assertEqual(catalog[name]['designSource']['original_style'].lower(),title)
        css=(ROOT/'vendor/open-source/editorial-pptx-deck/shared/tokens.css').read_text().lower()
        self.assertIn(catalog['ed-white-red']['accent'],css)
        self.assertIn('georgia',css)

    def test_each_new_master_has_native_shapes_text_notes_and_no_slide_images(self):
        with tempfile.TemporaryDirectory(prefix='kynlo-open-styles-') as t:
            for name in THEMES:
                with self.subTest(theme=name):
                    spec=json.loads((ROOT/'examples'/f'{name}.spec.json').read_text())
                    out=Path(t)/name
                    p=invoke(NODE,ROOT/'scripts/render-dual.mjs','--spec',ROOT/'examples'/f'{name}.spec.json','--out',out)
                    self.assertEqual(p.returncode,0,p.stderr)
                    manifest=json.loads((out/'manifest.json').read_text())
                    self.assertEqual(manifest['visual_source']['original_style'],json.loads((ROOT/'assets/guizang-style-catalog.json').read_text())['themes'][name]['designSource']['original_style'])
                    html=(out/'deck.html').read_text()
                    with ZipFile(out/'deck.pptx') as z:
                        for i,slide in enumerate(spec['slides'],1):
                            xml=ET.fromstring(z.read(f'ppt/slides/slide{i}.xml'))
                            self.assertFalse(xml.findall('.//p:pic',N),name)
                            self.assertTrue(xml.findall('.//p:sp',N),name)
                            self.assertIn(f'ppt/notesSlides/notesSlide{i}.xml',z.namelist())
                            self.assertIn(slide['notes']['purpose'],z.read(f'ppt/notesSlides/notesSlide{i}.xml').decode())
                            for obj in slide['objects']:
                                if obj['type']=='text':
                                    self.assertIn(obj['text'],html_lib.unescape(html))
                                    self.assertIn(obj['text'],''.join(xml.itertext()))
                                if obj['type']=='table':
                                    self.assertEqual(len(xml.findall('.//a:tbl',N)),1)

    def test_historical_receipt_retains_previous_choice_and_rejects_tampering(self):
        history=ROOT/'assets/template-gallery-history'
        paths=list(history.glob('*/manifest.json'))
        self.assertTrue(paths)
        for manifest_path in sorted(paths):
            raw=manifest_path.read_bytes();sha=hashlib.sha256(raw).hexdigest()
            self.assertEqual(sha,manifest_path.parent.name)
            item=next(x for x in json.loads(raw)['themes'] if x['theme']=='forest-ink')
            receipt={'version':1,'style':item['style'],'theme':item['theme'],'selected_by':'user','gallery_sha256':sha,'preview_sha256':item['previews'][0]['sha256']}
            with tempfile.TemporaryDirectory(prefix='kynlo-history-') as t:
                choice=Path(t)/'choice.json';choice.write_text(json.dumps(receipt));out=Path(t)/'deck'
                p=invoke(NODE,ROOT/'scripts/render-dual.mjs','--spec',ROOT/'examples/listening-example.spec.json','--selection',choice,'--out',out)
                self.assertEqual(p.returncode,0,p.stderr)
                manifest=json.loads((out/'manifest.json').read_text())
                self.assertEqual(manifest['template_selection_status'],'historical')
                self.assertEqual(manifest['template_selection'],receipt)
                self.assertTrue(any('archived' in w for w in manifest['warnings']))
                receipt['preview_sha256']='0'*64;choice.write_text(json.dumps(receipt))
                bad=Path(t)/'bad'
                p=invoke(NODE,ROOT/'scripts/render-dual.mjs','--spec',ROOT/'examples/listening-example.spec.json','--selection',choice,'--out',bad)
                self.assertNotEqual(p.returncode,0)
                self.assertFalse(bad.exists())

    def test_theory_route_uses_new_choice_and_keeps_musicxml(self):
        self.assertTrue(STUDIO.is_file())
        with tempfile.TemporaryDirectory(prefix='kynlo-open-theory-') as t:
            choice=Path(t)/'choice.json';out=Path(t)/'deck'
            common=[sys.executable,STUDIO,'--module-root',ROOT,'--node',NODE]
            p=invoke(*common,'select','--theme','sc-paper-ink','--selected-by','user','--out',choice)
            self.assertEqual(p.returncode,0,p.stderr)
            p=invoke(*common,'build','--spec',ROOT/'examples/listening-example.spec.json','--selection',choice,'--out',out)
            self.assertEqual(p.returncode,0,p.stderr)
            spec=json.loads((out/'spec.json').read_text())
            self.assertEqual((spec['style'],spec['theme']),('opensource','sc-paper-ink'))
            self.assertEqual([o['stage'] for s in spec['slides'] for o in s['objects'] if o['type']=='score'],['clean','reveal'])
            self.assertTrue(list((out/'sources').glob('*.musicxml')))
            p=invoke(sys.executable,ROOT/'scripts/inspect-pptx.py',out)
            self.assertEqual(p.returncode,0,p.stdout+p.stderr)

if __name__=='__main__': unittest.main(verbosity=2)
