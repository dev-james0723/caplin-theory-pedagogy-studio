"""Recipient-specific local paths without private sources or model downloads."""

import importlib.util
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
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[1]


class RecipientRuntimePaths(unittest.TestCase):
    def test_asr_model_env_and_explicit_path_are_local_only(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            source = root / "synthetic.wav"
            model_dir = root / "pinned-model"
            explicit_model = root / "other-model"
            models = {"from-env": ([], model_dir), "explicit": (["--model", str(explicit_model)], explicit_model)}
            for name, (args, expected) in models.items():
                with self.subTest(case=name):
                    load = Mock(return_value=([0] * 16000, 16000))
                    model = Mock()
                    model.transcribe.return_value = ([], SimpleNamespace(language="en"))
                    model_loader = Mock(return_value=model)
                    fake_modules = {"librosa": SimpleNamespace(load=load),
                                    "faster_whisper": SimpleNamespace(WhisperModel=model_loader)}
                    with patch.dict(os.environ, {"CAPLIN_ASR_MODEL": str(model_dir)}), patch.dict(sys.modules, fake_modules):
                        spec = importlib.util.spec_from_file_location("recipient_transcribe", ROOT / "scripts" / "transcribe_lecture.py")
                        transcribe = importlib.util.module_from_spec(spec)
                        spec.loader.exec_module(transcribe)
                        output = root / name
                        with patch.object(sys, "argv", ["transcribe_lecture.py", str(source), "-o", str(output), *args]), redirect_stdout(io.StringIO()):
                            self.assertEqual(0, transcribe.main())
                        self.assertEqual("1", os.environ["HF_HUB_OFFLINE"])
                    model_loader.assert_called_once_with(str(expected), device="cpu", compute_type="int8", local_files_only=True)
                    self.assertEqual([], json.loads((output / "transcript.json").read_text()))

    @unittest.skipUnless(importlib.util.find_spec("numpy") and importlib.util.find_spec("music21"),
                         "repertoire symbolic runtime is unavailable")
    def test_repertoire_cli_uses_recipient_index(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            index = root / "recipient-index.json"
            index.write_text(json.dumps({"schema": 1, "entries": [{"id": "fixture", "path": "synthetic", "source": "synthetic", "composer": "Fixture", "title": "Test", "events": []}]}))
            notes = root / "notes.json"
            notes.write_text("[]")
            proc = subprocess.run([sys.executable, "-B", str(ROOT / "scripts" / "repertoire_fingerprint.py"),
                                   "search", "--notes", str(notes)],
                                  env=dict(os.environ, CAPLIN_REPERTOIRE_INDEX=str(index)),
                                  capture_output=True, text=True, check=True)
            result = json.loads(proc.stdout)
            self.assertEqual(1, result["catalogue_size"])
            self.assertEqual("fixture", result["candidates"][0]["id"])
            self.assertEqual("unresolved", result["status"])


if __name__ == "__main__":
    unittest.main()
