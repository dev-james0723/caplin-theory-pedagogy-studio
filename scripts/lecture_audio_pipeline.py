#!/usr/bin/env python3
"""Concrete local lecture-audio pipeline for CAPLIN.

Pipeline:
input -> ffmpeg normalization -> music segmentation -> Basic Pitch -> local
repertoire fingerprint -> Gemini audio review -> evidence reconciliation. Outputs are reviewable evidence files; no result is promoted to a
verified score automatically.
"""

from __future__ import annotations

import argparse
import csv
import json
import unicodedata
from pathlib import Path
import shutil
import subprocess
import sys

from audio_score_listener import (
    DEFAULT_GOOGLE_AUDIO_MODEL,
    DEFAULT_GOOGLE_AUDIO_ENABLED,
    DEFAULT_RUNTIME_ROOT,
    GoogleIdentificationError,
    corroborate_piece_identification,
    doctor,
    identify_piece_google,
    local_segmenter_model_path,
    SEGMENTER_MODEL_NAME,
)


def _run(command: list[str], *, timeout: int = 180) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        check=False,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def _parse_range(value: str) -> tuple[float, float]:
    try:
        left, right = value.split(":", 1)
        start, end = float(left), float(right)
    except (ValueError, TypeError) as exc:
        raise argparse.ArgumentTypeError("music range must be START:END seconds") from exc
    if start < 0 or end <= start:
        raise argparse.ArgumentTypeError("music range requires 0 <= START < END")
    return start, end


def _normalize_audio(input_path: Path, output_path: Path, ffmpeg: str) -> None:
    proc = _run(
        [
            ffmpeg,
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(input_path),
            "-vn",
            "-ac",
            "1",
            "-ar",
            "22050",
            str(output_path),
        ]
    )
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg audio extraction failed: {proc.stderr.strip()[:300]}")


def _segment(audio_path: Path, runtime_root: Path) -> list[dict[str, object]]:
    python = runtime_root / "segmenter" / ".venv" / "bin" / "python"
    if not python.exists():
        raise RuntimeError("inaSpeechSegmenter runtime is unavailable")
    model_path = local_segmenter_model_path()
    if not model_path.is_file():
        raise RuntimeError("inaSpeechSegmenter offline model missing; provision it during setup")
    code = r'''
import json, sys
from pathlib import Path
from inaSpeechSegmenter import segmenter

model_path = Path(sys.argv[2]).resolve(strict=True)
model_name = sys.argv[3]
root_default = Path("/root/.keras/inaSpeechSegmenter") / model_name
if root_default.is_file() and root_default.resolve() != model_path:
    raise RuntimeError("inaSpeechSegmenter would select a different root model; use its matching installed path")

# The pinned inaSpeechSegmenter release calls Keras get_file during model
# initialization. Keras can otherwise attempt a network download when its
# default cache is missing or read-only. Bind only the expected installed
# model to this child process; never fetch audio or model weights at inference.
def local_model_only(fname, *args, **kwargs):
    if fname != model_name:
        raise RuntimeError("unexpected model requested by inaSpeechSegmenter")
    return str(model_path)

segmenter.get_file = local_model_only
result = segmenter.Segmenter(detect_gender=False)(sys.argv[1])
print("CAPLIN_SEGMENTS=" + json.dumps(result))
'''
    proc = _run([str(python), "-c", code, str(audio_path), str(model_path), SEGMENTER_MODEL_NAME], timeout=240)
    if proc.returncode != 0:
        raise RuntimeError(f"segmentation failed: {proc.stderr.strip()[-500:]}")
    marker = next(
        (line for line in reversed(proc.stdout.splitlines()) if line.startswith("CAPLIN_SEGMENTS=")),
        None,
    )
    if marker is None:
        raise RuntimeError("segmentation returned no machine-readable result")
    raw = json.loads(marker.split("=", 1)[1])
    regions: list[dict[str, object]] = []
    for index, item in enumerate(raw, start=1):
        label, start, end = item
        label_key = str(label).casefold()
        if label_key == "music":
            kind = "music"
        elif label_key in {"speech", "male", "female"}:
            kind = "speech"
        elif label_key == "noise":
            kind = "silence_noise"
        else:
            kind = "unknown"
        regions.append(
            {
                "region_id": f"region-{index:03d}",
                "kind": kind,
                "backend_label": label_key,
                "start_seconds": float(start),
                "end_seconds": float(end),
                "detector": "inaSpeechSegmenter",
                "detector_confidence": None,
            }
        )
    return regions


