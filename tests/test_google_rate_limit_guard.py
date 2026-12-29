"""Mock-only regression tests for bounded Gemini 429 recovery."""
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from urllib import error as urlerror
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import audio_score_listener as listener
import lecture_audio_pipeline as pipeline


def http_error(code, headers=None, details=None):
    payload = {"error": {"details": details or []}}
    return urlerror.HTTPError("https://example.invalid", code, "mock", headers or {}, io.BytesIO(json.dumps(payload).encode()))

class OKResponse:
    def __enter__(self):
        return self
    def __exit__(self, exc_type, exc, tb):
        return False
    def read(self):
        return json.dumps({
            "candidates": [{"content": {"parts": [{"text": json.dumps({"candidates": [], "unresolved": "unknown"})}]}}],
            "usageMetadata": {"promptTokenCount": 44, "totalTokenCount": 52},
        }).encode()


class RateLimitTests(unittest.TestCase):
    def run_one(self, responses):
        with tempfile.NamedTemporaryFile(suffix=".wav") as wav:
            wav.write(b"RIFF" + b"0" * 64)
            wav.flush()
            with patch.object(listener, "_google_api_key", return_value="dummy"), patch.object(
                listener.urlrequest, "urlopen", side_effect=responses
            ) as send, patch.object(listener.time, "sleep") as sleep:
                try:
                    outcome = listener.identify_piece_google(Path(wav.name), allow_external=True)
                except listener.GoogleIdentificationError as exc:
                    outcome = exc
                for item in responses:
                    if isinstance(item, urlerror.HTTPError):
                        item.close()
                return outcome, send.call_count, sleep.call_args_list

    def test_retry_after_and_usage_success(self):
        result, calls, sleeps = self.run_one([
            http_error(429, {"Retry-After": "3"}), OKResponse()
        ])
        self.assertEqual(calls, 2)
        self.assertEqual(sleeps[0].args[0], 3.0)
        self.assertFalse(result["fallback_used"])
        self.assertEqual(result["usage_metadata"]["promptTokenCount"], 44)
        self.assertFalse(result["score_verified"])

    def test_long_retry_after_aborts(self):
        result, calls, sleeps = self.run_one([http_error(429, {"Retry-After": "120"})])
        self.assertEqual(calls, 1)
        self.assertFalse(sleeps)
        self.assertEqual(result.attempt_history[0]["reason"], "cooldown_required")
        self.assertEqual(result.attempt_history[0]["retry_after_seconds"], 120.)

    def test_google_retry_info_is_respected(self):
        info = [{"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": "40s"}]
        result, calls, sleeps = self.run_one([http_error(429, details=info)])
        self.assertEqual(calls, 1)
        self.assertFalse(sleeps)
        self.assertEqual(result.attempt_history[0]["retry_after_seconds"], 40.)

    def test_daily_quota_prevents_model_hopping(self):
        info = [{"@type": "type.googleapis.com/google.rpc.QuotaFailure",
                 "violations": [{"quotaId": "GenerateRequestsPerDayFreeTier"}]}]
        result, calls, sleeps = self.run_one([http_error(429, details=info)])
        self.assertEqual(calls, 1)
        self.assertFalse(sleeps)
        self.assertEqual(result.attempt_history[0]["reason"], "daily_quota_exhausted")
        self.assertFalse(result.attempt_history[0]["retryable"])

    def test_non_transient_400_not_retried(self):
        result, calls, sleeps = self.run_one([http_error(400)])
        self.assertEqual(calls, 1)
        self.assertFalse(sleeps)
        self.assertFalse(result.attempt_history[0]["retryable"])

    def test_failure_output_not_mistaken_for_audio_proof(self):
        error = listener.GoogleIdentificationError(
            "HTTP 429", [{"model": "gemini-3.8-flash", "http_status": 429,
                         "reason": "rate_limited", "retryable": True}]
        )
        result = pipeline._google_failure_payload(error)
        self.assertFalse(result["available"])
        self.assertFalse(result["score_verified"])
        self.assertIsNone(result["usage_metadata"])


class PipelineBreakerTests(unittest.TestCase):
    def test_second_music_region_is_skipped_after_rate_limit(self):
        regions = [
            {"region_id": f"region-{n:03d}", "kind": "music",
             "start_seconds": (n - 1) * 5.0, "end_seconds": n * 5.0,
             "detector": "manual_override"}
            for n in (1, 2)
        ]
        failure = listener.GoogleIdentificationError(
            "HTTP 429", [{"model": "gemini-3.8-flash", "http_status": 429,
                           "reason": "rate_limited", "retryable": True}]
        )
        caps = {"ffmpeg": {"path": "/bin/true"},
                "piece_identification": {"google_semantic": {"configured": True}}}
        with tempfile.TemporaryDirectory() as root:
            audio = Path(root) / "example.wav"
            audio.write_bytes(b"RIFF" + b"0" * 64)
            with patch.object(pipeline, "doctor", return_value=caps), patch.object(
                pipeline, "_normalize_audio"
            ), patch.object(
                pipeline, "_segment", return_value=regions
            ), patch.object(
                pipeline, "_extract_region"
            ), patch.object(
                pipeline, "_basic_pitch", return_value={"available": False}
            ), patch.object(
                pipeline, "identify_piece_google", side_effect=failure
            ) as identify:
                manifest = pipeline.analyze(
                    audio, Path(root) / "out", allow_external_google=True
                )
        self.assertEqual(identify.call_count, 1)
        self.assertEqual(len(manifest["music_regions"]), 2)
        second = manifest["music_regions"][1]["piece_identification"]
        self.assertFalse(second["available"])
        self.assertIn("skipped after earlier Gemini 429", second["reason"])


if __name__ == "__main__":
    unittest.main()
