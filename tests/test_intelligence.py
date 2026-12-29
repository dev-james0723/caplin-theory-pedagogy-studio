import tempfile
import unittest
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import intelligence_store as intel
import learning_models
from link_evidence import record_transcript_score_link

class IntelligenceTests(unittest.TestCase):
    def test_transcript_score_mapping_status(self):
        with tempfile.TemporaryDirectory() as td:
            unresolved=record_transcript_score_link(td,'T100','Lecture','00:10:00','The teacher discusses sequence.',concepts=['sequence'],methods=['guided analysis'],composer='Beethoven',work='Op. 11',measure_start=17,measure_end=24,mapping_status='unresolved')
            self.assertIsNone(unresolved['passage_id'])
            probable=record_transcript_score_link(td,'T101','Lecture 2','00:12:00','The teacher points to the same sequence.',concepts=['sequence'],methods=['guided analysis'],composer='Beethoven',work='Op. 11',measure_start=17,measure_end=24,mapping_status='probable')
            self.assertIsNotNone(probable['passage_id'])
            conn=intel.open_store(td)
            methods=conn.execute('select count(*) from pedagogy_methods').fetchone()[0]
            concepts=conn.execute('select count(*) from concepts').fetchone()[0]
            self.assertEqual(1,methods); self.assertEqual(1,concepts)
            conn.close()

    def test_manifest_sync_does_not_delete_structured_links(self):
        with tempfile.TemporaryDirectory() as td:
            conn=intel.open_store(td)
            cid=intel.link_claim(conn,'durable instructor claim',source_id='T9',authority='instructor',locator='00:02')
            conn.close()
            result=intel.rebuild_index(td)
            self.assertEqual('non-destructive-sync',result['mode'])
            conn=intel.open_store(td)
            self.assertIsNotNone(conn.execute('select id from claims where id=?',(cid,)).fetchone())
            conn.close()

    def test_professor_pattern_requires_two_independent_examples(self):
        with tempfile.TemporaryDirectory() as td:
            conn=intel.open_store(td)
            intel.link_claim(conn,'guided discovery through questions',source_id='T1',authority='instructor',locator='00:01')
            self.assertEqual([],learning_models.derive_professor_patterns(conn,'guided discovery'))
            intel.link_claim(conn,'guided discovery through score comparison',source_id='T2',authority='instructor',locator='00:08')
            out=learning_models.derive_professor_patterns(conn,'guided discovery')
            self.assertEqual(1,len(out))
            self.assertEqual(2,out[0]['support_count'])
            conn.close()

if __name__=='__main__':
    unittest.main()