def _extract_region(
    source_audio: Path,
    output_audio: Path,
    start: float,
    end: float,
    ffmpeg: str,
) -> None:
    duration = end - start
    proc = _run(
        [
            ffmpeg,
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-ss",
            f"{start:.3f}",
            "-i",
            str(source_audio),
            "-t",
            f"{duration:.3f}",
            "-ac",
            "1",
            "-ar",
            "22050",
            str(output_audio),
        ]
    )
    if proc.returncode != 0:
        raise RuntimeError(f"region extraction failed: {proc.stderr.strip()[:300]}")


def _segmentation_review(
    region: dict[str, object],
    *,
    max_seconds: float = 45.0,
) -> dict[str, object]:
    """Flag automatic music spans that are suspiciously long.

    A long span is not automatically wrong; it is a review signal that the
    detector may have merged multiple lecture examples. Explicit manual
    overrides are already human-selected and are therefore not re-flagged.
    """

    if region.get("kind") != "music" or region.get("detector") == "manual_override":
        return {"review_required": False, "reason": ""}
    start = float(region.get("start_seconds", 0.0))
    end = float(region.get("end_seconds", start))
    if end - start > max_seconds:
        return {
            "review_required": True,
            "reason": (
                "automatic music region exceeds review duration; possible merged "
                "examples require timestamp split/override review"
            ),
        }
    return {"review_required": False, "reason": ""}


def _google_failure_payload(exc: GoogleIdentificationError) -> dict[str, object]:
    history = [dict(item) for item in exc.attempt_history]
    last = history[-1] if history else {}
    return {
        "available": False,
        "reason": str(exc),
        "error_kind": last.get("reason"),
        "retry_after_seconds": last.get("retry_after_seconds"),
        "attempt_history": history,
        "usage_metadata": None,
        "evidence_state": "unverified",
        "score_verified": False,
        "corroborated": False,
        "promotion_allowed": False,
    }


def _basic_pitch_evidence_state(
    *,
    note_count: int,
    has_calibrated_confidence: bool,
) -> str:
    """Do not promote note hypotheses merely because the detector emitted notes."""

    if note_count <= 0 or not has_calibrated_confidence:
        return "requires_human_review"
    return "probable"


