"""The pinned segmenter must never download models during lecture analysis."""
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch, Mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import lecture_audio_pipeline as pipeline
from audio_score_listener import SEGMENTER_MODEL_NAME, doctor


class LocalSegmenterModelTests(unittest.TestCase):
    def test_basic_pitch_zero_exit_without_csv_is_failure_with_diagnostics(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            executable = root / "transcription/.venv/bin/basic-pitch"
            executable.parent.mkdir(parents=True)
            executable.touch()
            region = root / "result"
            region.mkdir()
            process = subprocess.CompletedProcess([], 0, "model compilation failed", "compiler error")
            with patch.object(pipeline, "_run", return_value=process):
                result = pipeline._basic_pitch(root / "recording.wav", region, 0, root)
            self.assertFalse(result["available"])
            self.assertEqual(0, result["process_returncode"])
            self.assertIn("compilation failed", result["stdout_tail"])
            self.assertIn("compiler error", result["stderr_tail"])

    def test_missing_model_stops_before_inference(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            executable = root / "segmenter/.venv/bin/python"
            executable.parent.mkdir(parents=True)
            executable.touch()
            with patch.dict(os.environ, {"CAPLIN_SEGMENTER_MODEL": str(root / "missing.hdf5")}), \
                    patch.object(pipeline, "_run") as run:
                with self.assertRaisesRegex(RuntimeError, "offline model missing"):
                    pipeline._segment(root / "recording.wav", root)
                run.assert_not_called()

    def test_readiness_includes_local_model_presence(self):
        with tempfile.TemporaryDirectory() as td:
            model = Path(td) / "local.hdf5"
            with patch.dict(os.environ, {"CAPLIN_SEGMENTER_MODEL": str(model)}), \
                    patch("audio_score_listener._probe_module", return_value={"available": True}):
                absent = doctor()
                self.assertFalse(absent["ready"]["segment_speech_music"])
                self.assertFalse(absent["segmentation"]["offline_model_available"])
                model.write_bytes(b"model fixture")
                present = doctor()
                self.assertTrue(present["ready"]["segment_speech_music"])
                self.assertEqual(str(model.resolve()), present["segmentation"]["offline_model_path"])

    def test_child_resolver_binds_only_expected_local_model(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            executable = root / "segmenter/.venv/bin/python"
            executable.parent.mkdir(parents=True)
            executable.touch()
            model = root / "recipient-model.hdf5"
            model.write_bytes(b"verified fixture")
            downloader = Mock(side_effect=AssertionError("model download is forbidden"))
            fake = SimpleNamespace(get_file=downloader)
            class FakeSegmenter:
                def __init__(self, detect_gender):
                    assert detect_gender is False
                    assert fake.get_file(SEGMENTER_MODEL_NAME, "remote URL") == str(model.resolve())
                    with self_test.assertRaisesRegex(RuntimeError, "unexpected model requested"):
                        fake.get_file("unexpected", "remote URL")
                def __call__(self, path):
                    assert path == str(root / "recording.wav")
                    return [("speech", 0, 1), ("music", 1, 2)]
            self_test = self
            fake.Segmenter = FakeSegmenter
            def run(command, **kwargs):
                output = io.StringIO()
                with patch.dict(sys.modules, {"inaSpeechSegmenter": SimpleNamespace(segmenter=fake)}), \
                        patch.object(sys, "argv", command[2:]), redirect_stdout(output):
                    exec(command[2], {})
                return subprocess.CompletedProcess(command, 0, output.getvalue(), "")
            with patch.dict(os.environ, {"CAPLIN_SEGMENTER_MODEL": str(model)}), \
                    patch.object(pipeline, "_run", side_effect=run):
                regions = pipeline._segment(root / "recording.wav", root)
            self.assertEqual(["speech", "music"], [r["kind"] for r in regions])
            downloader.assert_not_called()


if __name__ == "__main__":
    unittest.main()
