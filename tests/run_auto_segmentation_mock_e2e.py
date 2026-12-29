#!/usr/bin/env python3
"""Real auto segmentation + ffmpeg + Basic Pitch with simulated Gemini 429 recovery."""
import base64
import hashlib
import json
import time
from pathlib import Path
from unittest.mock import patch

from run_recording_mock_e2e import SOURCE, OUTPUT, simulated_error, Response, check
import audio_score_listener as listener
import lecture_audio_pipeline as pipeline

target = OUTPUT / "auto-segmentation-after-429"
calls = []

def provider(request, timeout):
    payload = json.loads(request.data)
    data = base64.b64decode(
        payload["contents"][0]["parts"][1]["inlineData"]["data"], validate=True)
    check(data.startswith(b"RIFF"), "No actual WAV in mock request")
    excerpt = target / "region-002/excerpt.wav"
    check(excerpt.is_file(), "Real segmented excerpt missing")
    check(data == excerpt.read_bytes(), "Mock API did not receive real extracted audio")
    calls.append({"model": request.full_url.split("/models/")[-1].split(":")[0],
                  "sha256": hashlib.sha256(data).hexdigest(),
                  "bytes": len(data)})
    if len(calls) == 1:
        raise simulated_error(429, retry_after=0.05)
    return Response()


def run():
    started = time.monotonic()
    with patch.object(listener, "_google_api_key", return_value="MOCK-ONLY"), patch.object(
        listener, "_google_api_key_source", return_value="mock"
    ), patch.object(listener.urlrequest, "urlopen", side_effect=provider):
        manifest = pipeline.analyze(SOURCE, target, allow_external_google=True)
    check(manifest["segmentation_mode"] == "automatic", "Segmentation was not automatic")
    regions = manifest["music_regions"]
    check(len(regions) == 1, "Expected one real automatically detected musical passage")
    music = regions[0]
    ident = music["piece_identification"]
    check(ident["available"], "Mock recovery did not complete")
    check([x["http_status"] for x in ident["attempt_history"]] == [429, 200],
          "No same-model 429 recovery")
    check(ident["usage_metadata"] is not None, "Mock token info not reported")
    check(not ident["score_verified"] and not ident["promotion_allowed"],
          "Mock content incorrectly verified")
    check(music["review_state"] == "requires_human_review",
          "Mock content incorrectly promoted to verified")
    notes = music["transcription"]
    check(notes["available"] and notes["note_count"] > 0,
          "Real Basic Pitch conversion did not produce notes")
    check(Path(notes["notes_json"]).is_file(), "Missing real note hypotheses")
    return {
        "status": "PASS", "mock_api_only": True, "real_google_calls": 0,
        "source": str(SOURCE), "automatic_regions_total":
            len(json.loads(Path(manifest["regions"]).read_text())),
        "automatic_music_region": [music["start_seconds"], music["end_seconds"]],
        "actual_note_hypotheses": notes["note_count"], "calls": calls,
        "mock_usage": ident["usage_metadata"], "recording_verified": False,
        "review_state": music["review_state"],
        "elapsed_seconds": round(time.monotonic() - started, 2),
        "manifest_path": str(target / "manifest.json"),
    }


if __name__ == "__main__":
    import traceback
    target.mkdir(parents=True, exist_ok=True)
    try:
        result = run()
    except Exception as exc:
        result = {"status": "FAIL", "error": str(exc),
                  "traceback": traceback.format_exc()[-4000:]}
    (target / "AUTO_SEGMENTATION_RESULT.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)
    raise SystemExit(0 if result["status"] == "PASS" else 2)
