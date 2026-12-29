import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class AudioScoreListenerContractTests(unittest.TestCase):
    def test_skill_routes_lecture_music_as_first_class_evidence(self):
        text = (ROOT / "SKILL.md").read_text(encoding="utf-8").casefold()
        for phrase in [
            "lecture recordings: speech + musical evidence",
            "speech_over_music",
            "pending_music_analysis",
            "known-score alignment",
            "requires_human_review",
            "audio-derived note/alignment evidence",
            "four provenance layers",
        ]:
            self.assertIn(phrase, text)

    def test_reference_and_doctor_are_packaged(self):
        self.assertTrue((ROOT / "references" / "lecture-audio-score-listener.md").is_file())
        self.assertTrue((ROOT / "scripts" / "audio_score_listener.py").is_file())
        self.assertTrue((ROOT / "scripts" / "lecture_audio_pipeline.py").is_file())
        self.assertTrue((ROOT / "scripts" / "score_audio_align.py").is_file())

    def test_doctor_is_local_fail_closed_and_machine_readable(self):
        proc = subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts" / "audio_score_listener.py"),
                "--doctor",
                "--json",
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        report = json.loads(proc.stdout)
        self.assertIn("segmentation", report)
        self.assertIn("automatic_music_transcription", report)
        self.assertIn("piece_identification", report)
        google = report["piece_identification"]["google_semantic"]
        self.assertTrue(google["enabled_by_default"])
        self.assertTrue(google["external_transfer_required"])
        self.assertIn("configured", google)
        self.assertIn("alignment", report)
        self.assertIn("score_harmony_analyzer", report)
        self.assertTrue(report["policy"]["remote_upload_enabled"])
        self.assertFalse(report["policy"]["doctor_sends_audio"])
        self.assertFalse(report["policy"]["paid_provider_enabled"])
        self.assertFalse(report["policy"]["audio_reconstruction_is_verified_score"])

    def test_concrete_pipeline_defaults_to_google_with_local_override(self):
        pipeline = (ROOT / "scripts" / "lecture_audio_pipeline.py").read_text(
            encoding="utf-8"
        )
        self.assertIn("allow_external_google: bool = DEFAULT_GOOGLE_AUDIO_ENABLED", pipeline)
        self.assertIn("--local-only", pipeline)
        self.assertIn("_segment", pipeline)
        self.assertIn("_basic_pitch", pipeline)
        self.assertIn("_align_known_score", pipeline)
        self.assertIn("--known-score", pipeline)
        self.assertIn("--music-range", pipeline)

    def test_google_identifier_respects_local_only(self):
        proc = subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts" / "audio_score_listener.py"),
                "--identify-piece",
                "/tmp/caplin-never-upload.wav",
                "--local-only",
            ],
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 3)
        self.assertIn("local-only", proc.stderr)

    def test_reference_uses_piece_identity_before_amt(self):
        text = (
            ROOT / "references" / "lecture-audio-score-listener.md"
        ).read_text(encoding="utf-8").casefold()
        self.assertIn("piece identification", text)
        self.assertIn("before", text)
        self.assertIn("google", text)
        self.assertIn("sound search", text)
        self.assertIn("gemini", text)

    def test_release_version_is_3_6_0_rc3(self):
        text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn('version: "1.0.0"', text)
        self.assertIn("3.6.0-rc3", text)


if __name__ == "__main__":
    unittest.main()
