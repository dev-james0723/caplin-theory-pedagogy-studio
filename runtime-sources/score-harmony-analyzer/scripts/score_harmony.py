#!/usr/bin/env python3
"""One-command OMR and cautious harmony-analysis pipeline."""

from __future__ import annotations

import argparse
import importlib.metadata
import importlib.util
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path, PurePosixPath
from typing import Any, Sequence

from analysis_core import (
    ANALYSIS_VERSION,
    AnalysisScopeError,
    analysis_payload,
    analyze_symbolic_score,
    parse_measure_range,
    semantic_fingerprint,
    sha256_file,
    write_annotated_musicxml,
    write_cadence_csv,
    write_harmony_csv,
    write_json,
    write_markdown,
    write_review_csv,
)


EXIT_OK = 0
EXIT_REVIEW_REQUIRED = 2
EXIT_PREREQUISITES = 3
EXIT_INVALID_INPUT = 4
EXIT_PROCESSING_FAILED = 5
EXIT_VALIDATION_FAILED = 6

IMAGE_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}
SYMBOLIC_EXTENSIONS = {".musicxml", ".xml", ".mxl"}
MUSESCORE_EXTENSIONS = {".mscz", ".mscx"}
AUDIO_EXTENSIONS = {".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg"}
XML_SCAN_CHUNK = 1024 * 1024
MAX_DOCTYPE_BYTES = 64 * 1024
ALLOWED_MUSICXML_DOCTYPE = re.compile(
    rb'''^<!DOCTYPE\s+(score-partwise|score-timewise)\s+PUBLIC\s+
        ["']-//Recordare//DTD\s+MusicXML\s+[0-9.]+\s+(Partwise|Timewise)//EN["']\s+
        ["']https?://(?:www\.)?musicxml\.org/dtds/(partwise|timewise)\.dtd["']\s*>$''',
    re.IGNORECASE | re.VERBOSE | re.DOTALL,
)


class PipelineError(RuntimeError):
    def __init__(self, message: str, exit_code: int = EXIT_PROCESSING_FAILED):
        super().__init__(message)
        self.exit_code = exit_code


def _run_version(command: Sequence[str], timeout: int = 20) -> dict[str, Any]:
    try:
        result = subprocess.run(
            list(command),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        output = (result.stdout + "\n" + result.stderr).strip()
        return {
            "available": result.returncode == 0,
            "returncode": result.returncode,
            "version_output": "\n".join(output.splitlines()[:8]),
        }
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"available": False, "error": str(exc)}


def find_audiveris(explicit: str | None = None) -> Path | None:
    candidates: list[str] = []
    if explicit:
        candidates.append(explicit)
    if os.environ.get("AUDIVERIS_BIN"):
        candidates.append(os.environ["AUDIVERIS_BIN"])
    for name in ("audiveris", "Audiveris"):
        found = shutil.which(name)
        if found:
            candidates.append(found)
    candidates.extend(
        [
            "/Applications/Audiveris.app/Contents/MacOS/Audiveris",
            str(Path.home() / "Applications/Audiveris.app/Contents/MacOS/Audiveris"),
        ]
    )
    for candidate in candidates:
        path = Path(candidate).expanduser()
        if path.is_file() and os.access(path, os.X_OK):
            return path.resolve()
    return None


def find_musescore(explicit: str | None = None) -> Path | None:
    candidates: list[str] = []
    if explicit:
        candidates.append(explicit)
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


