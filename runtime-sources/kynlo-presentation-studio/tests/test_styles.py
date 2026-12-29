#!/usr/bin/env python3
"""Check source-backed Guizang palettes and their dual-output behavior."""
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]
NODE=os.environ.get('KYNLO_NODE','node')
CATALOG=json.loads((ROOT/'assets/guizang-style-catalog.json').read_text())
N={'p':'http://schemas.openxmlformats.org/presentationml/2006/main','a':'http://schemas.openxmlformats.org/drawingml/2006/main'}
HEADINGS={'monocle-classic':'墨水经典','indigo-porcelain':'靛蓝瓷','forest-ink':'森林墨','kraft-paper':'牛皮纸','dune':'沙丘',
          'ikb':'克莱因蓝','lemon-yellow':'柠檬黄','lemon-green':'柠檬绿','safety-orange':'安全橙'}

def sections(file):
    text=(ROOT/file).read_text(encoding='utf-8')
    return re.findall(r'^## ([^\n]+)\n(.*?)(?=^## |\Z)',text,re.M|re.S)

def css_values(body):
    block=re.search(r'```css\s*(.*?)```',body,re.S)
    if not block: raise AssertionError('Missing upstream CSS palette')
    return {key:val.lower() for key,val in re.findall(r'--([a-z-]+)\s*:\s*(#[0-9a-fA-F]{6})\s*;',block.group(1))}

def example(style,theme):
    def slide(name,surface):
        return {'id':name,'title':name,'surface':surface,'notes':{'purpose':'Check the selected surface.','talk':['Observe the color and editable content.'],'transition':'Continue to the next surface.'},
                'objects':[{'id':'heading','type':'text','style':'title','box':[80,70,1000,90],'text':'Theme sample'},
                           {'id':'accent-block','type':'shape','geometry':'rect','box':[80,210,150,80],'fill':'accent','stroke':'none'},
                           {'id':'example-table','type':'table','box':[300,210,650,150],'rows':[['One','Two'],['Three','Four']],'header':True}]}
    return {'version':1,'title':'Theme sample','style':style,'theme':theme,'slides':[slide('paper','paper'),slide('ink','ink'),slide('accent','accent')]}

