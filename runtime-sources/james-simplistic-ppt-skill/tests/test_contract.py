#!/usr/bin/env python3
"""Behavioral rejection tests for the shared slide specification."""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
NODE=os.environ.get('JAMES_NODE','node')
EXAMPLE=ROOT/'examples/listening-example.spec.json'

class ContractTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='james-presentation-test-')
        self.work=Path(self.temp.name)
        self.spec=json.loads(EXAMPLE.read_text(encoding='utf-8'))
        for slide in self.spec['slides']:
            for obj in slide['objects']:
                if obj['type']=='score':
                    for key in ('musicxml','engraving'): obj[key]=str((EXAMPLE.parent/obj[key]).resolve())

    def tearDown(self): self.temp.cleanup()

    def reject(self, expected, existing=False):
        specfile=self.work/'spec.json'; specfile.write_text(json.dumps(self.spec),encoding='utf-8')
        target=self.work/'result'
        if existing:
            target.mkdir(); (target/'sentinel').write_text('untouched')
        proc=subprocess.run([NODE,str(ROOT/'scripts/render-dual.mjs'),'--spec',str(specfile),'--out',str(target)],capture_output=True,text=True,timeout=25)
        self.assertNotEqual(proc.returncode,0)
        self.assertIn(expected,proc.stderr)
        if existing: self.assertEqual((target/'sentinel').read_text(),'untouched')
        else: self.assertFalse(target.exists())

    def test_reveal_without_clean_score_is_rejected(self):
        self.spec['slides']=[self.spec['slides'][0],self.spec['slides'][2]]
        self.reject('show the clean score before')

    def test_score_hash_mismatch_is_rejected(self):
        self.spec['slides'][1]['objects'][1]['source_sha256']='0'*64
        self.reject('hash mismatch')

    def test_clean_score_cannot_be_covered(self):
        self.spec['slides'][1]['objects'].append({'id':'cover','type':'shape','geometry':'rect','box':[200,250,100,60],'fill':'accent'})
        self.reject('clean score overlaps')

    def test_clean_score_cannot_have_annotation_even_outside_its_box(self):
        self.spec['slides'][1]['objects'].append({'id':'answer','type':'text','style':'body','box':[100,570,800,30],'role':'score-annotation','score_ref':'score','meaning':'would reveal the answer early','text':'C'})
        self.reject('annotation needs a non-clean score')

    def test_musicxml_must_parse(self):
        xml=self.work/'broken.musicxml'; xml.write_text('<score-partwise>')
        digest=hashlib.sha256(xml.read_bytes()).hexdigest()
        for slide in self.spec['slides']:
            for obj in slide['objects']:
                if obj['type']=='score': obj.update(musicxml=str(xml),source_sha256=digest,engraving_source_sha256=digest)
        self.reject('MusicXML validation failed')

    def test_unsupported_content_is_not_silently_flattened(self):
        self.spec['slides'][0]['objects'].append({'id':'chart','type':'chart','box':[0,0,100,100]})
        self.reject('unsupported object type')

    def test_xml_unsafe_text_is_rejected(self):
        self.spec['slides'][0]['objects'][0]['text']='bad\u000btext'
        self.reject('XML-safe text required')

    def test_unmapped_animation_is_not_silently_dropped(self):
        self.spec['slides'][0]['transition']='morph'
        self.reject('supported transitions are none and fade')

    def test_unknown_effect_field_is_rejected(self):
        self.spec['slides'][0]['objects'][0]['animation']='fly-in'
        self.reject('unsupported field animation')

    def test_existing_output_is_not_overwritten(self): self.reject('Output already exists',existing=True)

if __name__=='__main__': unittest.main(verbosity=2)
