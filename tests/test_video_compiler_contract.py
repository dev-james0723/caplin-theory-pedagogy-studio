import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SKILL=(ROOT/"SKILL.md").read_text()
WF=(ROOT/"references/teaching-video-workflow.md").read_text()

class VideoCompilerContract(unittest.TestCase):
    def test_skill_routes_video_production_to_authoritative_compiler(self):
        self.assertIn("/Users/ouxianxing/Projects/tutor-framework",SKILL)
        self.assertIn("tutor_framework.domains.music.lesson",SKILL)
        self.assertIn("Do not create a second Caplin Tutor",SKILL)
    def test_workflow_requires_fail_closed_compiler_gates(self):
        for phrase in ("validation_unavailable","content-addressed","48 kHz","protected listening","Context Card","transfer"):
            self.assertIn(phrase,WF)
    def test_skill_keeps_whiteboard_and_mochi(self):
        self.assertIn("whiteboard-video",SKILL);self.assertIn("Mochi",SKILL)
    def test_version_is_3_4_1(self):
        self.assertIn('version: "1.0.0"',SKILL)
        self.assertIn("3.4.1",SKILL)

if __name__=="__main__":unittest.main()
