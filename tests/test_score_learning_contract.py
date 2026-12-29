import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class ScoreLearningContractTests(unittest.TestCase):
    def setUp(self):
        self.text = (ROOT / 'SKILL.md').read_text(encoding='utf-8').casefold()

    def test_score_upload_routes_through_score_harmony_analyzer_before_learning(self):
        self.assertIn('score-harmony-analyzer', self.text)
        self.assertIn('score dossier', self.text)
        self.assertIn('verified score-derived', self.text)

    def test_score_and_transcript_are_linked_by_piece_and_measures(self):
        for phrase in ['lecture transcript', 'composer', 'movement', 'measure range', 'reconcile']:
            self.assertIn(phrase, self.text)

    def test_uncertain_omr_is_not_promoted_to_fact(self):
        self.assertIn('unverified', self.text)
        self.assertIn('omr status', self.text)
        self.assertIn('do not ingest uncertain notation as verified fact', self.text)

if __name__ == '__main__':
    unittest.main()