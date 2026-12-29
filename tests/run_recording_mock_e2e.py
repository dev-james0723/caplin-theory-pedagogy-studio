#!/usr/bin/env python3
"""Exercise the real Yale Lecture 10 WAV through CAPLIN with *only* mocked Gemini calls."""
from __future__ import annotations

import base64
import hashlib
import io
import json
import sys
import time
import wave
from pathlib import Path
from unittest.mock import patch
from urllib import error as urlerror

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
import audio_score_listener as listener
import lecture_audio_pipeline as pipeline

HISTORIC = (Path.home() / ".local/share/caplin-form-tutor/e2e-tests"
            / "2026-09-28-Wcjlm9Q29ec/regression-v3.2")
SOURCE = HISTORIC / "input/example1-0951.860-1019.620.wav"
OUTPUT = Path.home() / "Downloads/caplin-lecture-test/mock-gemini-2026-10-11"
FAKE_USAGE = {"promptTokenCount": 321, "candidatesTokenCount": 33,
              "totalTokenCount": 354}


def check(condition: bool, why: str) -> None:
    if not condition:
        raise AssertionError(why)


def simulated_error(status: int, retry_after: float = 0) -> urlerror.HTTPError:
    body = json.dumps({"error": {"code": status,
                       "status": "RESOURCE_EXHAUSTED" if status == 429
                       else "UNAVAILABLE", "message": "MOCK error"}}).encode()
    return urlerror.HTTPError("https://example.invalid", status, "SIMULATED",
                              {"Retry-After": str(retry_after)}, io.BytesIO(body))


class Response:
    def __enter__(self): return self
    def __exit__(self, exc_type, exc, tb): return False
    def read(self):
        data = {"candidates": [{"content": {"parts": [{"text": json.dumps({
            "candidates": [{"composer": "MOCK ONLY", "work": "Mock fixture work"}],
            "unresolved": "SIMULATED API RESPONSE; NOT A REAL AUDIO IDENTIFICATION"
        })}]}}], "usageMetadata": FAKE_USAGE}
        return json.dumps(data).encode()

