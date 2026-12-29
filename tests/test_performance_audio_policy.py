import inspect
import json
import tempfile
import unittest
import wave
import sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import audio_score_listener as listener
import lecture_audio_pipeline as pipeline

class Response:
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def read(self):
        obs = {"start_seconds": 0.1, "end_seconds": 0.8, "dimension": "phrasing", "observation": "Synthetic example", "recommendation": "Practice", "uncertainty": "Mock"}
        return json.dumps({"candidates":[{"content":{"parts":[{"text":json.dumps({"candidates":[], "performance_observations":[obs, dict(obs, end_seconds=100), dict(obs, dimension="diagnosis")]})}]}}]}).encode()

class PerformancePolicy(unittest.TestCase):
    def test_defaults_and_local_only(self):
        self.assertFalse(inspect.signature(pipeline.analyze).parameters["allow_external_google"].default)
        with patch.object(listener, "_google_api_key") as key, patch.object(listener.urlrequest, "urlopen") as send:
            with self.assertRaises(ValueError): listener.identify_piece_google(Path("/no.wav"), allow_external=False)
            key.assert_not_called()
            send.assert_not_called()
    def test_timestamped_semantic_observations(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"test.wav"
            with wave.open(str(path),"wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000); w.writeframes(bytes(16000))
            with patch.object(listener,"_google_api_key",return_value="fake"), patch.object(listener.urlrequest,"urlopen",return_value=Response()):
                result=listener.identify_piece_google(path, allow_external=True)
            self.assertEqual(len(result["performance_observations"]),1)
            self.assertEqual(result["performance_observations"][0]["evidence_state"],"requires_human_review")
            self.assertFalse(result["score_verified"])
    def test_no_credential_and_local_only_do_not_send(self):
        region={"kind":"music","region_id":"region-001","start_seconds":0.0,"end_seconds":1.0,"detector":"manual_override"}
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"test.wav"; path.touch()
            for enabled, configured, expected in [(True,False,"not_configured"),(False,True,"local_only")]:
                caps={"ffmpeg":{"path":"/bin/true"},"piece_identification":{"google_semantic":{"configured":configured}}}
                with patch.object(pipeline,"doctor",return_value=caps) as doctor, patch.object(pipeline,"_normalize_audio"), patch.object(pipeline,"_segment",return_value=[region]), patch.object(pipeline,"_extract_region"), patch.object(pipeline,"_basic_pitch",return_value={}), patch.object(pipeline,"identify_piece_google") as call:
                    m=pipeline.analyze(path,Path(d)/expected,allow_external_google=enabled)
                    self.assertEqual(doctor.call_args.kwargs["probe_google"], enabled)
                    call.assert_not_called()
                    self.assertFalse(m["policy"]["google_external_transfer_used"])
                    self.assertEqual(m["policy"]["google_audio_status"],expected)