def doctor(audiveris_bin: str | None = None, musescore_bin: str | None = None) -> dict[str, Any]:
    music21_available = importlib.util.find_spec("music21") is not None
    jsonschema_available = importlib.util.find_spec("jsonschema") is not None
    music21_version: str | None = None
    jsonschema_version: str | None = None
    if music21_available:
        import music21

        music21_version = getattr(music21, "__version__", "unknown")
    if jsonschema_available:
        jsonschema_version = importlib.metadata.version("jsonschema")

    audiveris = find_audiveris(audiveris_bin)
    musescore = find_musescore(musescore_bin)
    audiveris_info = (
        _run_version([str(audiveris), "-version"]) if audiveris else {"available": False}
    )
    musescore_info = (
        _run_version([str(musescore), "--version"]) if musescore else {"available": False}
    )
    java_info = _run_version(["java", "-version"]) if shutil.which("java") else {"available": False}
    result = {
        "status": (
            "ready" if music21_available and jsonschema_available else "prerequisites_missing"
        ),
        "platform": {
            "system": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
            "python": platform.python_version(),
        },
        "dependencies": {
            "music21": {"available": music21_available, "version": music21_version},
            "jsonschema": {"available": jsonschema_available, "version": jsonschema_version},
            "audiveris": {"path": str(audiveris) if audiveris else None, **audiveris_info},
            "musescore": {"path": str(musescore) if musescore else None, **musescore_info},
            "java_system": java_info,
            "pdfimages": {"path": shutil.which("pdfimages")},
            "pdfinfo": {"path": shutil.which("pdfinfo")},
        },
        "ready_analysis": music21_available,
        "ready_validation": jsonschema_available,
        "ready_musicxml": music21_available and jsonschema_available,
        "ready_omr": (
            music21_available
            and jsonschema_available
            and bool(audiveris and audiveris_info.get("available"))
        ),
        "notes": [
            "Audiveris macOS installers bundle a JRE; a missing system Java is not fatal.",
            "MuseScore is optional but strongly recommended for visual validation.",
        ],
    }
    if result["ready_omr"]:
        result["status"] = "ready"
    elif music21_available and jsonschema_available:
        result["status"] = "ready_musicxml_only"
    return result


def _as_text(value: str | bytes | None) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return value


def _doctype_is_allowed(declaration: bytes) -> bool:
    """Allow only the conventional public MusicXML DTD declaration."""
    return ALLOWED_MUSICXML_DOCTYPE.fullmatch(declaration.strip()) is not None


def _scan_xml_stream(handle: Any, label: str) -> None:
    """Scan the complete bounded XML stream, retaining overlap across chunks."""
    carry = b""
    first_chunk = True
    while True:
        chunk = handle.read(XML_SCAN_CHUNK)
        if not chunk:
            break
        if b"\x00" in chunk:
            raise PipelineError(
                f"{label} contains NUL bytes or unsupported UTF-16/32 encoding; "
                "export UTF-8 MusicXML",
                EXIT_INVALID_INPUT,
            )
        if first_chunk:
            first_chunk = False
            if chunk.startswith((b"\xff\xfe", b"\xfe\xff")):
                raise PipelineError(
                    f"{label} uses UTF-16, which is rejected by the safety preflight; "
                    "export UTF-8 MusicXML",
                    EXIT_INVALID_INPUT,
                )
        data = carry + chunk
        upper = data.upper()
        if b"<!ENTITY" in upper:
            raise PipelineError(
                f"{label} contains a custom ENTITY declaration and is rejected for safety",
                EXIT_INVALID_INPUT,
            )

        scan_from = 0
        incomplete_start: int | None = None
        while True:
            start = upper.find(b"<!DOCTYPE", scan_from)
            if start < 0:
                break
            end = upper.find(b">", start)
            if end < 0:
                if len(data) - start > MAX_DOCTYPE_BYTES:
                    raise PipelineError(
                        f"{label} contains an oversized or unterminated DOCTYPE",
                        EXIT_INVALID_INPUT,
                    )
                incomplete_start = start
                break
            declaration = data[start : end + 1]
            if not _doctype_is_allowed(declaration):
                raise PipelineError(
                    f"{label} contains a nonstandard or external DOCTYPE and is rejected for safety",
                    EXIT_INVALID_INPUT,
                )
            scan_from = end + 1

        if incomplete_start is not None:
            carry = data[incomplete_start:]
        else:
            carry = data[-64:]
    if carry.upper().find(b"<!DOCTYPE") >= 0 and b">" not in carry[carry.upper().find(b"<!DOCTYPE") :]:
        raise PipelineError(f"{label} contains an unterminated DOCTYPE", EXIT_INVALID_INPUT)


def validate_xml_safety(path: Path) -> None:
    with path.open("rb") as handle:
        _scan_xml_stream(handle, "MusicXML")


