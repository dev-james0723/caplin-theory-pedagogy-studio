#!/usr/bin/env python3
"""Verify native OOXML objects, content, notes and retained MusicXML files."""
import hashlib
import json
import posixpath
import sys
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET

P = 'http://schemas.openxmlformats.org/presentationml/2006/main'
A = 'http://schemas.openxmlformats.org/drawingml/2006/main'
R = 'http://schemas.openxmlformats.org/package/2006/relationships'
N = {'p': P, 'a': A, 'r': R}

def text(element):
    return ''.join(x.text or '' for x in element.findall('.//a:t', N))

def inspect(directory):
    root = Path(directory)
    spec = json.loads((root / 'spec.json').read_text(encoding='utf-8'))
    errors, slides = [], []
    with ZipFile(root / 'deck.pptx') as z:
        package_slides = sorted(n for n in z.namelist() if __import__('re').fullmatch(r'ppt/slides/slide\d+\.xml', n))
        if len(package_slides) != len(spec['slides']): errors.append('PPTX slide count differs from the spec')
        for index, slide in enumerate(spec['slides'], 1):
            slide_file = f'ppt/slides/slide{index}.xml'
            if slide_file not in z.namelist():
                errors.append(f'{slide["id"]}: slide file missing'); continue
            tree = ET.fromstring(z.read(slide_file))
            shapes = tree.findall('.//p:sp', N)
            by_name = {sp.find('./p:nvSpPr/p:cNvPr', N).get('name'): sp for sp in shapes if sp.find('./p:nvSpPr/p:cNvPr', N) is not None}
            tables = tree.findall('.//a:tbl', N)
            images = tree.findall('.//p:pic', N)
            required_tables = sum(o['type'] == 'table' for o in slide['objects'])
            required_scores = sum(o['type'] == 'score' for o in slide['objects'])
            required_images = sum(o['type'] in ('score','image') for o in slide['objects'])
            if len(tables) != required_tables: errors.append(f'{slide["id"]}: native table count mismatch')
            if len(images) != required_images: errors.append(f'{slide["id"]}: image count mismatch')
            transition = tree.find('./p:transition', N)
            if slide.get('transition','none') == 'fade':
                if transition is None or transition.find('./p:fade', N) is None: errors.append(f'{slide["id"]}: native fade transition missing')
            elif transition is not None: errors.append(f'{slide["id"]}: unexpected native transition')
            tindex = 0
            for obj in slide['objects']:
                if obj['type'] in ('text', 'shape'):
                    shape = by_name.get(obj['id'])
                    if shape is None: errors.append(f'{slide["id"]}/{obj["id"]}: native shape missing')
                    elif obj['type'] == 'text' and text(shape) != obj['text'].replace('\n',''):
                        errors.append(f'{slide["id"]}/{obj["id"]}: native text differs')
                if obj['type'] == 'table':
                    if tindex < len(tables):
                        actual = [text(c) for c in tables[tindex].findall('.//a:tr/a:tc', N)]
                        if actual != [v for row in obj['rows'] for v in row]: errors.append(f'{slide["id"]}/{obj["id"]}: native table values differ')
                    tindex += 1
                if obj['type'] == 'score':
                    source = root / obj['musicxml']
                    image = root / obj['engraving']
                    if not source.is_file() or hashlib.sha256(source.read_bytes()).hexdigest() != obj['source_sha256']:
                        errors.append(f'{slide["id"]}/{obj["id"]}: MusicXML source missing or changed')
                    if not image.is_file() or hashlib.sha256(image.read_bytes()).hexdigest() != obj['engraving_sha256']:
                        errors.append(f'{slide["id"]}/{obj["id"]}: engraving source missing or changed')
                if obj['type'] == 'image':
                    image = root / obj['image']
                    if not image.is_file() or hashlib.sha256(image.read_bytes()).hexdigest() != obj['image_sha256']:
                        errors.append(f'{slide["id"]}/{obj["id"]}: image source missing or changed')
            relname = f'ppt/slides/_rels/slide{index}.xml.rels'
            rels = ET.fromstring(z.read(relname)) if relname in z.namelist() else None
            targets = [r.get('Target') for r in rels or [] if r.get('Type','').endswith('/notesSlide')]
            if len(targets) != 1:
                errors.append(f'{slide["id"]}: native speaker notes relationship missing')
            else:
                target = targets[0]
                notes_path = target.lstrip('/') if target.startswith('/') else posixpath.normpath(posixpath.join('ppt/slides', target))
                if notes_path not in z.namelist(): errors.append(f'{slide["id"]}: notes XML missing')
                else:
                    notes = text(ET.fromstring(z.read(notes_path)))
                    optional = [str(slide['notes'][key]) for key in ['section','minutes','cue','interaction','delivery','advance','fallback','pronunciation'] if key in slide['notes']]
                    for field in [slide['notes']['purpose'], *slide['notes']['talk'], slide['notes']['transition'], *optional]:
                        if field not in notes: errors.append(f'{slide["id"]}: speaker notes do not contain {field!r}')
            slides.append({'id':slide['id'],'native_shapes':len(shapes),'native_tables':len(tables),'score_images':len(images)})
    return {'status':'PASS' if not errors else 'FAIL','slides':slides,'errors':errors}

if __name__ == '__main__':
    try:
        result=inspect(sys.argv[1]); print(json.dumps(result,ensure_ascii=False,indent=2)); sys.exit(0 if result['status']=='PASS' else 1)
    except Exception as exc:
        print(json.dumps({'status':'FAIL','error':str(exc)})); sys.exit(1)
