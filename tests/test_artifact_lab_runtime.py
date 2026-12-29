"""Bounded installed-adapter checks: stdlib, synthetic inputs, no media engines."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "artifact_lab.py"
SPEC = importlib.util.spec_from_file_location("installed_artifact_adapter", SCRIPT)
adapter = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(adapter)


class ArtifactLabRuntimeTests(unittest.TestCase):
    def test_generate_and_read_exact_musicxml(self):
        """Persisted receipts and symbolic notes, not just in-memory generation."""
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            for concept, count in [
                ("tonicization vs modulation", 2),
                ("cadence vs dominant arrival", 2),
                ("triad inversions", 3),
            ]:
                with self.subTest(concept=concept):
                    output = base / concept.replace(" ", "-")
                    generated = adapter.generate_example(concept, output, render=False)
                    manifest = json.loads((output / "manifest.json").read_text())
                    self.assertEqual(generated["manifest"], manifest)
                    self.assertEqual("assistant_generated_pedagogical_material", manifest["authority"])
                    self.assertIs(manifest["course_evidence"], False)
                    self.assertEqual(count, len(manifest["variants"]))
                    self.assertIn("review", manifest["status"])
                    for variant in manifest["variants"]:
                        musicxml = Path(variant["musicxml"])
                        self.assertEqual("score-partwise", ET.fromstring(musicxml.read_bytes()).tag)
                        read_dir = output / ("read-" + variant["variant_id"])
                        source_id = "synthetic:" + variant["variant_id"]
                        read = adapter.read_score(musicxml, read_dir, source_id=source_id)
                        persisted = json.loads((read_dir / "theory-pedagogy-score-read.json").read_text())
                        self.assertEqual(read, persisted)
                        self.assertEqual("symbolic_observations_available", read["state"])
                        observed = read["observations"]
                        self.assertEqual(hashlib.sha256(musicxml.read_bytes()).hexdigest(), observed["source_sha256"])
                        self.assertGreater(observed["event_count"], 0)
                        self.assertTrue(all(item["source_id"] == source_id for item in observed["events"]))
                        self.assertEqual("review_required", observed["formal_analysis"]["state"])
                        if concept == "triad inversions":
                            expected = {"root-position": "C3", "first-inversion": "E3", "second-inversion": "G3"}
                            bass = next(item for item in observed["events"] if item["event_id"] == "LH:1:n1")
                            self.assertEqual(expected[variant["variant_id"]], bass["written_pitch"])

    def test_doctor_uses_pinned_merged_runtime(self):
        env = os.environ.copy()
        env.pop("TUTOR_FRAMEWORK_ROOT", None)
        proc = subprocess.run([sys.executable, "-B", str(SCRIPT), "doctor"], env=env, capture_output=True, text=True, timeout=10)
        self.assertEqual(0, proc.returncode, proc.stderr)
        payload = json.loads(proc.stdout)
        config = json.loads((ROOT / "runtime.json").read_text())
        self.assertEqual("ready", payload["status"])
        self.assertEqual(config["framework_commit"], payload["framework"]["commit"])
        self.assertIs(payload["framework"]["pin_matches"], True)
        self.assertIs(payload["framework"]["source_dirty"], False)
        self.assertFalse((Path(config["framework_root"]) / "src/tutor_framework/domains/music/theory_pedagogy/cli.py").exists())

    def test_missing_runtime_fails_closed(self):
        with tempfile.TemporaryDirectory() as td:
            env = dict(os.environ, TUTOR_FRAMEWORK_ROOT=str(Path(td) / "missing"))
            for arguments in [["doctor"], ["generate-example", "triad inversions", "-o", str(Path(td) / "result")]]:
                with self.subTest(command=arguments[0]):
                    proc = subprocess.run([sys.executable, "-B", str(SCRIPT), *arguments], env=env, capture_output=True, text=True, timeout=10)
                    self.assertEqual(2, proc.returncode)
                    json.loads(proc.stdout if arguments[0] == "doctor" else proc.stderr)
                    self.assertNotIn("Traceback", proc.stderr)
            self.assertFalse((Path(td) / "result").exists())

    def test_successful_unverified_omr_keeps_review_gate(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            source = base / "synthetic.pdf"
            source.write_bytes(b"synthetic routing test; not a real score")
            output = base / "read"
            def fake_score_process(command, **kwargs):
                output.mkdir()
                (output / "manifest.json").write_text(json.dumps({"status": "completed", "omr_verified": False}))
                return subprocess.CompletedProcess(command, 0, "", "")
            with patch.object(adapter, "_run", side_effect=fake_score_process):
                result = adapter.read_score(source, output, source_id="synthetic:omr")
            self.assertIs(result["review_required"], True)
            self.assertEqual("processed_review_required", result["state"])
            self.assertIs(result["policy"]["omr_is_ground_truth"], False)

    def test_failed_lecture_cannot_promote_partial_manifest(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            source = base / "synthetic.wav"
            source.write_bytes(b"synthetic routing test; not real audio")
            output = base / "map"
            def fake_failed_process(command, **kwargs):
                runtime = output / "runtime"
                runtime.mkdir()
                (runtime / "manifest.json").write_text(json.dumps({"mappings": [{"status": "verified"}]}))
                self.assertNotIn("--allow-external-google", command)
                return subprocess.CompletedProcess(command, 1, "", "synthetic failure")
            with patch.object(adapter, "_run", side_effect=fake_failed_process), patch.object(adapter, "map_caplin_manifest") as mapper:
                result = adapter.map_lecture(source, output)
            mapper.assert_not_called()
            self.assertEqual("validation_unavailable", result["state"])
            self.assertIs(result["review_required"], True)
            self.assertTrue(result["manifest_present"])

    def test_output_refusal_preserves_existing_package(self):
        with tempfile.TemporaryDirectory() as td:
            output = Path(td) / "existing"
            adapter.generate_example("triad inversions", output, render=False)
            before = (output / "manifest.json").read_bytes()
            with self.assertRaisesRegex(ValueError, "overwrite"):
                adapter.generate_example("triad inversions", output, render=False)
            self.assertEqual(before, (output / "manifest.json").read_bytes())


if __name__ == "__main__":
    unittest.main()