class StyleTests(unittest.TestCase):
    def test_template_menu_exposes_real_families_and_their_palettes(self):
        result=subprocess.run([NODE,str(ROOT/'scripts/render-dual.mjs'),'--list-templates'],capture_output=True,text=True,timeout=25)
        self.assertEqual(result.returncode,0,result.stderr)
        templates={entry['id']:entry for entry in json.loads(result.stdout)['templates']}
        self.assertEqual(set(templates),{'editorial','swiss','opensource','academic'})
        self.assertEqual({p['id'] for p in templates['editorial']['palettes']},{'monocle-classic','indigo-porcelain','forest-ink','kraft-paper','dune'})
        self.assertEqual({p['id'] for p in templates['swiss']['palettes']},{'ikb','lemon-yellow','lemon-green','safety-orange'})
        self.assertEqual({p['id'] for p in templates['opensource']['palettes']},{'sc-paper-ink','sc-swiss-modern','sc-notebook-tabs','sc-electric-studio','ed-white-red'})
        self.assertTrue(templates['editorial']['source'].endswith('/template.html'))
        self.assertTrue(templates['swiss']['source'].endswith('/template-swiss.html'))
        self.assertTrue(all(not t['automatic_layout_generation'] for t in templates.values()))

    def test_user_can_select_template_and_palette_per_build(self):
        with tempfile.TemporaryDirectory(prefix='kynlo-template-choice-') as tmp:
            root=Path(tmp); sp=root/'source.json'; source=example('editorial','forest-ink')
            original=json.dumps(source);sp.write_text(original,encoding='utf-8')
            for family,palette in [('swiss','ikb'),('editorial','kraft-paper')]:
                out=root/family
                result=subprocess.run([NODE,str(ROOT/'scripts/render-dual.mjs'),'--spec',str(sp),'--out',str(out),'--template',family,'--theme',palette],capture_output=True,text=True,timeout=25)
                self.assertEqual(result.returncode,0,result.stderr)
                selected=json.loads((out/'spec.json').read_text());manifest=json.loads((out/'manifest.json').read_text())
                self.assertEqual((selected['style'],selected['theme']),(family,palette))
                self.assertEqual(manifest['selection_overrides'],{'template':family,'theme':palette})
                self.assertEqual(manifest['source_spec_sha256'],__import__('hashlib').sha256(original.encode()).hexdigest())
                self.assertIn(f'data-guizang-theme="{palette}"',(out/'deck.html').read_text())
                with ZipFile(out/'deck.pptx') as z:
                    tree=ET.fromstring(z.read('ppt/slides/slide1.xml'))
                    self.assertEqual(tree.find('./p:cSld/p:bg/p:bgPr/a:solidFill/a:srgbClr',N).get('val').lower(),CATALOG['themes'][palette]['paper'][1:])
                    self.assertTrue(tree.findall('.//p:sp',N));self.assertEqual(len(tree.findall('.//a:tbl',N)),1)
            self.assertEqual(sp.read_text(),original)
            out=root/'missing-theme'
            result=subprocess.run([NODE,str(ROOT/'scripts/render-dual.mjs'),'--spec',str(sp),'--out',str(out),'--template','swiss'],capture_output=True,text=True,timeout=25)
            self.assertNotEqual(result.returncode,0);self.assertIn('requires a compatible --theme',result.stderr);self.assertFalse(out.exists())
            source['slides'][0]['design_reference']='A01';sp.write_text(json.dumps(source))
            out=root/'wrong-layout-family'
            result=subprocess.run([NODE,str(ROOT/'scripts/render-dual.mjs'),'--spec',str(sp),'--out',str(out),'--template','swiss','--theme','ikb'],capture_output=True,text=True,timeout=25)
            self.assertNotEqual(result.returncode,0);self.assertIn('design_reference does not match',result.stderr);self.assertFalse(out.exists())

    def test_every_guizang_palette_matches_its_pinned_source(self):
        for family,source in [('editorial',CATALOG['sources']['editorial']),('swiss',CATALOG['sources']['swiss'])]:
            upstream=sections(source)
            for name,item in CATALOG['themes'].items():
                if item['family']!=family: continue
                found=[body for heading,body in upstream if HEADINGS[name] in heading]
                self.assertEqual(len(found),1,name)
                values=css_values(found[0])
                fields={'paper':'paper','ink':'ink'}
                fields.update({'paperTint':'paper-tint','inkTint':'ink-tint'} if family=='editorial' else {'accent':'accent','accentOn':'accent-on'})
                for field,upstream_name in fields.items(): self.assertEqual(item[field].lower(),values[upstream_name],f'{name}/{field}')

    def test_all_themes_reach_both_outputs_and_keep_native_objects(self):
        with tempfile.TemporaryDirectory(prefix='kynlo-style-tests-') as tmp:
            root=Path(tmp)
            for name,theme in CATALOG['themes'].items():
                with self.subTest(theme=name):
                    spec=example(theme['family'],name); sp=root/f'{name}.json'; out=root/name
                    sp.write_text(json.dumps(spec),encoding='utf-8')
                    result=subprocess.run([NODE,str(ROOT/'scripts/render-dual.mjs'),'--spec',str(sp),'--out',str(out)],capture_output=True,text=True,timeout=25)
                    self.assertEqual(result.returncode,0,result.stderr)
                    html=(out/'deck.html').read_text(encoding='utf-8');manifest=json.loads((out/'manifest.json').read_text())
                    self.assertEqual(manifest['theme'],name)
                    self.assertIn(f'data-guizang-theme="{name}"',html)
                    self.assertIn(f'--accent:{theme["accent"]}',html)
                    for i,surface in enumerate(('paper','ink','accent'),1):
                        fg=theme['ink'] if surface=='paper' else theme['paper'] if surface=='ink' else theme['accentOn']
                        self.assertIn(f'background:{theme[surface]};color:{fg}',html)
                        with ZipFile(out/'deck.pptx') as z:
                            tree=ET.fromstring(z.read(f'ppt/slides/slide{i}.xml'))
                            bg=tree.find('./p:cSld/p:bg/p:bgPr/a:solidFill/a:srgbClr',N)
                            self.assertIsNotNone(bg);self.assertEqual(bg.get('val').lower(),theme[surface][1:])
                            shapes=tree.findall('.//p:sp',N)
                            heading=next(x for x in shapes if x.find('./p:nvSpPr/p:cNvPr',N).get('name')=='heading')
                            self.assertEqual(heading.find('.//a:rPr/a:solidFill/a:srgbClr',N).get('val').lower(),fg[1:])
                            self.assertEqual(heading.find('.//a:latin',N).get('typeface'),theme['titleFont'])
                            self.assertEqual(len(tree.findall('.//a:tbl',N)),1)
                    if name=='safety-orange': self.assertTrue(manifest['warnings'])
                    else: self.assertEqual(manifest['warnings'],[])

    def test_rejects_family_mismatch_and_unregistered_reference(self):
        with tempfile.TemporaryDirectory(prefix='kynlo-style-reject-') as tmp:
            root=Path(tmp)
            cases=[(example('editorial','ikb'),'not available for editorial'),(example('swiss','ikb'),'design_reference does not match')]
            cases[1][0]['slides'][0]['design_reference']='S23'
            for i,(spec,message) in enumerate(cases):
                sp=root/f'{i}.json';sp.write_text(json.dumps(spec));out=root/f'out-{i}'
                r=subprocess.run([NODE,str(ROOT/'scripts/render-dual.mjs'),'--spec',str(sp),'--out',str(out)],capture_output=True,text=True,timeout=25)
                self.assertNotEqual(r.returncode,0);self.assertIn(message,r.stderr);self.assertFalse(out.exists())

    def test_explicit_fonts_are_shared_and_unsafe_names_are_rejected(self):
        with tempfile.TemporaryDirectory(prefix='kynlo-style-fonts-') as tmp:
            root=Path(tmp);spec=example('editorial','forest-ink')
            spec['fonts']={'title':'Arial','body':'Georgia','mono':'Courier New'}
            sp=root/'font.json';sp.write_text(json.dumps(spec));out=root/'font-output'
            result=subprocess.run([NODE,str(ROOT/'scripts/render-dual.mjs'),'--spec',str(sp),'--out',str(out)],capture_output=True,text=True,timeout=25)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(json.loads((out/'manifest.json').read_text())['fonts']['title'],'Arial')
            self.assertIn("46px/1.15 'Arial'",(out/'deck.html').read_text())
            with ZipFile(out/'deck.pptx') as z:
                tree=ET.fromstring(z.read('ppt/slides/slide1.xml'))
                shape=next(x for x in tree.findall('.//p:sp',N) if x.find('./p:nvSpPr/p:cNvPr',N).get('name')=='heading')
                self.assertEqual(shape.find('.//a:latin',N).get('typeface'),'Arial')
            spec['fonts']['title']="Arial'; color:red"
            sp.write_text(json.dumps(spec));out=root/'invalid-output'
            result=subprocess.run([NODE,str(ROOT/'scripts/render-dual.mjs'),'--spec',str(sp),'--out',str(out)],capture_output=True,text=True,timeout=25)
            self.assertNotEqual(result.returncode,0);self.assertIn('Invalid font name',result.stderr);self.assertFalse(out.exists())

if __name__=='__main__': unittest.main(verbosity=2)