def validate_mxl_safety(path: Path) -> None:
    if not zipfile.is_zipfile(path):
        raise PipelineError(".mxl input is not a valid ZIP archive", EXIT_INVALID_INPUT)
    total = 0
    with zipfile.ZipFile(path) as archive:
        infos = archive.infolist()
        if len(infos) > 256:
            raise PipelineError(".mxl contains too many archive members", EXIT_INVALID_INPUT)
        for info in infos:
            member = PurePosixPath(info.filename)
            if member.is_absolute() or ".." in member.parts or "\x00" in info.filename:
                raise PipelineError(".mxl contains an unsafe member path", EXIT_INVALID_INPUT)
            if info.flag_bits & 0x1:
                raise PipelineError("encrypted .mxl members are not accepted", EXIT_INVALID_INPUT)
            total += info.file_size
            if total > 128 * 1024 * 1024:
                raise PipelineError(".mxl expands beyond the 128 MB safety limit", EXIT_INVALID_INPUT)
            if info.compress_size and info.file_size / info.compress_size > 2500:
                raise PipelineError(".mxl has a suspicious compression ratio", EXIT_INVALID_INPUT)
            if info.filename.lower().endswith((".xml", ".musicxml")):
                try:
                    with archive.open(info, "r") as member_handle:
                        _scan_xml_stream(member_handle, f".mxl member {info.filename!r}")
                except PipelineError:
                    raise
                except (RuntimeError, zipfile.BadZipFile, EOFError, OSError) as exc:
                    raise PipelineError(
                        f".mxl member {info.filename!r} cannot be safely decompressed: {exc}",
                        EXIT_INVALID_INPUT,
                    ) from exc


def select_mxl_root_member(path: Path) -> str:
    """Resolve the score member named by META-INF/container.xml, without guessing."""
    validate_mxl_safety(path)
    with zipfile.ZipFile(path) as archive:
        infos = {info.filename: info for info in archive.infolist() if not info.is_dir()}
        container_name = next(
            (name for name in infos if name.lower() == "meta-inf/container.xml"), None
        )
        if container_name:
            try:
                container_bytes = archive.read(infos[container_name])
                container = ET.fromstring(container_bytes)
            except (RuntimeError, zipfile.BadZipFile, ET.ParseError, OSError) as exc:
                raise PipelineError(
                    f".mxl container.xml cannot be parsed safely: {exc}", EXIT_INVALID_INPUT
                ) from exc
            rootfiles = [
                element.attrib.get("full-path", "")
                for element in container.iter()
                if element.tag.rsplit("}", 1)[-1] == "rootfile"
                and element.attrib.get("full-path")
            ]
            if len(rootfiles) != 1:
                raise PipelineError(
                    ".mxl container.xml must identify exactly one score rootfile",
                    EXIT_INVALID_INPUT,
                )
            selected = rootfiles[0]
        else:
            candidates = [
                name
                for name in infos
                if not name.lower().startswith("meta-inf/")
                and name.lower().endswith((".xml", ".musicxml"))
            ]
            if len(candidates) != 1:
                raise PipelineError(
                    ".mxl without container.xml must contain exactly one non-META score XML",
                    EXIT_INVALID_INPUT,
                )
            selected = candidates[0]

        member_path = PurePosixPath(selected)
        if (
            member_path.is_absolute()
            or ".." in member_path.parts
            or selected not in infos
            or not selected.lower().endswith((".xml", ".musicxml"))
        ):
            raise PipelineError(
                f".mxl container points to an invalid score member: {selected!r}",
                EXIT_INVALID_INPUT,
            )
        return selected


