import sys
from pathlib import Path as _P
sys.path.insert(0, str(_P(__file__).resolve().parents[1]))
import tempfile, unittest
from pathlib import Path
from scripts import intelligence_store as intel
from scripts import learning_models as models

class LearningModelsTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.store=Path(self.tmp.name); self.conn=intel.open_store(self.store)
        self.piece=intel.get_or_create_piece(self.conn,'Beethoven','Sonata','I'); self.passage=intel.create_passage(self.conn,self.piece,1,8)
    def tearDown(self): self.conn.close(); self.tmp.cleanup()
    def claim(self,text,authority='student',stance='support'):
        return intel.link_claim(self.conn,text,passage_id=self.passage,authority=authority,verification='verified',stance=stance)

    def test_learning_pattern_requires_two_independent_corrections(self):
        s1=self.claim('V-I means cadence'); t1=self.claim('check cadential syntax','instructor')
        models.record_correction(self.conn,s1,t1,'surface-v-i')
        self.assertEqual([],models.derive_learning_patterns(self.conn))
        s2=self.claim('another V-I assumption'); t2=self.claim('context matters','instructor')
        models.record_correction(self.conn,s2,t2,'surface-v-i')
        pats=models.derive_learning_patterns(self.conn)
        self.assertEqual(1,len(pats)); self.assertEqual(2,pats[0]['occurrence_count'])
        self.assertIn('prior exercises',pats[0]['wording'].lower())

    def test_duplicate_correction_does_not_inflate_pattern(self):
        s=self.claim('guess'); t=self.claim('fix','instructor')
        a=models.record_correction(self.conn,s,t,'cadence-context'); b=models.record_correction(self.conn,s,t,'cadence-context')
        self.assertEqual(a,b); self.assertEqual([],models.derive_learning_patterns(self.conn))

    def test_professor_pattern_needs_two_instructor_claims_and_keeps_counterexample(self):
        c1=self.claim('Professor emphasizes cadence context','instructor')
        self.assertEqual([],models.derive_professor_patterns(self.conn,'cadence-context'))
        self.claim('AI says cadence context','ai-synthesis')
        self.assertEqual([],models.derive_professor_patterns(self.conn,'cadence-context'))
        c2=self.claim('Professor again emphasizes cadence context','instructor')
        counter=self.claim('Professor accepts an exceptional reading','instructor','counterexample')
        pats=models.derive_professor_patterns(self.conn,'cadence-context')
        self.assertEqual(1,len(pats)); ev=models.professor_evidence(self.conn,pats[0]['id'])
        self.assertEqual({c1,c2},set(ev['support_claim_ids'])); self.assertIn(counter,ev['counterexample_claim_ids'])

if __name__=='__main__': unittest.main()