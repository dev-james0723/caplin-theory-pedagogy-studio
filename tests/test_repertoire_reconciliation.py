import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import lecture_audio_pipeline as p
class RepertoireReconciliationTests(unittest.TestCase):
    def compare(self, reference, composer, title):
        f={"status":"probable","selected":{"composer":"Frédéric Chopin","title":reference}}
        return p._identity_reconciliation(f,{"candidates":[{"composer":composer,"work":title}]})
    def test_translated_unique_catalogue(self):
        self.assertEqual(self.compare("Valse en la mineur, B. 150","Chopin","Waltz in A minor, B.150")["semantic_comparison"],"semantic_consistent")
    def test_wrong_composer(self):
        self.assertEqual(self.compare("Valse en la mineur, B. 150","Liszt","Consolation No.3")["semantic_comparison"],"semantic_conflict")
    def test_distinct_opus_subnumbers(self):
        self.assertNotEqual(self.compare("Nocturne Op. 9 No. 1","Chopin","Nocturne Op.9 No.2")["semantic_comparison"],"semantic_consistent")
    def test_empty_candidate_title(self):
        self.assertNotEqual(self.compare("Nocturne Op. 9 No. 1","Chopin","")["semantic_comparison"],"semantic_consistent")
    def test_unresolved_local_stays_unresolved(self):
        r=p._identity_reconciliation({"status":"unresolved"},{"candidates":[{"composer":"Chopin","work":"Waltz"}]})
        self.assertEqual(r["status"],"unresolved")
        self.assertFalse(r["score_verified"])
if __name__=="__main__":unittest.main()