def materialize_mxl_root(path: Path, target: Path) -> dict[str, str]:
    """Extract only the declared score root so the downstream parser cannot choose a decoy."""
    selected = select_mxl_root_member(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        raise PipelineError(f"refusing to replace staged MusicXML: {target}", EXIT_INVALID_INPUT)
    try:
        with zipfile.ZipFile(path) as archive, archive.open(selected, "r") as source_handle:
            with target.open("xb") as target_handle:
                shutil.copyfileobj(source_handle, target_handle, length=1024 * 1024)
    except PipelineError:
        raise
    except (RuntimeError, zipfile.BadZipFile, EOFError, OSError) as exc:
        raise PipelineError(
            f"could not extract declared .mxl score member {selected!r}: {exc}",
            EXIT_INVALID_INPUT,
        ) from exc
    validate_xml_safety(target)
    return {
        "archive_path": str(path),
        "archive_sha256": sha256_file(path),
        "selected_member": selected,
        "materialized_path": str(target),
        "materialized_sha256": sha256_file(target),
    }


def pdf_page_count(path: Path) -> int | None:
    tool = shutil.which("pdfinfo")
    if not tool:
        return None
    try:
        result = subprocess.run(
            [tool, str(path)], capture_output=True, text=True, timeout=20, check=False
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode:
        return None
    match = re.search(r"^Pages:\s+(\d+)\s*$", result.stdout, re.MULTILINE)
    return int(match.group(1)) if match else None


def validate_input(path: Path, max_pages: int) -> str:
    if not path.exists() or not path.is_file():
        raise PipelineError(f"input file does not exist: {path}", EXIT_INVALID_INPUT)
    ext = path.suffix.lower()
    size = path.stat().st_size
    if ext in SYMBOLIC_EXTENSIONS and size > 128 * 1024 * 1024:
        raise PipelineError("symbolic input exceeds the 128 MB safety limit", EXIT_INVALID_INPUT)
    if size > 1024 * 1024 * 1024:
        raise PipelineError("input exceeds the 1 GB safety limit", EXIT_INVALID_INPUT)
    if ext in AUDIO_EXTENSIONS:
        raise PipelineError(
            "audio-only transcription is outside this skill; provide a score image or MusicXML",
            EXIT_INVALID_INPUT,
        )
    if ext == ".pdf":
        count = pdf_page_count(path)
        if count is not None and count > max_pages:
            raise PipelineError(
                f"PDF has {count} pages, above --max-pages {max_pages}", EXIT_INVALID_INPUT
            )
        return "omr"
    if ext in IMAGE_EXTENSIONS:
        return "omr"
    if ext == ".mxl":
        validate_mxl_safety(path)
        return "symbolic"
    if ext in {".xml", ".musicxml"}:
        validate_xml_safety(path)
        return "symbolic"
    if ext in MUSESCORE_EXTENSIONS:
        return "musescore"
    raise PipelineError(
        f"unsupported input extension '{ext or '[none]'}'", EXIT_INVALID_INPUT
    )


def parse_page_selector(value: str | None) -> list[str]:
    if not value:
        return []
    pieces: list[str] = []
    for token in value.replace(",", " ").split():
        if not re.fullmatch(r"\d+(?:-\d+)?", token):
            raise PipelineError(
                "--pages must look like 1-3,5,8-9", EXIT_INVALID_INPUT
            )
        if "-" in token:
            start, end = map(int, token.split("-"))
            if start < 1 or end < start:
                raise PipelineError("invalid --pages range", EXIT_INVALID_INPUT)
        elif int(token) < 1:
            raise PipelineError("page numbers start at 1", EXIT_INVALID_INPUT)
        pieces.append(token)
    return pieces


def run_audiveris(
    input_path: Path,
    omr_dir: Path,
    audiveris: Path,
    timeout: int,
    page_selector: Sequence[str],
) -> list[Path]:
    omr_dir.mkdir(parents=True, exist_ok=False)
    command = [str(audiveris), "-batch", "-export", "-save", "-output", str(omr_dir)]
    if page_selector:
        command.extend(["-sheets", *page_selector])
    command.extend(["--", str(input_path.resolve())])
    started = time.monotonic()
    # Audiveris requests batch mode, but macOS Java can still initialize AppKit
    # while processing PDF images. A headless JVM avoids that registration
    # failure without changing the installed application or the parent shell.
    env = os.environ.copy()
    if platform.system() == "Darwin":
        env["JAVA_TOOL_OPTIONS"] = (
            env.get("JAVA_TOOL_OPTIONS", "") + " -Djava.awt.headless=true"
        ).strip()
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
            env=env,
        )
    except subprocess.TimeoutExpired as exc:
        log = _as_text(exc.stdout) + "\n" + _as_text(exc.stderr)
        (omr_dir / "audiveris.log").write_text(log, encoding="utf-8")
        raise PipelineError(
            f"Audiveris exceeded the {timeout}s timeout", EXIT_PROCESSING_FAILED
        ) from exc

    log_text = (
        f"command: {json.dumps(command)}\n"
        f"duration_seconds: {time.monotonic() - started:.3f}\n"
        f"returncode: {result.returncode}\n\n"
        f"STDOUT\n{result.stdout}\n\nSTDERR\n{result.stderr}\n"
    )
    (omr_dir / "audiveris.log").write_text(log_text, encoding="utf-8")
    outputs = sorted(
        {p.resolve() for pattern in ("*.mxl", "*.musicxml", "*.xml") for p in omr_dir.rglob(pattern)}
    )
    outputs = [p for p in outputs if p.name.lower() != "playlist.xml" and p.stat().st_size > 0]
    if result.returncode != 0:
        raise PipelineError(
            f"Audiveris failed with exit code {result.returncode}; see {omr_dir / 'audiveris.log'}"
        )
    if not outputs:
        raise PipelineError(
            f"Audiveris exited without a MusicXML output; see {omr_dir / 'audiveris.log'}"
        )
    for output in outputs:
        if output.suffix.lower() == ".mxl":
            validate_mxl_safety(output)
        else:
            validate_xml_safety(output)
    return outputs


def convert_musescore(input_path: Path, output_dir: Path, musescore: Path, timeout: int) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    result_path = output_dir / f"{input_path.stem}.musicxml"
    command = [str(musescore), "-o", str(result_path), str(input_path.resolve())]
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        (output_dir / "musescore-conversion.log").write_text(
            _as_text(exc.stdout) + "\n" + _as_text(exc.stderr), encoding="utf-8"
        )
        raise PipelineError(
            f"MuseScore conversion exceeded the {timeout}s timeout",
            EXIT_PROCESSING_FAILED,
        ) from exc
    (output_dir / "musescore-conversion.log").write_text(
        result.stdout + "\n" + result.stderr, encoding="utf-8"
    )
    if result.returncode or not result_path.exists() or result_path.stat().st_size == 0:
        raise PipelineError("MuseScore could not export the input as MusicXML")
    validate_xml_safety(result_path)
    return result_path


def analyze_one(
    source_path: Path,
    symbolic_path: Path,
    output_dir: Path,
    key_override: str | None,
    measure_range: tuple[int, int] | None,
    language: str,
    omr_status: str,
    pitch_state: str,
    symbolic_member: str | None = None,
) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=False)
    score, key_info, events, cadences, warnings = analyze_symbolic_score(
        symbolic_path, key_override, measure_range, omr_status, pitch_state
    )
    payload = analysis_payload(
        source_path,
        symbolic_path,
        omr_status,
        key_info,
        events,
        cadences,
        warnings,
    )
    if symbolic_member:
        payload["source"]["symbolic_member"] = symbolic_member
    write_json(payload, output_dir / "analysis.json")
    write_harmony_csv(events, output_dir / "harmony.csv")
    write_cadence_csv(cadences, output_dir / "cadences.csv")
    write_review_csv(payload["review_queue"], output_dir / "review_queue.csv")
    write_markdown(payload, output_dir / "analysis.md", language)
    normalized = output_dir / "normalized.musicxml"
    score.write("musicxml", fp=str(normalized))
    annotated = output_dir / "annotated.musicxml"
    write_annotated_musicxml(score, events, annotated)

    # A successful write is not enough; require a clean round trip.
    from music21 import converter

    reopened_normalized = converter.parse(str(normalized), forceSource=True)
    reopened_annotated = converter.parse(str(annotated), forceSource=True)
    if len(reopened_annotated.recurse().notes) == 0:
        raise PipelineError("annotated MusicXML reopened with no notes", EXIT_VALIDATION_FAILED)
    before_fingerprint = semantic_fingerprint(reopened_normalized)
    after_fingerprint = semantic_fingerprint(reopened_annotated)
    if before_fingerprint != after_fingerprint:
        raise PipelineError(
            "annotation changed note/rest timing or pitches", EXIT_VALIDATION_FAILED
        )
    payload["validation"] = {
        "annotated_musicxml_reparsed": True,
        "annotated_note_or_chord_count": len(reopened_annotated.recurse().notes),
        "semantic_fingerprint_match": True,
        "semantic_fingerprint": before_fingerprint,
    }
    write_json(payload, output_dir / "analysis.json")
    return payload


