#!/usr/bin/env python3
"""Local, offline, timestamped lecture transcription (faster-whisper).

Run through scripts/tpa so the dedicated runtime is used:
    scripts/tpa transcribe_lecture.py lecture.m4a -o out_dir [--model small] [--language en]

Audio stays on the local device. The model is loaded from the local cache with the
Hugging Face hub forced offline; a missing model is reported, not downloaded.
Speech timestamps can span musical demonstrations: use artifact_lab.py
map-lecture to separate speech from music before citing a musical excerpt.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

RUNTIME = Path(os.environ.get(
    "CAPLIN_THEORY_RUNTIME_ROOT", "~/.local/share/theory-pedagogy-assistant-runtime"
)).expanduser()
os.environ.setdefault("HF_HOME", str(RUNTIME / "hf-cache"))
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")


def _stamp(seconds: float) -> str:
    seconds = int(seconds)
    return f"{seconds // 3600:02d}:{seconds % 3600 // 60:02d}:{seconds % 60:02d}"


def transcribe(source: Path, output: Path, model_name: str, language: str | None) -> dict:
    try:
        import librosa
        from faster_whisper import WhisperModel
    except ImportError as error:
        return {"state": "validation_unavailable", "reason": f"runtime dependency missing: {error.name}"}
    if output.exists():
        return {"state": "failed", "error": f"refusing to overwrite existing output: {output}"}
    try:
        model = WhisperModel(os.path.expanduser(model_name), device="cpu", compute_type="int8", local_files_only=True)
    except Exception as error:  # model absent from the offline cache
        return {"state": "validation_unavailable",
                "reason": f"local model '{model_name}' unavailable offline ({type(error).__name__}); nothing was downloaded"}
    started = time.perf_counter()
    # Decode with librosa: faster-whisper's PyAV path is incompatible with the installed av.
    audio, _ = librosa.load(str(source), sr=16000, mono=True)
    segments, info = model.transcribe(audio, language=language, vad_filter=True)
    segments = [{"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip()} for s in segments]
    output.mkdir(parents=True)
    (output / "transcript.json").write_text(json.dumps(segments, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = [f"# Transcript — {source.name}", "",
             f"ASR: faster-whisper {model_name}, local/offline. Machine transcript: verify quotations against the audio.", ""]
    lines += [f"[{_stamp(s['start'])}] {s['text']}" for s in segments]
    (output / "transcript.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"state": "transcribed_review_required", "source": str(source), "output": str(output),
            "segments": len(segments), "language": info.language,
            "audio_seconds": round(len(audio) / 16000, 2),
            "processing_seconds": round(time.perf_counter() - started, 2), "external_calls": False}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("source", type=Path)
    parser.add_argument("-o", "--output", type=Path, required=True)
    parser.add_argument("--model", default=os.environ.get("CAPLIN_ASR_MODEL", "small"),
                        help="Locally cached model name or path to a verified model directory")
    parser.add_argument("--language")
    args = parser.parse_args()
    result = transcribe(args.source.expanduser().resolve(), args.output.expanduser().resolve(), args.model, args.language)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["state"].startswith("transcribed") else 2


if __name__ == "__main__":
    sys.exit(main())