def _basic_pitch(
    excerpt: Path,
    region_dir: Path,
    region_start: float,
    runtime_root: Path,
) -> dict[str, object]:
    executable = runtime_root / "transcription" / ".venv" / "bin" / "basic-pitch"
    if not executable.exists():
        return {"available": False, "reason": "Basic Pitch runtime is unavailable"}
    proc = _run(
        [
            str(executable),
            str(region_dir),
            str(excerpt),
            "--save-note-events",
        ],
        timeout=300,
    )
    if proc.returncode != 0:
        return {
            "available": False,
            "reason": f"Basic Pitch failed with exit code {proc.returncode}",
            "stderr_tail": proc.stderr[-1000:],
        }
    csv_candidates = sorted(region_dir.glob("*_basic_pitch.csv"))
    midi_candidates = sorted(region_dir.glob("*_basic_pitch.mid"))
    if not csv_candidates:
        # Basic Pitch's CLI can catch an inference exception and still exit 0.
        # Keep the actual child diagnostics instead of admitting an empty run.
        return {
            "available": False,
            "reason": "Basic Pitch emitted no note-event CSV",
            "process_returncode": proc.returncode,
            "stdout_tail": proc.stdout[-1200:],
            "stderr_tail": proc.stderr[-1200:],
        }

    notes = []
    with csv_candidates[0].open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            try:
                local_start = float(row["start_time_s"])
                local_end = float(row["end_time_s"])
                midi = int(float(row["pitch_midi"]))
                velocity = int(float(row["velocity"]))
            except (KeyError, TypeError, ValueError):
                continue
            notes.append(
                {
                    "midi_note": midi,
                    "start_seconds": round(region_start + local_start, 6),
                    "end_seconds": round(region_start + local_end, 6),
                    "local_start_seconds": round(local_start, 6),
                    "local_end_seconds": round(local_end, 6),
                    "velocity": velocity,
                    "confidence": None,
                    "source": "basic_pitch_hypothesis",
                }
            )
    notes_path = region_dir / "note-events.json"
    notes_path.write_text(
        json.dumps(notes, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return {
        "available": True,
        "backend": "basic_pitch",
        "note_count": len(notes),
        "notes_json": str(notes_path),
        "csv": str(csv_candidates[0]),
        "midi": str(midi_candidates[0]) if midi_candidates else None,
        "has_calibrated_confidence": False,
        "evidence_state": _basic_pitch_evidence_state(
            note_count=len(notes),
            has_calibrated_confidence=False,
        ),
    }


def _align_known_score(
    excerpt: Path,
    score: Path,
    region_dir: Path,
    runtime_root: Path,
) -> dict[str, object]:
    python = runtime_root / "transcription" / ".venv" / "bin" / "python"
    aligner = Path(__file__).with_name("score_audio_align.py")
    output = region_dir / "score-alignment.json"
    if not python.exists():
        return {"available": False, "reason": "alignment Python is unavailable"}
    proc = _run(
        [
            str(python),
            str(aligner),
            "--audio",
            str(excerpt),
            "--score",
            str(score),
            "--output",
            str(output),
        ],
        timeout=300,
    )
    if proc.returncode != 0:
        return {
            "available": False,
            "reason": f"score alignment failed with exit code {proc.returncode}",
            "stderr_tail": proc.stderr[-1000:],
        }
    try:
        payload = json.loads(output.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"available": False, "reason": "score alignment emitted unreadable output"}
    review_required = bool(payload.get("review_required", True))
    return {
        "available": True,
        **payload,
        "promotion_allowed": not review_required,
    }


def _fingerprint(transcriptions, output, runtime_root, known_score=None):
    paths = [t.get("notes_json") for t in transcriptions if t.get("available") and t.get("notes_json")]
    if not paths:
        return {"status":"unavailable","reason":"no Basic Pitch note events"}
    python=runtime_root/"transcription"/".venv"/"bin"/"python"
    if not python.exists():
        return {"status":"unavailable","reason":"fingerprint runtime unavailable"}
    command=[str(python),str(Path(__file__).with_name("repertoire_fingerprint.py")),"search",
             "--notes",*paths,"--output",str(output)]
    if known_score is not None:command.extend(["--known-score",str(known_score)])
    try:
        proc=_run(command,timeout=120)
        if proc.returncode==0:return json.loads(output.read_text())
        return {"status":"unavailable","reason":"fingerprint failed","stderr_tail":proc.stderr[-600:]}
    except (OSError,ValueError,subprocess.SubprocessError) as exc:
        return {"status":"unavailable","reason":str(exc)}

def _identity_reconciliation(fingerprint,semantic):
    selected=fingerprint.get("selected") or {}
    if fingerprint.get("status")!="probable" or not selected:
        return {"status":"unresolved","reason":"local evidence insufficient; semantic candidates are not verified identities","score_verified":False}
    def norm(x):
        return "".join(c for c in unicodedata.normalize("NFKD",str(x)).casefold() if c.isascii() and c.isalnum())
    composer=norm(selected.get("composer",""))
    title=norm(selected.get("title",""))
    candidates=semantic.get("candidates") or []
    # Only a conservative composer/title overlap is called semantic agreement.
    # Gemini receives the fingerprint as a prior; agreement is not independent.
    import re
    def catalogue(x):
        # Opus/collection numbers alone are not unique works. Require an
        # explicit subnumber for collection identifiers, and preserve it.
        result=set()
        pattern=r"\b(BWV|K(?:V)?|D|B|S|Hob|Op)\.?\s*([0-9]+[a-z]?)(?:\s*,?\s*(?:No\.?|Nr\.?|number)\s*([0-9]+))?"
        for a,b,sub in re.findall(pattern,str(x),re.I):
            a=a.lower().replace("kv","k")
            if a in {"op","s","hob"} and not sub:continue
            result.add((a,b.lower(),sub))
        return result
    matches=[]
    for c in candidates:
        nc=norm(c.get("composer","")); raw=(str(c.get("work") or "")+" "+str(c.get("movement") or "")).strip(); nt=norm(raw)
        shared_catalogue=catalogue(selected.get("title","")) & catalogue(raw)
        if composer and nc and (composer in nc or nc in composer) and title and nt and (title==nt or shared_catalogue):
            matches.append(c)
    same_composer=any(composer and norm(c.get("composer","")) and (composer in norm(c.get("composer","")) or norm(c.get("composer","")) in composer) for c in candidates)
    status=("semantic_consistent" if matches else "semantic_same_composer_title_unresolved" if same_composer else
            "semantic_conflict" if candidates else "semantic_unavailable_or_no_candidate")
    return {"status":"probable_local_fingerprint","selected":selected,"semantic_comparison":status,
            "semantic_candidates":candidates,"gemini_is_independent":False,"score_verified":False,
            "performance_observations_require_review":True}

def _fingerprint_context(fingerprint,user_hint):
    parts=[]
    if user_hint:parts.append(user_hint)
    selected=fingerprint.get("selected")
    if selected:
        parts.append("Local exact-MIDI sequence fingerprint candidate (NOT a supplied answer): "+str(selected.get("composer"))+
                     " / "+str(selected.get("title"))+". Matched onsets "+str(selected.get("matched_onsets"))+
                     ", melody hits "+str(selected.get("melody_hits"))+", bass hits "+str(selected.get("bass_hits"))+
                     ". Check against the audio, explicitly note conflicts, and do not invent work-specific observations.")
    return " ".join(parts)[:2000] or None


def analyze(
    input_path: Path,
    output_dir: Path,
    *,
    runtime_root: Path = DEFAULT_RUNTIME_ROOT,
    manual_music_ranges: list[tuple[float, float]] | None = None,
    known_score: Path | None = None,
    allow_external_google: bool = DEFAULT_GOOGLE_AUDIO_ENABLED,
    google_model: str = DEFAULT_GOOGLE_AUDIO_MODEL,
    google_context_hint: str | None = None,
    max_unreviewed_music_seconds: float = 45.0,
) -> dict[str, object]:
    input_path = input_path.expanduser().resolve()
    output_dir = output_dir.expanduser().resolve()
    runtime_root = runtime_root.expanduser().resolve()
    if not input_path.is_file():
        raise ValueError("input recording does not exist")
    if max_unreviewed_music_seconds <= 0:
        raise ValueError("max_unreviewed_music_seconds must be positive")
    if known_score is not None:
        known_score = known_score.expanduser().resolve()
        if not known_score.is_file():
            raise ValueError("known score does not exist")

    capabilities = doctor(runtime_root, probe_google=allow_external_google)
    ffmpeg = capabilities["ffmpeg"]["path"]
    if not ffmpeg:
        raise RuntimeError("ffmpeg is unavailable")

    output_dir.mkdir(parents=True, exist_ok=True)
    source_audio = output_dir / "normalized-audio.wav"
    _normalize_audio(input_path, source_audio, str(ffmpeg))

    if manual_music_ranges:
        regions = [
            {
                "region_id": f"manual-music-{index:03d}",
                "kind": "music",
                "backend_label": "manual_override",
                "start_seconds": start,
                "end_seconds": end,
                "detector": "manual_override",
                "detector_confidence": None,
            }
            for index, (start, end) in enumerate(manual_music_ranges, start=1)
        ]
        segmentation_mode = "manual_override"
    else:
        regions = _segment(source_audio, runtime_root)
        segmentation_mode = "automatic"

    (output_dir / "regions.json").write_text(
        json.dumps(regions, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    music_results = []
    google_configured = capabilities["piece_identification"]["google_semantic"][
        "configured"
    ]
    google_blocked_by_rate_limit: dict[str, object] | None = None
    google_attempted_regions = 0
    google_response_regions = 0
    for region in regions:
        if region["kind"] != "music":
            continue
        region_id = str(region["region_id"])
        start = float(region["start_seconds"])
        end = float(region["end_seconds"])
        segmentation_review = _segmentation_review(
            region,
            max_seconds=max_unreviewed_music_seconds,
        )
        region_dir = output_dir / region_id
        region_dir.mkdir(parents=True, exist_ok=True)
        excerpt = region_dir / "excerpt.wav"
        _extract_region(source_audio, excerpt, start, end, str(ffmpeg))

        transcription = _basic_pitch(excerpt, region_dir, start, runtime_root)
        fingerprint = _fingerprint([transcription], region_dir / "fingerprint.json", runtime_root, known_score)
        selected_score = known_score
        if selected_score is None and fingerprint.get("status") == "probable":
            candidate_path = Path(fingerprint["selected"]["path"])
            if candidate_path.is_file():
                selected_score = candidate_path
        alignment = (
            _align_known_score(excerpt, selected_score, region_dir, runtime_root)
            if selected_score is not None
            else {"available": False, "reason": "no sufficiently supported reference score"}
        )
        alignment["reference_origin"] = ("user_supplied" if known_score is not None else
                                         "local_fingerprint" if selected_score is not None else "none")
        identification: dict[str, object] = {
            "available": False,
            "reason": "Google semantic identifier not requested",
        }
        if allow_external_google:
            if segmentation_review["review_required"]:
                identification = {
                    "available": False,
                    "reason": "music region requires timestamp review before Google audio transfer",
                    "evidence_state": "unverified",
                    "score_verified": False,
                    "usage_metadata": None,
                }
            elif not google_configured:
                identification = {
                    "available": False,
                    "reason": "Google semantic identifier is not configured",
                }
            elif google_blocked_by_rate_limit is not None:
                identification = {
                    "available": False,
                    "reason": "skipped after earlier Gemini 429 in the same analysis run",
                    "error_kind": google_blocked_by_rate_limit.get("error_kind"),
                    "retry_after_seconds": google_blocked_by_rate_limit.get("retry_after_seconds"),
                    "attempt_history": [],
                    "usage_metadata": None,
                    "evidence_state": "unverified",
                    "score_verified": False,
                    "promotion_allowed": False,
                }
            else:
                try:
                    google_attempted_regions += 1
                    identified = identify_piece_google(
                        excerpt,
                        allow_external=True,
                        model=google_model,
                        context_hint=_fingerprint_context(fingerprint, google_context_hint),
                    )
                    google_response_regions += 1
                    identification = {"available": True, **identified}
                    for obs in identification.get("performance_observations", []):
                        obs["source_start_seconds"] = round(start + obs["start_seconds"], 3)
                        obs["source_end_seconds"] = round(start + obs["end_seconds"], 3)
                except GoogleIdentificationError as exc:
                    identification = _google_failure_payload(exc)
                    # Once a run exhausts Gemini's bounded 429 path, skip
                    # subsequent regions rather than multiplying quota pressure.
                    if exc.attempt_history and exc.attempt_history[-1].get("http_status") == 429:
                        google_blocked_by_rate_limit = identification
                except (ValueError, RuntimeError) as exc:
                    identification = {"available": False, "reason": str(exc)}

        if identification.get("available"):
            identification = corroborate_piece_identification(
                identification,
                alignment,
            )
            (region_dir / "piece-identification.json").write_text(
                json.dumps(identification, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )

        reconciliation = _identity_reconciliation(fingerprint, identification)

        music_results.append(
            {
                "region_id": region_id,
                "source_locator": f"audio://{input_path.name}#t={start:.3f},{end:.3f}",
                "start_seconds": start,
                "end_seconds": end,
                "piece_identification": identification,
                "repertoire_fingerprint": fingerprint,
                "identity_reconciliation": reconciliation,
                "known_score_alignment": alignment,
                "transcription": transcription,
                "segmentation_review": segmentation_review,
                "review_state": (
                    "probable"
                    if alignment.get("promotion_allowed", False)
                    and not segmentation_review["review_required"]
                    and not (
                        identification.get("available")
                        and identification.get("candidates")
                        and not identification.get("promotion_allowed", False)
                    )
                    else "requires_human_review"
                ),
            }
        )

    recording_fingerprint = _fingerprint([r["transcription"] for r in music_results], output_dir / "recording-fingerprint.json", runtime_root, known_score)
    recording_candidate = recording_fingerprint.get("selected") or {}
    if recording_candidate:
        for result in music_results:
            anchors = [a for a in recording_candidate.get("anchors", [])
                       if result["start_seconds"] <= a["audio_seconds"] <= result["end_seconds"]]
            measures = list(dict.fromkeys(a["measure"] for a in anchors if a.get("measure") is not None))
            if anchors:
                result["recording_context_match"] = {
                    "status": "contextual_support_not_independent",
                    "title": recording_candidate["title"],
                    "composer": recording_candidate["composer"],
                    "matched_onsets": len(anchors), "measure_candidates": measures,
                    "anchors": anchors, "score_verified": False}
    manifest = {
        "schema_version": 1,
        "recording_fingerprint": recording_fingerprint,
        "recording_fingerprint_scope": "recording-level candidate only; does not independently identify each short region",
        "source": str(input_path),
        "normalized_audio": str(source_audio),
        "segmentation_mode": segmentation_mode,
        "regions": str(output_dir / "regions.json"),
        "music_regions": music_results,
        "known_score": str(known_score) if known_score else None,
        "capabilities": capabilities,
        "provenance_layers": [
            "authoritative_or_verified_score",
            "audio_derived_identification_notes_alignment",
            "instructor_course_interpretation",
            "caplin_analytical_judgment",
        ],
        "policy": {
            "audio_reconstruction_is_verified_score": False,
            "google_external_transfer_requested": allow_external_google,
            "google_external_transfer_attempted": google_attempted_regions > 0,
            "google_external_transfer_used": google_response_regions > 0,
            "google_audio_attempted_regions": google_attempted_regions,
            "google_audio_response_regions": google_response_regions,
            "google_audio_status": (
                "local_only" if not allow_external_google else
                "not_configured" if not google_configured else
                "no_eligible_regions" if not google_attempted_regions else
                "completed" if google_response_regions == len(music_results) else
                "partial" if google_response_regions else "provider_unavailable"
            ),
        },
    }
    manifest_path = output_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", "-o", required=True, type=Path)
    parser.add_argument("--runtime-root", type=Path, default=DEFAULT_RUNTIME_ROOT)
    parser.add_argument("--known-score", type=Path)
    parser.add_argument(
        "--music-range",
        action="append",
        type=_parse_range,
        default=[],
        metavar="START:END",
        help="explicit music span override; repeat for multiple spans",
    )
    transfer = parser.add_mutually_exclusive_group()
    transfer.add_argument("--allow-external-google", dest="allow_external_google", action="store_true")
    transfer.add_argument("--local-only", dest="allow_external_google", action="store_false",
                          help="never send audio externally")
    parser.set_defaults(allow_external_google=DEFAULT_GOOGLE_AUDIO_ENABLED)
    parser.add_argument("--google-model", default=DEFAULT_GOOGLE_AUDIO_MODEL)
    parser.add_argument(
        "--google-context-hint",
        help="optional course/lecture prior context; never treated as verification",
    )
    parser.add_argument(
        "--max-unreviewed-music-seconds",
        type=float,
        default=45.0,
        help="flag longer automatic music regions for possible merged-example review",
    )
    args = parser.parse_args()
    try:
        manifest = analyze(
            args.input,
            args.output,
            runtime_root=args.runtime_root,
            manual_music_ranges=args.music_range or None,
            known_score=args.known_score,
            allow_external_google=args.allow_external_google,
            google_model=args.google_model,
            google_context_hint=args.google_context_hint,
            max_unreviewed_music_seconds=args.max_unreviewed_music_seconds,
        )
    except (ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"CAPLIN lecture-audio analysis failed: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