def write_multi_index(
    source: Path, output: Path, units: Sequence[tuple[Path, Path, dict[str, Any]]], language: str
) -> None:
    manifest = {
        "schema_version": "1.0",
        "analysis_version": ANALYSIS_VERSION,
        "source": {"path": str(source.resolve()), "sha256": sha256_file(source)},
        "status": "review_required",
        "units": [
            {
                "symbolic_path": str(symbolic),
                "output_path": str(unit_dir),
                "summary": payload["summary"],
                "key": payload["key"],
                **(
                    {"symbolic_member": payload["source"]["symbolic_member"]}
                    if payload["source"].get("symbolic_member")
                    else {}
                ),
            }
            for symbolic, unit_dir, payload in units
        ],
    }
    write_json(manifest, output / "analysis-index.json")
    heading = "# 多單元樂譜分析 / Multi-unit score analysis" if language == "bilingual" else (
        "# 多單元樂譜分析" if language == "zh-Hant" else "# Multi-unit score analysis"
    )
    lines = [heading, "", "Each MusicXML unit was analyzed independently.", ""]
    for index, (symbolic, unit_dir, payload) in enumerate(units, start=1):
        lines.append(
            f"- Unit {index}: `{symbolic.name}` -> `{unit_dir.name}/analysis.md`; "
            f"key {payload['key']['label']}, {payload['summary']['cadence_candidates']} cadence candidate(s)."
        )
    (output / "analysis-index.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_prerequisites_report(
    source: Path,
    output: Path,
    input_kind: str,
    readiness: dict[str, Any],
    missing: Sequence[str],
    language: str,
) -> None:
    """Create an honest, actionable run record when local dependencies are absent."""
    output.mkdir(parents=True, exist_ok=False)
    source_record = {"path": str(source), "sha256": sha256_file(source)}
    payload = {
        "schema_version": "1.0",
        "analysis_version": ANALYSIS_VERSION,
        "status": "prerequisites_missing",
        "input_kind": input_kind,
        "source": source_record,
        "missing": list(missing),
        "dependencies": readiness["dependencies"],
        "analysis_created": False,
        "next_actions": [
            "Create an isolated Python environment and install requirements.txt"
            if "music21" in missing or "jsonschema" in missing
            else None,
            "Install/approve the official Audiveris desktop app, then rerun --doctor"
            if "Audiveris" in missing
            else None,
            "Install MuseScore or provide MusicXML directly"
            if "MuseScore CLI" in missing
            else None,
        ],
    }
    payload["next_actions"] = [item for item in payload["next_actions"] if item]
    write_json(payload, output / "prerequisites.json")
    write_json(
        {
            "schema_version": "1.0",
            "analysis_version": ANALYSIS_VERSION,
            "source": source_record,
            "status": "prerequisites_missing",
            "omr_status": "not_started",
            "missing": list(missing),
            "analysis_created": False,
        },
        output / "manifest.json",
    )
    title = (
        "# 先決條件尚未齊備 / Prerequisites missing"
        if language == "bilingual"
        else ("# 先決條件尚未齊備" if language == "zh-Hant" else "# Prerequisites missing")
    )
    lines = [
        title,
        "",
        "No notes, chords, or cadence labels were invented. / 未有虛構任何音符、和弦或終止式。"
        if language == "bilingual"
        else (
            "未有虛構任何音符、和弦或終止式。"
            if language == "zh-Hant"
            else "No notes, chords, or cadence labels were invented."
        ),
        "",
        "## Missing",
        "",
        *[f"- {item}" for item in missing],
        "",
        "## Next actions",
        "",
        *[f"- {item}" for item in payload["next_actions"]],
        "",
        "Run `score_harmony.py --doctor` after resolving the items above.",
        "",
    ]
    (output / "prerequisites.md").write_text("\n".join(lines), encoding="utf-8")


