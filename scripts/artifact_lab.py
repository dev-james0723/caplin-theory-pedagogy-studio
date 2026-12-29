#!/usr/bin/env python3
"""Unified music-artifact entrypoint for Caplin & Theory Pedagogy Studio."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]
# Keep stdout machine-readable: PyMuPDF prints deprecation notices to stdout by default.
os.environ.setdefault("PYMUPDF_MESSAGE", "fd:2")
RUNTIME_CONFIG_ERROR = None
try:
    RUNTIME_CONFIG = json.loads((SKILL_ROOT / "runtime.json").read_text(encoding="utf-8"))
    if not isinstance(RUNTIME_CONFIG, dict):
        raise ValueError("runtime.json must contain an object")
except (OSError, ValueError) as exc:
    RUNTIME_CONFIG = {}
    RUNTIME_CONFIG_ERROR = str(exc)

FRAMEWORK_ROOT = Path(
    os.environ.get("TUTOR_FRAMEWORK_ROOT")
    or RUNTIME_CONFIG.get("framework_root", str(Path.home() / "Projects/tutor-framework"))
).expanduser().resolve()
SCORE_ANALYZER_ROOT = Path(
    os.environ.get(
        "SCORE_HARMONY_ANALYZER_ROOT",
        str(Path.home() / ".codex/skills/score-harmony-analyzer"),
    )
).expanduser()
CAPLIN_ROOT = Path(
    os.environ.get(
        "CAPLIN_TUTOR_ROOT",
        str(SKILL_ROOT),
    )
).expanduser()

if (FRAMEWORK_ROOT / "src").is_dir():
    sys.path.insert(0, str(FRAMEWORK_ROOT / "src"))

FRAMEWORK_IMPORT_ERROR = None
FRAMEWORK_MODULE_PATH = None
try:
    import tutor_framework.domains.music.theory_pedagogy as shared_artifacts
    from tutor_framework.domains.music.theory_pedagogy import (  # noqa: E402
        TranscriptSegment,
        generate_theory_contrast,
        map_caplin_manifest,
        read_score_source,
        write_contrast_package,
    )
    FRAMEWORK_MODULE_PATH = Path(shared_artifacts.__file__).resolve()
    if not FRAMEWORK_MODULE_PATH.is_relative_to(FRAMEWORK_ROOT / "src"):
        raise ImportError("shared framework imported from outside the configured runtime")
except ImportError as exc:
    FRAMEWORK_IMPORT_ERROR = str(exc)


def _framework_status() -> dict[str, object]:
    commit = None
    dirty = None
    try:
        revision = subprocess.run(
            ["git", "-C", str(FRAMEWORK_ROOT), "rev-parse", "HEAD"],
            capture_output=True, text=True, timeout=5, check=False,
        )
        if revision.returncode == 0:
            commit = revision.stdout.strip()
            status = subprocess.run(
                ["git", "-C", str(FRAMEWORK_ROOT), "status", "--porcelain", "--untracked-files=all", "--", "src"],
                capture_output=True, text=True, timeout=5, check=False,
            )
            dirty = bool(status.stdout.strip()) if status.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        pass
    expected = RUNTIME_CONFIG.get("framework_commit")
    pin_applies = not os.environ.get("TUTOR_FRAMEWORK_ROOT") or (
        str(FRAMEWORK_ROOT) == RUNTIME_CONFIG.get("framework_root")
    )
    pin_matches = commit == expected and dirty is False if pin_applies else None
    available = (FRAMEWORK_ROOT / "src").is_dir() and FRAMEWORK_IMPORT_ERROR is None
    if pin_applies:
        available = available and pin_matches and RUNTIME_CONFIG_ERROR is None
    return {
        "root": str(FRAMEWORK_ROOT),
        "available": bool(available),
        "module_path": str(FRAMEWORK_MODULE_PATH) if FRAMEWORK_MODULE_PATH else None,
        "import_error": FRAMEWORK_IMPORT_ERROR,
        "configuration_error": RUNTIME_CONFIG_ERROR,
        "commit": commit,
        "expected_commit": expected,
        "pin_applies": pin_applies,
        "pin_matches": pin_matches,
        "source_dirty": dirty,
    }


def _json(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, value: object) -> None:
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )


def _score_manifest_completed(manifest: object, returncode: int, source: Path) -> bool:
    """Recognize only complete symbolic or review-required analyzer receipts."""
    expected_status = {0: "complete_symbolic", 2: "review_required"}.get(returncode)
    if not isinstance(manifest, dict) or expected_status is None:
        return False
    if manifest.get("schema_version") != "1.0" or manifest.get("status") != expected_status:
        return False
    source_record = manifest.get("source")
    units = manifest.get("units")
    if not isinstance(source_record, dict) or not isinstance(units, list) or not units:
        return False
    if source_record.get("path") != str(source):
        return False
    try:
        with source.open("rb") as stream:
            if source_record.get("sha256") != hashlib.file_digest(stream, "sha256").hexdigest():
                return False
        for unit in units:
            if not isinstance(unit, dict) or unit.get("pipeline_status") not in {"complete_symbolic", "review_required"}:
                return False
            analysis_path = Path(unit["analysis_path"])
            symbolic_path = Path(unit["symbolic_path"])
            if not (analysis_path / "analysis.json").is_file():
                return False
            with symbolic_path.open("rb") as stream:
                if unit.get("symbolic_sha256") != hashlib.file_digest(stream, "sha256").hexdigest():
                    return False
    except (KeyError, OSError, TypeError, ValueError):
        return False
    return True


def _require_new_directory(path: Path) -> Path:
    path = path.expanduser().resolve()
    if path.exists():
        raise ValueError(f"refusing to overwrite existing output: {path}")
    path.mkdir(parents=True, exist_ok=False)
    return path


def _run(command: list[str], *, timeout: int = 900) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )


def _find_musescore() -> Path | None:
    candidates = []
    if os.environ.get("MUSESCORE_BIN"):
        candidates.append(os.environ["MUSESCORE_BIN"])
    for name in ("mscore", "musescore", "MuseScore4"):
        found = shutil.which(name)
        if found:
            candidates.append(found)
    candidates.extend(
        [
            "/Applications/MuseScore 4.app/Contents/MacOS/mscore",
            "/Applications/MuseScore 4.app/Contents/MacOS/MuseScore4",
        ]
    )
    for candidate in candidates:
        path = Path(candidate).expanduser()
        if path.is_file() and os.access(path, os.X_OK):
            return path.resolve()
    return None


def _render_engraved_pdf(musicxml: Path, destination: Path) -> dict[str, object]:
    """Human-readable MuseScore engraving of the same MusicXML (preview only)."""
    result = _render_wav(musicxml, destination, kind="pdf")
    if result["state"] == "rendered_from_same_musicxml":
        result["pdf"] = result.pop("wav")
    return result


def _render_wav(musicxml: Path, destination: Path, *, kind: str = "wav") -> dict[str, object]:
    musescore = _find_musescore()
    if musescore is None:
        return {
            "state": "validation_unavailable",
            "reason": f"MuseScore CLI is unavailable; {kind.upper()} was not produced",
            "source": str(musicxml),
        }
    proc = _run(
        [str(musescore), "-o", str(destination), str(musicxml)],
        timeout=240,
    )
    if proc.returncode != 0 or not destination.is_file() or destination.stat().st_size == 0:
        if destination.exists():
            destination.unlink()
        return {
            "state": "validation_unavailable",
            "reason": f"MuseScore {kind} render failed with exit code {proc.returncode}",
            "source": str(musicxml),
            "stderr_tail": proc.stderr[-2000:],
        }
    return {
        "state": "rendered_from_same_musicxml",
        "provider": "musescore-local",
        "source": str(musicxml),
        "wav": str(destination),
        "bytes": destination.stat().st_size,
        "external_calls": False,
    }


def doctor() -> dict[str, object]:
    score_script = SCORE_ANALYZER_ROOT / "scripts" / "score_harmony.py"
    lecture_script = CAPLIN_ROOT / "scripts" / "lecture_audio_pipeline.py"
    framework = _framework_status()
    return {
        "status": "ready"
        if framework["available"]
        and score_script.is_file()
        and lecture_script.is_file()
        else "incomplete",
        "framework": framework,
        "installation_revision": RUNTIME_CONFIG.get("installation_revision"),
        "score_reader": {
            "script": str(score_script),
            "available": score_script.is_file(),
        },
        "lecture_mapper": {
            "script": str(lecture_script),
            "available": lecture_script.is_file(),
        },
        "audio_renderer": {
            "provider": "musescore-local",
            "path": str(_find_musescore()) if _find_musescore() else None,
            "available": _find_musescore() is not None,
        },
        "policy": {
            "external_audio_transfer_default": False,
            "printed_score_requires_omr_review": True,
            "generated_examples_are_course_evidence": False,
        },
    }


def generate_example(concept: str, output: Path, *, render: bool) -> dict[str, object]:
    contrast = generate_theory_contrast(concept)
    manifest = write_contrast_package(contrast, output, render=render)
    if render:
        for item in manifest["variants"]:
            musicxml = Path(item["musicxml"])
            item["audio_render"] = _render_wav(
                musicxml,
                musicxml.with_name("score.wav"),
            )
            # Verovio's validated PDF can lose text glyphs (tempo note) in the
            # SVG-to-PDF step; MuseScore gives a clean preview of the same file.
            item["engraving_preview"] = _render_engraved_pdf(
                musicxml,
                musicxml.with_name("score-musescore.pdf"),
            )
    # Canonicalize the shared writer's literal \\n terminator even without rendering.
    _write_json(output.expanduser().resolve() / "manifest.json", manifest)
    return {
        "state": "generated_review_required",
        "output": str(output.resolve()),
        "manifest": manifest,
    }


def read_score(
    source: Path,
    output: Path,
    *,
    source_id: str,
    key: str | None = None,
    measures: str | None = None,
) -> dict[str, object]:
    source = source.expanduser().resolve()
    suffix = source.suffix.casefold()
    if suffix in {".musicxml", ".xml"}:
        result = read_score_source(source, source_id=source_id)
        output = _require_new_directory(output)
        payload = {
            "state": result.state,
            "source_id": result.source_id,
            "input_kind": result.input_kind,
            "review_required": result.review_required,
            "reason": result.reason,
            "observations": result.observations,
        }
        _write_json(output / "theory-pedagogy-score-read.json", payload)
        return payload

    score_script = SCORE_ANALYZER_ROOT / "scripts" / "score_harmony.py"
    if not score_script.is_file():
        raise RuntimeError("score-harmony-analyzer is unavailable")
    output = output.expanduser().resolve()
    if output.exists():
        raise ValueError(f"refusing to overwrite existing output: {output}")
    command = [
        sys.executable,
        str(score_script),
        str(source),
        "--output",
        str(output),
        "--language",
        "bilingual",
    ]
    if key:
        command.extend(["--key", key])
    if measures:
        command.extend(["--measures", measures])
    proc = _run(command)
    manifest_path = output / "manifest.json"
    manifest_error = None
    try:
        manifest = _json(manifest_path)
    except (OSError, ValueError) as exc:
        manifest = None
        manifest_error = str(exc)
    completed = _score_manifest_completed(manifest, proc.returncode, source)
    payload = {
        "state": "processed_review_required" if completed else "validation_unavailable",
        "source_id": source_id,
        "input_kind": "score-harmony-analyzer",
        "returncode": proc.returncode,
        "review_required": True,
        "manifest": manifest,
        "manifest_error": manifest_error,
        "stdout_tail": proc.stdout[-4000:],
        "stderr_tail": proc.stderr[-4000:],
        "policy": {
            "omr_is_ground_truth": False,
            "visual_spot_check_required_for_verified_notation": True,
        },
    }
    output.mkdir(parents=True, exist_ok=True)
    _write_json(output / "theory-pedagogy-score-read.json", payload)
    return payload


def _load_segments(path: Path | None) -> tuple[TranscriptSegment, ...]:
    if path is None:
        return ()
    raw = _json(path.expanduser().resolve())
    if not isinstance(raw, list):
        raise ValueError("transcript segment file must contain a JSON list")
    return tuple(
        TranscriptSegment(
            str(item["segment_id"]),
            float(item["start_seconds"]),
            float(item["end_seconds"]),
            str(item["text"]),
            str(item["locator"]),
        )
        for item in raw
    )


def map_lecture(
    source: Path,
    output: Path,
    *,
    known_score: Path | None = None,
    transcript_segments: Path | None = None,
    allow_external_google: bool = False,
    google_context_hint: str | None = None,
) -> dict[str, object]:
    lecture_script = CAPLIN_ROOT / "scripts" / "lecture_audio_pipeline.py"
    if not lecture_script.is_file():
        raise RuntimeError("Caplin lecture-audio pipeline is unavailable")
    output = _require_new_directory(output)
    runtime_output = output / "runtime"
    command = [
        sys.executable,
        str(lecture_script),
        str(source.expanduser().resolve()),
        "--output",
        str(runtime_output),
    ]
    if known_score is not None:
        command.extend(["--known-score", str(known_score.expanduser().resolve())])
    command.append("--allow-external-google" if allow_external_google else "--local-only")
    if google_context_hint:
        command.extend(["--google-context-hint", google_context_hint])

    proc = _run(command, timeout=1200)
    manifest_path = runtime_output / "manifest.json"
    if proc.returncode != 0 or not manifest_path.is_file():
        payload = {
            "state": "validation_unavailable",
            "returncode": proc.returncode,
            "review_required": True,
            "manifest_present": manifest_path.is_file(),
            "stdout_tail": proc.stdout[-4000:],
            "stderr_tail": proc.stderr[-4000:],
        }
        _write_json(output / "theory-pedagogy-map.json", payload)
        return payload

    manifest = _json(manifest_path)
    mapped = map_caplin_manifest(
        manifest,
        transcript_segments=_load_segments(transcript_segments),
    )
    mapped["runtime_returncode"] = proc.returncode
    mapped["external_google_requested"] = allow_external_google
    mapped["state"] = (
        "mapped_with_review"
        if any(item.get("review_required") for item in mapped["mappings"])
        else "mapped"
    )
    _write_json(output / "theory-pedagogy-map.json", mapped)
    return mapped


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("doctor")

    example = sub.add_parser("generate-example")
    example.add_argument("concept")
    example.add_argument("--output", "-o", required=True, type=Path)
    example.add_argument("--render", action="store_true")

    score = sub.add_parser("read-score")
    score.add_argument("source", type=Path)
    score.add_argument("--output", "-o", required=True, type=Path)
    score.add_argument("--source-id", required=True)
    score.add_argument("--key")
    score.add_argument("--measures")

    lecture = sub.add_parser("map-lecture")
    lecture.add_argument("source", type=Path)
    lecture.add_argument("--output", "-o", required=True, type=Path)
    lecture.add_argument("--known-score", type=Path)
    lecture.add_argument("--transcript-segments", type=Path)
    lecture.add_argument("--allow-external-google", action="store_true")
    lecture.add_argument("--google-context-hint")

    args = parser.parse_args()
    try:
        if args.command == "doctor":
            payload = doctor()
            print(json.dumps(payload, ensure_ascii=False, indent=2, default=str))
            return 0 if payload["status"] == "ready" else 2
        framework = _framework_status()
        if not framework["available"]:
            raise RuntimeError(f"shared framework unavailable or pinned source changed: {framework}")
        if args.command == "generate-example":
            payload = generate_example(args.concept, args.output, render=args.render)
        elif args.command == "read-score":
            payload = read_score(
                args.source,
                args.output,
                source_id=args.source_id,
                key=args.key,
                measures=args.measures,
            )
        else:
            payload = map_lecture(
                args.source,
                args.output,
                known_score=args.known_score,
                transcript_segments=args.transcript_segments,
                allow_external_google=args.allow_external_google,
                google_context_hint=args.google_context_hint,
            )
    except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as exc:
        print(json.dumps({"state": "failed", "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(payload, ensure_ascii=False, indent=2, default=str))
    return 2 if payload.get("state") in {"failed", "validation_unavailable", "unsupported"} else 0


if __name__ == "__main__":
    raise SystemExit(main())
