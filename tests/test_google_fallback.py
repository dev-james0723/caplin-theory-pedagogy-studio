import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib import error as urlerror

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "scripts" / "audio_score_listener.py"

spec = importlib.util.spec_from_file_location("audio_score_listener_test_module", MODULE_PATH)
listener = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(listener)


class _FakeResponse:
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def read(self):
        payload = {
            "candidates": [
                {
                    "content": {
                        "parts": [
                            {
                                "text": json.dumps(
                                    {
                                        "candidates": [],
                                        "unresolved": "insufficient distinctive material",
                                    }
                                )
                            }
                        ]
                    }
                }
            ]
        }
        return json.dumps(payload).encode("utf-8")


class GoogleFallbackTests(unittest.TestCase):
    def test_http_429_uses_bounded_fallback_model_and_keeps_semantic_unpromoted(self):
        with tempfile.NamedTemporaryFile(suffix=".wav") as handle:
            handle.write(b"RIFF" + b"0" * 64)
            handle.flush()
            rate_limited = urlerror.HTTPError(
                "https://example.invalid", 429, "rate limited", None, None
            )
            candidate_payload = {
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {
                                    "text": json.dumps(
                                        {
                                            "candidates": [
                                                {
                                                    "composer": "Test Composer",
                                                    "work": "Test Work",
                                                    "movement": "I",
                                                }
                                            ],
                                            "unresolved": "",
                                        }
                                    )
                                }
                            ]
                        }
                    }
                ]
            }

            class CandidateResponse:
                def __enter__(self):
                    return self

                def __exit__(self, exc_type, exc, tb):
                    return False

                def read(self):
                    return json.dumps(candidate_payload).encode("utf-8")

            with patch.object(listener, "_google_api_key", return_value="dummy"), patch.object(
                listener.urlrequest,
                "urlopen",
                side_effect=[rate_limited, rate_limited, CandidateResponse()],
            ), patch.object(listener.time, "sleep") as sleep_mock:
                result = listener.identify_piece_google(
                    Path(handle.name),
                    allow_external=True,
                    model="gemini-3.8-flash",
                )
            sleep_mock.assert_called_once()
            rate_limited.close()

        self.assertTrue(result["fallback_used"])
        self.assertEqual(result["model"], listener.GOOGLE_FALLBACK_AUDIO_MODELS[0])
        self.assertEqual(result["evidence_state"], "requires_human_review")
        self.assertFalse(result["corroborated"])
        self.assertFalse(result["promotion_allowed"])
        self.assertEqual(result["attempt_history"][0]["http_status"], 429)

    def test_exhausted_transient_models_preserves_attempt_history(self):
        with tempfile.NamedTemporaryFile(suffix=".wav") as handle:
            handle.write(b"RIFF" + b"0" * 64)
            handle.flush()
            failures = [
                urlerror.HTTPError(
                    "https://example.invalid", 503, "high demand", None, None
                )
                for _ in range(listener.GOOGLE_MAX_REQUEST_ATTEMPTS)
            ]
            with patch.object(listener, "_google_api_key", return_value="dummy"), patch.object(
                listener.urlrequest,
                "urlopen",
                side_effect=failures,
            ), patch.object(listener.time, "sleep"):
                with self.assertRaises(listener.GoogleIdentificationError) as caught:
                    listener.identify_piece_google(
                        Path(handle.name),
                        allow_external=True,
                        model="gemini-3.8-flash",
                    )

        for failure in failures:
            failure.close()
        history = caught.exception.attempt_history
        self.assertEqual(len(history), listener.GOOGLE_MAX_REQUEST_ATTEMPTS)
        self.assertTrue(all(item["http_status"] == 503 for item in history))

    def test_context_hint_is_sent_as_prior_not_verification(self):
        seen_prompt = []

        def fake_urlopen(request, timeout):
            payload = json.loads(request.data.decode("utf-8"))
            seen_prompt.append(payload["contents"][0]["parts"][0]["text"])
            return _FakeResponse()

        with tempfile.NamedTemporaryFile(suffix=".wav") as handle:
            handle.write(b"RIFF" + b"0" * 64)
            handle.flush()
            with patch.object(listener, "_google_api_key", return_value="dummy"), patch.object(
                listener.urlrequest,
                "urlopen",
                side_effect=fake_urlopen,
            ):
                result = listener.identify_piece_google(
                    Path(handle.name),
                    allow_external=True,
                    model="gemini-3.8-flash",
                    context_hint="Official lecture credits include Mozart K.504, K.525, and K.551.",
                )

        self.assertIn("Official lecture credits include Mozart", seen_prompt[0])
        self.assertIn("prior context, not proof", seen_prompt[0])
        self.assertFalse(result["promotion_allowed"])
        self.assertTrue(result["context_hint_used"])

    def test_http_503_uses_bounded_fallback_model(self):
        with tempfile.NamedTemporaryFile(suffix=".wav") as handle:
            handle.write(b"RIFF" + b"0" * 64)
            handle.flush()
            overload = urlerror.HTTPError(
                "https://example.invalid", 503, "high demand", None, None
            )
            with patch.object(listener, "_google_api_key", return_value="dummy"), patch.object(
                listener.urlrequest,
                "urlopen",
                side_effect=[overload, overload, _FakeResponse()],
            ), patch.object(listener.time, "sleep"):
                result = listener.identify_piece_google(
                    Path(handle.name),
                    allow_external=True,
                    model="gemini-3.8-flash",
                )
            overload.close()
        self.assertEqual(result["requested_model"], "gemini-3.8-flash")
        self.assertEqual(result["model"], listener.GOOGLE_FALLBACK_AUDIO_MODELS[0])
        self.assertTrue(result["fallback_used"])
        self.assertEqual(result["evidence_state"], "requires_human_review")


    def test_known_score_alignment_can_corroborate_single_gemini_candidate(self):
        identification = {
            "available": True,
            "candidates": [
                {
                    "composer": "Wolfgang Amadeus Mozart",
                    "work": "Symphony No. 41 in C major, K. 551",
                    "movement": "I",
                }
            ],
            "corroborated": False,
            "promotion_allowed": False,
            "evidence_state": "requires_human_review",
        }
        alignment = {
            "available": True,
            "promotion_allowed": True,
            "heuristic_similarity": 0.81,
            "score_metadata": {
                "composer": "W. A. Mozart",
                "title": "Symphony No. 41 K. 551",
                "movement_name": "Allegro vivace",
            },
        }
        result = listener.corroborate_piece_identification(
            identification,
            alignment,
        )
        self.assertTrue(result["corroborated"])
        self.assertTrue(result["promotion_allowed"])
        self.assertEqual(result["evidence_state"], "probable")
        self.assertEqual(
            result["corroboration"]["method"],
            "gemini_candidate_plus_known_score_alignment",
        )

    def test_score_metadata_conflict_never_promotes_gemini_candidate(self):
        identification = {
            "available": True,
            "candidates": [
                {
                    "composer": "Ludwig van Beethoven",
                    "work": "Symphony No. 5, Op. 67",
                }
            ],
            "corroborated": False,
            "promotion_allowed": False,
            "evidence_state": "requires_human_review",
        }
        alignment = {
            "available": True,
            "promotion_allowed": True,
            "heuristic_similarity": 0.83,
            "score_metadata": {
                "composer": "Wolfgang Amadeus Mozart",
                "title": "Symphony No. 41 K. 551",
            },
        }
        result = listener.corroborate_piece_identification(
            identification,
            alignment,
        )
        self.assertFalse(result["corroborated"])
        self.assertFalse(result["promotion_allowed"])
        self.assertEqual(result["evidence_state"], "conflict_requires_review")

    def test_weak_alignment_does_not_promote_matching_metadata(self):
        identification = {
            "available": True,
            "candidates": [
                {
                    "composer": "Wolfgang Amadeus Mozart",
                    "work": "Symphony No. 41 K. 551",
                }
            ],
            "corroborated": False,
            "promotion_allowed": False,
            "evidence_state": "requires_human_review",
        }
        alignment = {
            "available": True,
            "promotion_allowed": True,
            "heuristic_similarity": 0.70,
            "score_metadata": {
                "composer": "W. A. Mozart",
                "title": "Symphony No. 41 K. 551",
            },
        }
        result = listener.corroborate_piece_identification(
            identification,
            alignment,
        )
        self.assertFalse(result["promotion_allowed"])
        self.assertEqual(result["evidence_state"], "requires_human_review")


if __name__ == "__main__":
    unittest.main()