def write_json_atomic(payload: dict[str, Any], output_path: Path) -> None:
    temporary = output_path.with_name(output_path.name + ".tmp")
    write_json(payload, temporary)
    temporary.replace(output_path)


def unit_records(
    units: Sequence[tuple[Path, Path, dict[str, Any]]]
) -> list[dict[str, Any]]:
    return [
        {
            "symbolic_path": str(symbolic),
            "symbolic_sha256": sha256_file(symbolic),
            "analysis_path": str(unit_dir),
            "pipeline_status": payload["status"]["pipeline"],
            **(
                {"symbolic_member": payload["source"]["symbolic_member"]}
                if payload["source"].get("symbolic_member")
                else {}
            ),
        }
        for symbolic, unit_dir, payload in units
    ]


def write_failure_report(
    output: Path,
    base_manifest: dict[str, Any],
    error: PipelineError,
    omr_status: str,
    units: Sequence[tuple[Path, Path, dict[str, Any]]],
) -> None:
    if error.exit_code == EXIT_VALIDATION_FAILED:
        state = "validation_failed"
    elif error.exit_code == EXIT_INVALID_INPUT:
        state = "invalid_input"
    else:
        state = "processing_failed"
    failure = {
        "schema_version": "1.0",
        "status": state,
        "exit_code": error.exit_code,
        "message": str(error)[:4000],
        "omr_status": omr_status,
        "completed_units": unit_records(units),
        "partial_outputs_preserved": True,
    }
    write_json_atomic(failure, output / "failure.json")
    manifest = {
        **base_manifest,
        "status": state,
        "omr_status": omr_status,
        "units": unit_records(units),
        "failure": {
            "exit_code": error.exit_code,
            "message": str(error)[:4000],
            "receipt": str(output / "failure.json"),
        },
    }
    write_json_atomic(manifest, output / "manifest.json")
    (output / "failure.md").write_text(
        "\n".join(
            [
                "# Pipeline failure",
                "",
                f"- Status: **{state}**",
                f"- Exit code: `{error.exit_code}`",
                f"- OMR status: **{omr_status}**",
                f"- Completed analysis units: **{len(units)}**",
                "",
                str(error),
                "",
                "Partial files and logs were preserved for diagnosis; they are not a completed analysis.",
                "",
            ]
        ),
        encoding="utf-8",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Convert printed scores to MusicXML and produce cautious harmony/cadence analysis."
    )
    parser.add_argument("input", nargs="?", help="PDF/image, MusicXML/MXL, or MuseScore file")
    parser.add_argument("-o", "--output", help="new output directory (must not already exist)")
    parser.add_argument("--doctor", action="store_true", help="print dependency readiness as JSON")
    parser.add_argument("--key", help="analysis key, e.g. 'C major' or 'c minor'")
    parser.add_argument("--measures", help="measure range, e.g. 12-28")
    parser.add_argument("--pages", help="Audiveris sheet selection, e.g. 1-3,5")
    parser.add_argument(
        "--pitch-state",
        choices=("auto", "written", "sounding"),
        default="auto",
        help="interpret imported pitches before normalization to concert pitch",
    )
    parser.add_argument(
        "--language", choices=("en", "zh-Hant", "bilingual"), default="bilingual"
    )
    parser.add_argument("--audiveris-bin", help="path to Audiveris executable")
    parser.add_argument("--musescore-bin", help="path to MuseScore CLI executable")
    parser.add_argument("--timeout", type=int, default=1800, help="subprocess timeout in seconds")
    parser.add_argument("--max-pages", type=int, default=200, help="PDF safety page limit")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.doctor:
        print(json.dumps(doctor(args.audiveris_bin, args.musescore_bin), indent=2, sort_keys=True))
        return EXIT_OK
    if not args.input:
        raise PipelineError("INPUT is required unless --doctor is used", EXIT_INVALID_INPUT)
    if not args.output:
        raise PipelineError("--output is required", EXIT_INVALID_INPUT)
    if args.timeout < 10:
        raise PipelineError("--timeout must be at least 10 seconds", EXIT_INVALID_INPUT)
    if args.max_pages < 1:
        raise PipelineError("--max-pages must be at least 1", EXIT_INVALID_INPUT)

    source = Path(args.input).expanduser().resolve()
    output = Path(args.output).expanduser().resolve()
    if output.exists():
        raise PipelineError(
            f"output directory already exists; choose a new path: {output}", EXIT_INVALID_INPUT
        )
    kind = validate_input(source, args.max_pages)
    measures = parse_measure_range(args.measures)
    pages = parse_page_selector(args.pages)
    readiness = doctor(args.audiveris_bin, args.musescore_bin)
    missing: list[str] = []
    if not readiness["dependencies"]["music21"]["available"]:
        missing.append("music21")
    if not readiness["dependencies"]["jsonschema"]["available"]:
        missing.append("jsonschema")
    if kind == "omr" and not readiness["dependencies"]["audiveris"]["available"]:
        missing.append("Audiveris")
    if kind == "musescore" and not find_musescore(args.musescore_bin):
        missing.append("MuseScore CLI")
    if missing:
        write_prerequisites_report(source, output, kind, readiness, missing, args.language)
        raise PipelineError(
            f"missing prerequisite(s): {', '.join(missing)}; see {output / 'prerequisites.md'}",
            EXIT_PREREQUISITES,
        )

    output.mkdir(parents=True, exist_ok=False)
    base_manifest = {
        "schema_version": "1.0",
        "analysis_version": ANALYSIS_VERSION,
        "source": {"path": str(source), "sha256": sha256_file(source)},
        "arguments": {
            "key": args.key,
            "measures": args.measures,
            "pages": args.pages,
            "language": args.language,
            "pitch_state": args.pitch_state,
            "max_pages": args.max_pages,
        },
        "dependencies": readiness["dependencies"],
    }
    write_json_atomic(
        {**base_manifest, "status": "running", "omr_status": "not_started", "units": []},
        output / "manifest.json",
    )

    units: list[tuple[Path, Path, dict[str, Any]]] = []
    omr_status = "not_required"
    try:
        symbolic_outputs: list[Path]
        if kind == "symbolic":
            symbolic_outputs = [source]
        elif kind == "musescore":
            musescore = find_musescore(args.musescore_bin)
            if not musescore:  # guarded above; retain a defensive check for races
                raise PipelineError(
                    "MuseScore CLI disappeared after preflight", EXIT_PROCESSING_FAILED
                )
            symbolic_outputs = [
                convert_musescore(source, output / "conversion", musescore, args.timeout)
            ]
        else:
            audiveris = find_audiveris(args.audiveris_bin)
            if not audiveris or not readiness["ready_omr"]:  # guarded above
                raise PipelineError(
                    "Audiveris disappeared after preflight; run --doctor",
                    EXIT_PROCESSING_FAILED,
                )
            omr_status = "started_unfinished"
            symbolic_outputs = run_audiveris(
                source, output / "omr", audiveris, args.timeout, pages
            )
            omr_status = "completed_unchecked"

        symbolic_members: dict[Path, str] = {}
        mxl_selections: list[dict[str, str]] = []
        materialized_outputs: list[Path] = []
        for index, symbolic in enumerate(symbolic_outputs, start=1):
            if symbolic.suffix.lower() != ".mxl":
                materialized_outputs.append(symbolic)
                continue
            staged = output / "symbolic-input" / f"unit-{index:02d}.musicxml"
            selection = materialize_mxl_root(symbolic, staged)
            resolved_staged = staged.resolve()
            materialized_outputs.append(resolved_staged)
            symbolic_members[resolved_staged] = selection["selected_member"]
            mxl_selections.append(selection)
        symbolic_outputs = materialized_outputs
        if mxl_selections:
            write_json_atomic(
                {"schema_version": "1.0", "selections": mxl_selections},
                output / "mxl-selection.json",
            )

        if len(symbolic_outputs) == 1:
            unit_dir = output / "analysis"
            payload = analyze_one(
                source,
                symbolic_outputs[0],
                unit_dir,
                args.key,
                measures,
                args.language,
                omr_status,
                args.pitch_state,
                symbolic_members.get(symbolic_outputs[0].resolve()),
            )
            units.append((symbolic_outputs[0], unit_dir, payload))
        else:
            for index, symbolic in enumerate(symbolic_outputs, start=1):
                unit_dir = output / f"analysis-unit-{index:02d}"
                payload = analyze_one(
                    source,
                    symbolic,
                    unit_dir,
                    args.key,
                    measures,
                    args.language,
                    omr_status,
                    args.pitch_state,
                    symbolic_members.get(symbolic.resolve()),
                )
                units.append((symbolic, unit_dir, payload))
            write_multi_index(source, output, units, args.language)
    except PipelineError as exc:
        write_failure_report(output, base_manifest, exc, omr_status, units)
        raise
    except AnalysisScopeError as exc:
        wrapped = PipelineError(str(exc), EXIT_INVALID_INPUT)
        write_failure_report(output, base_manifest, wrapped, omr_status, units)
        raise wrapped from exc
    except Exception as exc:
        wrapped = PipelineError(
            f"symbolic processing failed ({type(exc).__name__}): {exc}",
            EXIT_PROCESSING_FAILED,
        )
        write_failure_report(output, base_manifest, wrapped, omr_status, units)
        raise wrapped from exc

    review_required = omr_status != "not_required" or any(
        payload["status"]["pipeline"] == "review_required" for _, _, payload in units
    )
    manifest = {
        **base_manifest,
        "status": "review_required" if review_required else "complete_symbolic",
        "omr_status": omr_status,
        "units": unit_records(units),
    }
    write_json_atomic(manifest, output / "manifest.json")
    print(json.dumps({"status": manifest["status"], "output": str(output)}, indent=2))
    return EXIT_REVIEW_REQUIRED if review_required else EXIT_OK


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except PipelineError as exc:
        print(json.dumps({"status": "error", "message": str(exc), "exit_code": exc.exit_code}), file=sys.stderr)
        raise SystemExit(exc.exit_code)
    except (ValueError, OSError, zipfile.BadZipFile) as exc:
        print(json.dumps({"status": "error", "message": str(exc), "exit_code": EXIT_INVALID_INPUT}), file=sys.stderr)
        raise SystemExit(EXIT_INVALID_INPUT)
