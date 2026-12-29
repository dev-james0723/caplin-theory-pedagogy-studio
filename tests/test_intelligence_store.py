import sys
from pathlib import Path as _P
sys.path.insert(0, str(_P(__file__).resolve().parents[1]))
import json
import tempfile
import unittest
from pathlib import Path

from scripts import intelligence_store as intel

class IntelligenceStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.store = self.root / 'store'
        self.store.mkdir()

    def tearDown(self):
        import gc
        gc.collect()
        self.tmp.cleanup()

    def test_schema_version_and_required_tables(self):
        conn = intel.open_store(self.store)
        version = conn.execute('select version from schema_version').fetchone()[0]
        self.assertEqual(2, version)
        names = {r[0] for r in conn.execute("select name from sqlite_master where type='table'")}
        required = {'sources','pieces','passages','concepts','claims','claim_concepts','analyses','corrections','learning_patterns','learning_pattern_evidence','professor_patterns','professor_pattern_evidence'}
        self.assertTrue(required <= names)
        conn.close()

    def test_manifest_import_is_idempotent_and_does_not_guess_piece(self):
        manifest = self.store / 'manifest.jsonl'
        row = {'resource_id':'r1','title':'Beethoven maybe op2.pdf','version':1,'source_type':'score','authority':'course-material','status':'ready','sha256':'abc','source_path':'/tmp/x.pdf','archived_source':'/tmp/a.pdf','derived_path':'/tmp/a.md','ingested_at':'2026-09-23T00:00:00Z'}
        manifest.write_text(json.dumps(row)+'\n', encoding='utf-8')
        conn = intel.open_store(self.store)
        intel.import_manifest(conn, self.store)
        intel.import_manifest(conn, self.store)
        self.assertEqual(1, conn.execute('select count(*) from sources').fetchone()[0])
        self.assertEqual(0, conn.execute('select count(*) from pieces').fetchone()[0])
        conn.close()

    def test_rebuild_preserves_manifest(self):
        manifest = self.store / 'manifest.jsonl'
        manifest.write_text('{"resource_id":"r1","title":"Lecture","version":1,"status":"ready"}\n', encoding='utf-8')
        before = manifest.read_bytes()
        receipt = intel.rebuild_index(self.store)
        self.assertEqual(before, manifest.read_bytes())
        self.assertEqual(2, receipt['schema_version'])


    def test_piece_passage_concepts_and_overlap(self):
        conn=intel.open_store(self.store)
        p1=intel.get_or_create_piece(conn,'Beethoven','Piano Sonata Op. 2 No. 1','I')
        p2=intel.get_or_create_piece(conn,'Beethoven','Piano Sonata Op. 2 No. 1','I')
        self.assertEqual(p1,p2)
        a=intel.create_passage(conn,p1,1,8,'printed')
        b=intel.create_passage(conn,p1,1,8,'omr-local')
        self.assertNotEqual(a,b)
        hits=intel.find_passages(conn,p1,5,10,numbering='printed')
        self.assertEqual([a],[x['id'] for x in hits])
        cid=intel.get_or_create_concept(conn,'continuation')
        claim=intel.link_claim(conn,'fragmentation and acceleration',passage_id=a,authority='verified-score',verification='verified',confidence=.9,concept_ids=[cid])
        linked=conn.execute('select concept_id from claim_concepts where claim_id=?',(claim,)).fetchone()[0]
        self.assertEqual(cid,linked)
        conn.close()

    def test_incomplete_piece_identity_does_not_merge_with_canonical(self):
        conn=intel.open_store(self.store)
        canonical=intel.get_or_create_piece(conn,'Mozart','Piano Sonata K. 545','I')
        unresolved=intel.get_or_create_piece(conn,'Mozart','Unknown uploaded score',None)
        self.assertNotEqual(canonical,unresolved)
        conn.close()


    def test_analysis_revision_is_append_only_and_alternatives_survive(self):
        conn=intel.open_store(self.store)
        piece=intel.get_or_create_piece(conn,'Haydn','Quartet','I')
        passage=intel.create_passage(conn,piece,1,8)
        v1=intel.add_analysis(conn,passage,'period',confidence=.55,deciding_evidence='weak HC')
        v2=intel.add_analysis(conn,passage,'sentence',confidence=.85,supersedes_id=v1,deciding_evidence='fragmentation and PAC')
        alt=intel.add_analysis(conn,passage,'hybrid reading',confidence=.3,status='alternative',deciding_evidence='ambiguous BI return')
        history=intel.analysis_history(conn,passage)
        self.assertEqual({v1,v2,alt},{x['id'] for x in history})
        self.assertEqual('period',next(x['text'] for x in history if x['id']==v1))
        self.assertEqual(v1,next(x['supersedes_id'] for x in history if x['id']==v2))
        conn.close()

if __name__ == '__main__': unittest.main()