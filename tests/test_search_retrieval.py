import tempfile
import unittest
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import learning_store
import search_knowledge

class RetrievalTests(unittest.TestCase):
    def test_course_kb_requires_recipient_opt_in(self):
        import os
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as td:
            kb=Path(td)/'kb'; kb.mkdir()
            (kb/'COURSE_OVERVIEW.md').write_text('# Course\nUnique private octave content.',encoding='utf-8')
            with patch.dict(os.environ,{},clear=True):
                self.assertIsNone(search_knowledge.default_kb_root())
                self.assertEqual(search_knowledge.kb_reference_files(),[])
                self.assertTrue(search_knowledge.kb_reference_files(kb))
            with patch.dict(os.environ,{'THEORY_PEDAGOGY_KB':str(kb)},clear=True):
                self.assertTrue(search_knowledge.kb_reference_files())

    def test_legacy_stores_are_only_selected_explicitly(self):
        import os
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as td:
            new=Path(td)/'studio'; legacy=Path(td)/'legacy'
            with patch.dict(os.environ,{'CAPLIN_PEDAGOGY_STUDIO_STORE':str(new)},clear=True):
                self.assertEqual(learning_store.default_all_store_roots(),[new])
            with patch.dict(os.environ,{'CAPLIN_PEDAGOGY_STUDIO_STORE':str(new),'CAPLIN_TUTOR_STORE':str(legacy)},clear=True):
                self.assertEqual(learning_store.default_all_store_roots(),[new,legacy])

    def test_legacy_kb_and_learned_store_are_searched_together(self):
        with tempfile.TemporaryDirectory() as td:
            base=Path(td); kb=base/'kb'; kb.mkdir(); store=base/'store'
            (kb/'COURSE_OVERVIEW.md').write_text('# Harmony\nThe course discusses figured bass.',encoding='utf-8')
            src=base/'lecture.txt'; src.write_text('The instructor demonstrates melodic harmonization using a score.',encoding='utf-8')
            learning_store.ingest_resource(src,'New Lecture','lecture-transcript','instructor',store_root=store)
            legacy=search_knowledge.rank('figured bass',store,kb)
            learned=search_knowledge.rank('melodic harmonization',store,kb)
            self.assertTrue(any('COURSE_OVERVIEW.md' in str(x.path) for x in legacy))
            self.assertTrue(any('New Lecture' in x.heading for x in learned))

    def test_passage_covering_all_query_terms_outranks_repetitive_single_term(self):
        # Regression 2026-11-18: an instructor transcript that only repeats "chord"
        # outranked learned notes containing every query term.
        with tempfile.TemporaryDirectory() as td:
            base=Path(td); kb=base/'kb'; (kb/'transcripts').mkdir(parents=True); store=base/'store'
            (kb/'transcripts'/'T9.txt').write_text('chord chord chord chord chord chord chord chord chord chord, according to the chord chart.',encoding='utf-8')
            src=base/'notes.md'; src.write_text('# Modulation\nMendelssohn uses a pivot chord modulation to reach the dominant key.',encoding='utf-8')
            learning_store.ingest_resource(src,'Modulation Notes','lecture-notes','student',store_root=store)
            top=search_knowledge.rank('pivot chord modulation Mendelssohn',store,kb)[0]
            self.assertIn('Modulation Notes',top.heading)

    def test_superseded_versions_are_flagged_and_ranked_after_latest(self):
        # Regression 2026-11-18: v1 (later corrected) was returned beside v2
        # with no indication that it had been superseded.
        with tempfile.TemporaryDirectory() as td:
            base=Path(td); kb=base/'kb'; kb.mkdir(); store=base/'store'
            src=base/'note.md'
            src.write_text('The Neapolitan sixth moves to V through a cadential six-four.',encoding='utf-8')
            learning_store.ingest_resource(src,'Neapolitan Note','lecture-notes','student',store_root=store)
            src.write_text('The Neapolitan sixth moves to V through a cadential six-four. Correction: here it moves directly to V.',encoding='utf-8')
            learning_store.ingest_resource(src,'Neapolitan Note','lecture-notes','student',store_root=store)
            ranked=search_knowledge.rank('Neapolitan sixth',store,kb)
            self.assertIn('v2',ranked[0].heading); self.assertNotIn('SUPERSEDED',ranked[0].heading)
            self.assertIn('SUPERSEDED by v2',ranked[1].heading)

    def test_records_ingested_on_another_mac_are_still_searchable(self):
        # Regression 2026-11-18: manifest rows from Kingston store absolute
        # machine-specific paths; cross-machine derived resources were skipped.
        import json
        with tempfile.TemporaryDirectory() as td:
            base=Path(td); kb=base/'kb'; kb.mkdir(); store=base/'store'
            src=base/'n.md'; src.write_text('Schubert dictation with chromatic sight-singing.',encoding='utf-8')
            learning_store.ingest_resource(src,'Moved Lecture','lecture-notes','student',store_root=store)
            manifest=store/'manifest.jsonl'; row=json.loads(manifest.read_text())
            row['derived_path']='/Users/someone-else/.local/share/theory-pedagogy-assistant/derived/'+Path(row['derived_path']).name
            manifest.write_text(json.dumps(row)+'\n',encoding='utf-8')
            self.assertTrue(any('Moved Lecture' in x.heading for x in search_knowledge.rank('Schubert dictation',store,kb)))

    def test_latin_terms_match_whole_words_only(self):
        with tempfile.TemporaryDirectory() as td:
            base=Path(td); kb=base/'kb'; kb.mkdir(); store=base/'store'
            (kb/'COURSE_OVERVIEW.md').write_text('# Notes\nAccording to the syllabus.',encoding='utf-8')
            self.assertEqual(search_knowledge.rank('cord',store,kb),[])

if __name__=='__main__':
    unittest.main()