def inspect_source() -> dict:
    check(SOURCE.is_file(), "Yale fixture WAV is missing")
    with wave.open(str(SOURCE)) as handle:
        seconds = handle.getnframes() / handle.getframerate()
        channels = handle.getnchannels()
        samplerate = handle.getframerate()
    check(26.0 < seconds < 29.0, "Unexpected recording duration")
    return {"path": str(SOURCE), "duration_seconds": round(seconds, 3),
            "channels": channels, "sample_rate": samplerate,
            "sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest()}


def scenario_success() -> tuple[dict, dict]:
    target = OUTPUT / "success-after-429"
    seen: list[dict] = []
    def fake_provider(request, timeout):
        payload = json.loads(request.data)
        inline = payload["contents"][0]["parts"][1]["inlineData"]
        audio = base64.b64decode(inline["data"], validate=True)
        check(audio.startswith(b"RIFF"), "Mock did not receive real WAV data")
        file_path = target / "manual-music-001" / "excerpt.wav"
        check(file_path.is_file(), "Real ffmpeg extracted excerpt missing")
        check(audio == file_path.read_bytes(), "Mock request differs from actual WAV")
        seen.append({"model": request.full_url.split("/models/")[-1].split(":")[0],
                     "audio_sha256": hashlib.sha256(audio).hexdigest(),
                     "audio_bytes": len(audio), "mime_type": inline["mimeType"]})
        if len(seen) == 1:
            raise simulated_error(429, retry_after=0.05)
        return Response()

    started = time.monotonic()
    with patch.object(listener, "_google_api_key", return_value="MOCK-ONLY"), patch.object(
        listener, "_google_api_key_source", return_value="mock"
    ), patch.object(listener.urlrequest, "urlopen", side_effect=fake_provider):
        manifest = pipeline.analyze(
            SOURCE, target, manual_music_ranges=[(0.0, 27.76)],
            allow_external_google=True, google_context_hint="Yale Lecture 10; MOCK TEST ONLY"
        )
    elapsed = round(time.monotonic() - started, 2)
    check(len(manifest["music_regions"]) == 1, "Missing music result")
    music = manifest["music_regions"][0]
    ident = music["piece_identification"]
    check(ident["available"], "Simulated recovery failed")
    check([x["http_status"] for x in ident["attempt_history"]] == [429, 200],
          "Incorrect 429 recovery history")
    check(ident["model"] == listener.DEFAULT_GOOGLE_AUDIO_MODEL,
          "Did not retry the same model")
    check(ident["usage_metadata"] == FAKE_USAGE, "Provider usage missing")
    check(not ident["score_verified"] and not ident["promotion_allowed"],
          "Mock response was incorrectly promoted to verified evidence")
    check(music["review_state"] == "requires_human_review",
          "Mock recording was incorrectly marked verified")
    check((target / "normalized-audio.wav").is_file(), "No real normalized audio")
    transcription = music["transcription"]
    check(transcription.get("available"), "Real Basic Pitch transcription unavailable")
    check(transcription.get("note_count", 0) > 0, "No real note hypotheses")
    check(Path(transcription["notes_json"]).is_file(), "Missing Basic Pitch note file")
    return manifest, {"pass": True, "elapsed_seconds": elapsed,
                      "requests": seen, "simulated_tokens": FAKE_USAGE,
                      "actual_basic_pitch_notes": transcription["note_count"],
                      "review_state": music["review_state"],
                      "manifest_path": str(target / "manifest.json")}


def scenario_cooldown(capabilities: dict) -> dict:
    """Two *real* excerpts; only the first is submitted to the mocked provider."""
    target = OUTPUT / "rate-limit-circuit-breaker"
    seen: list[dict] = []
    def fake_provider(request, timeout):
        inline = json.loads(request.data)["contents"][0]["parts"][1]["inlineData"]
        decoded = base64.b64decode(inline["data"])
        check(decoded.startswith(b"RIFF"), "Cooldown test did not receive real WAV")
        seen.append({"audio_bytes": len(decoded),
                     "audio_sha256": hashlib.sha256(decoded).hexdigest()})
        raise simulated_error(429, retry_after=120)

    with patch.object(pipeline, "doctor", return_value=capabilities), patch.object(
        pipeline, "_basic_pitch", return_value={"available": False,
                                               "reason": "skipped in breaker-only test"}
    ), patch.object(listener, "_google_api_key", return_value="MOCK-ONLY"), patch.object(
        listener.urlrequest, "urlopen", side_effect=fake_provider
    ):
        manifest = pipeline.analyze(
            SOURCE, target, manual_music_ranges=[(0.0, 12.0), (12.0, 27.76)],
            allow_external_google=True
        )
    regions = manifest["music_regions"]
    check(len(regions) == 2, "Missing second real excerpt")
    check(len(seen) == 1, "Circuit breaker sent repeated requests after HTTP 429")
    first = regions[0]["piece_identification"]
    second = regions[1]["piece_identification"]
    check(first["error_kind"] == "cooldown_required", "Missing rate limit reason")
    check(first["retry_after_seconds"] == 120, "Retry-After was ignored")
    check(first["usage_metadata"] is None, "False usage data on 429")
    check(not first["score_verified"], "Failed 429 promoted to score evidence")
    check(second["available"] is False
          and "skipped after earlier Gemini 429" in second["reason"],
          "Circuit breaker did not skip second region")
    check(all(x["review_state"] == "requires_human_review" for x in regions),
          "Blocked segments were incorrectly marked verified")
    check(all((target / x["region_id"] / "excerpt.wav").is_file() for x in regions),
          "Real audio extraction did not complete on both regions")
    return {"pass": True, "requests": seen,
            "retry_after_seconds": first["retry_after_seconds"],
            "second_region_skipped": True, "actual_excerpts": 2,
            "manifest_path": str(target / "manifest.json")}


def scenario_fallback() -> dict:
    """Same real excerpt, 429/503/200 chain across a bounded model allow-list."""
    excerpt = OUTPUT / "success-after-429/manual-music-001/excerpt.wav"
    seen_models: list[str] = []
    def fake_provider(request, timeout):
        seen_models.append(request.full_url.split("/models/")[-1].split(":")[0])
        audio = base64.b64decode(
            json.loads(request.data)["contents"][0]["parts"][1]["inlineData"]["data"])
        check(audio == excerpt.read_bytes(), "Fallback used a different audio excerpt")
        if len(seen_models) <= 2:
            raise simulated_error(429)
        if len(seen_models) <= 4:
            raise simulated_error(503)
        return Response()

    with patch.object(listener, "_google_api_key", return_value="MOCK-ONLY"), patch.object(
        listener.urlrequest, "urlopen", side_effect=fake_provider
    ):
        result = listener.identify_piece_google(excerpt, allow_external=True)
    history = [entry["http_status"] for entry in result["attempt_history"]]
    check(history == [429, 429, 503, 503, 200], "Unexpected bounded fallback history")
    check(result["fallback_used"], "Fallback was not recorded")
    check(len(seen_models) <= listener.GOOGLE_MAX_REQUEST_ATTEMPTS, "Exceeded API cap")
    check(not result["score_verified"] and not result["promotion_allowed"],
          "Mock fallback was incorrectly considered music verification")
    check(result["usage_metadata"] == FAKE_USAGE, "Mock token usage not surfaced")
    return {"pass": True, "http_statuses": history, "models": seen_models,
            "request_count": len(seen_models), "usage_is_simulated": True}


def main() -> int:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    summary: dict = {
        "mock_api_only": True, "real_google_calls": 0,
        "genuine_gemini_audio_analysis_verified": False,
        "test_source": "Yale Lecture 10 (historically archived real WAV)",
        "generated_usage_is_simulated": True,
        "test_output_root": str(OUTPUT),
        "cases": {},
    }
    import traceback
    try:
        summary["source"] = inspect_source()
        manifest, first = scenario_success()
        summary["cases"]["real_audio_mock_429_then_200"] = first
        summary["cases"]["real_audio_mock_429_circuit_breaker"] = scenario_cooldown(
            manifest["capabilities"]
        )
        summary["cases"]["real_audio_mock_bounded_model_fallback"] = scenario_fallback()
        summary["source_unmodified"] = (
            hashlib.sha256(SOURCE.read_bytes()).hexdigest()
            == summary["source"]["sha256"]
        )
        check(summary["source_unmodified"], "Historical lecture recording changed")
        summary["status"] = "PASS"
    except Exception as exc:
        summary["status"] = "FAIL"
        summary["error"] = str(exc)
        summary["traceback"] = traceback.format_exc()[-4000:]
    finally:
        (OUTPUT / "MOCK_E2E_RESULT.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8"
        )
    print(json.dumps(summary, ensure_ascii=False, indent=2), flush=True)
    return 0 if summary["status"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
