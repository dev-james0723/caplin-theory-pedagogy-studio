import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class SkillContractTests(unittest.TestCase):
    def test_skill_documents_persistent_learn_mode(self):
        text = (ROOT / 'SKILL.md').read_text(encoding='utf-8').casefold()
        for phrase in ['learn mode', 'learn this', 'persistent', 'do not save', 'pending_transcription', 'inline chat text']:
            self.assertIn(phrase, text)

    def test_skill_defines_feedback_authority_and_retrieval(self):
        text = (ROOT / 'SKILL.md').read_text(encoding='utf-8').casefold()
        self.assertIn('instructor feedback', text)
        self.assertIn('search_knowledge.py', text)
        self.assertIn('ingest_resource.py', text)

    def test_skill_documents_structured_intelligence_boundaries(self):
        text=(ROOT / 'SKILL.md').read_text(encoding='utf-8').casefold()
        for phrase in ['knowledge graph','personal error model','professor evidence model','two independent','revision history','intelligence.sqlite3']:
            self.assertIn(phrase,text)

    def test_evals_include_learning_cases(self):
        data = json.loads((ROOT / 'evals/evals.json').read_text(encoding='utf-8'))
        prompts = ' '.join(item['prompt'] for item in data['evals']).casefold()
        self.assertIn('learn this', prompts)
        self.assertIn('feedback', prompts)

if __name__ == '__main__':
    unittest.main()