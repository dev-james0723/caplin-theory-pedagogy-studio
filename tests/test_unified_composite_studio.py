import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import search_knowledge


class UnifiedCompositeStudioTests(unittest.TestCase):
    def test_frontmatter_and_both_lineages_present(self):
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("name: caplin-theory-pedagogy-studio", skill)
        self.assertIn('version: "1.1.1"', skill)
        self.assertIn("JAMES-SPOKEN-SCRIPT", skill)
        self.assertIn("JAMES-PPT-NO-CORNER-CHROME", skill)
        self.assertIn("MOCHI-WB-V3-20261129", skill)
        self.assertIn("R005", skill)
        self.assertIn("R006", skill)
        self.assertIn("BI′", skill)
        self.assertIn("self-proof.pdf", skill)

    def test_unified_search_finds_bundled_caplin_knowledge_maps(self):
        hits = search_knowledge.rank("continuation fragmentation", domain="caplin")
        self.assertTrue(len(hits) > 0)
        self.assertTrue(any("knowledge-pages-" in h.path.name for h in hits))

    def test_posix_shell_wrappers_parse_cleanly(self):
        for name in ("tpa", "ctps"):
            res = subprocess.run(["sh", "-n", str(ROOT / "scripts" / name)], capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, res.stderr)

    def test_artifact_lab_points_lecture_mapper_to_self(self):
        res = subprocess.run(
            [str(ROOT / "scripts/ctps"), "artifact_lab.py", "doctor"],
            capture_output=True,
            text=True,
        )
        data = json.loads(res.stdout)
        self.assertEqual(data["lecture_mapper"]["script"], str(ROOT / "scripts/lecture_audio_pipeline.py"))
        self.assertTrue(data["lecture_mapper"]["available"])


if __name__ == "__main__":
    unittest.main()
