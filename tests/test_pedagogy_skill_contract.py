import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SKILL=(ROOT/'SKILL.md').read_text(encoding='utf-8')

class SkillContractTests(unittest.TestCase):
    def test_learn_mode_contract(self):
        for phrase in ['Continuous Learn mode','do not save','score-harmony-analyzer','verified or probable','Professor Evidence Model','Personal Error Model','scripts/search_knowledge.py']:
            self.assertIn(phrase,SKILL.replace('`',''), f'Missing Learn mode contract: {phrase}')
    def test_course_scope_preserved(self):
        self.assertIn('do not silently turn a discussion of pedagogy into a request to design a new syllabus',SKILL)
    def test_behavior_not_rewritten_by_materials(self):
        self.assertIn('must not silently rewrite this SKILL.md',SKILL)

    def test_music_artifact_lab_contract(self):
        for phrase in [
            'Music Artifact Lab',
            'Theory Example Generator',
            'Universal Score Reader',
            'Lecture Music Mapper',
            'scripts/artifact_lab.py',
            'known-score alignment',
            'never course evidence',
        ]:
            self.assertIn(phrase,SKILL)
        self.assertTrue((ROOT/'references'/'artifact-lab.md').is_file())
        self.assertTrue((ROOT/'scripts'/'artifact_lab.py').is_file())

if __name__=='__main__':
    unittest.main()
