import sys
from pathlib import Path as _P
sys.path.insert(0, str(_P(__file__).resolve().parents[1]))
import tempfile, unittest
from pathlib import Path
from scripts import intelligence_store as intel
from scripts import query_intelligence as query

class RetrievalTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.store=Path(self.tmp.name); self.conn=intel.open_store(self.store)
        self.piece=intel.get_or_create_piece(self.conn,'Mozart','Piano Sonata K. 545','I')
        self.passage=intel.create_passage(self.conn,self.piece,1,8,'printed')
        concept=intel.get_or_create_concept(self.conn,'sentence')
        intel.link_claim(self.conn,'Verified score shows presentation then continuation',passage_id=self.passage,authority='verified-score',verification='verified',concept_ids=[concept])
        intel.link_claim(self.conn,'Instructor discusses the sentence here',passage_id=self.passage,authority='instructor',verification='verified',concept_ids=[concept])
        intel.add_analysis(self.conn,self.passage,'sentence analysis',confidence=.9)
        self.conn.close()
    def tearDown(self): self.tmp.cleanup()

    def test_piece_measure_query_returns_linked_evidence(self):
        result=query.query_piece_passage(self.store,'Mozart','Piano Sonata K. 545','I',(3,5))
        self.assertEqual(self.passage,result['passages'][0]['id'])
        self.assertEqual({'verified-score','instructor'},{x['authority'] for x in result['claims']})
        self.assertEqual('sentence analysis',result['analyses'][0]['text'])

    def test_concept_reverse_lookup_returns_studied_example(self):
        examples=query.query_concept_examples(self.store,'sentence')
        self.assertEqual('Piano Sonata K. 545',examples[0]['work'])
        self.assertEqual(1,examples[0]['measure_start'])

if __name__=='__main__': unittest.main()