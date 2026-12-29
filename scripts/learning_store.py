#!/usr/bin/env python3
"""Persistent, provenance-aware unified learning store for Caplin & Theory Pedagogy Studio."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable
from xml.etree import ElementTree

TEXT_SUFFIXES = {".txt", ".md", ".markdown", ".csv", ".tsv"}
AUDIO_VIDEO_SUFFIXES = {".m4a", ".mp3", ".wav", ".aac", ".flac", ".mp4", ".mov", ".mkv", ".webm"}


def default_store_root(domain: str | None = None) -> Path:
    if domain == "caplin":
        configured = os.environ.get("CAPLIN_TUTOR_STORE")
        return Path(configured).expanduser() if configured else Path.home() / ".local/share/caplin-form-tutor"
    if domain == "pedagogy":
        configured = os.environ.get("THEORY_PEDAGOGY_STORE")
        return Path(configured).expanduser() if configured else Path.home() / ".local/share/theory-pedagogy-assistant"
    for env_key in ("CAPLIN_PEDAGOGY_STUDIO_STORE", "THEORY_PEDAGOGY_STORE", "CAPLIN_TUTOR_STORE"):
        configured = os.environ.get(env_key)
        if configured:
            return Path(configured).expanduser()
    return Path.home() / ".local/share/caplin-theory-pedagogy-studio"


def default_all_store_roots(domain: str = "all") -> list[Path]:
    if domain == "caplin":
        return [default_store_root("caplin")]
    if domain == "pedagogy":
        return [default_store_root("pedagogy")]
    candidates = [
        default_store_root(None),
        Path.home() / ".local/share/theory-pedagogy-assistant",
        Path.home() / ".local/share/caplin-form-tutor",
    ]
    seen: list[Path] = []
    for p in candidates:
        rp = p.expanduser()
        if rp not in seen:
            seen.append(rp)
    return seen


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _slug(text: str) -> str:
    value = re.sub(r"[^a-zA-Z0-9\u3400-\u9fff]+", "-", text.strip().lower()).strip("-")
    return value[:72] or "resource"


def load_manifest(store_root: Path | str | None = None) -> Iterable[dict]:
    root = Path(store_root).expanduser() if store_root is not None else default_store_root()
    manifest = root / "manifest.jsonl"
    if not manifest.exists():
        return []
    rows = []
    for line in manifest.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def _extract_docx_text(source: Path) -> str | None:
    try:
        with zipfile.ZipFile(source) as archive:
            xml = archive.read("word/document.xml")
        doc = ElementTree.fromstring(xml)
        ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
        paras = []
        for para in doc.findall(".//w:p", ns):
            parts = [n.text or "" for n in para.findall(".//w:t", ns)]
            if parts:
                paras.append("".join(parts))
        text = "\n".join(paras).strip()
        return text or None
    except Exception:
        return None


def _extract_text(source: Path, extracted_text: str | None) -> tuple[str | None, str]:
    if extracted_text is not None:
        return extracted_text, "ready"
    suffix = source.suffix.lower()
    if suffix in TEXT_SUFFIXES:
        return source.read_text(encoding="utf-8", errors="replace"), "ready"
    if suffix == ".docx":
        text = _extract_docx_text(source)
        return (text, "ready") if text else (None, "pending_extraction")
    if suffix == ".pdf":
        tool = shutil.which("pdftotext")
        if tool:
            result = subprocess.run([tool, str(source), "-"], capture_output=True, text=True)
            if result.returncode == 0 and result.stdout.strip():
                return result.stdout, "ready"
        return None, "pending_extraction"
    if suffix in AUDIO_VIDEO_SUFFIXES:
        return None, "pending_transcription"
    return None, "pending_extraction"


def _write_receipt(root: Path, record: dict) -> None:
    receipts = root / "receipts"
    receipts.mkdir(parents=True, exist_ok=True)
    path = receipts / (record["resource_id"] + ".md")
    metadata = record.get("metadata") or {}
    lines = [
        "# Ingestion receipt — " + record["title"],
        "",
        "- Resource ID: " + record["resource_id"],
        "- Version: " + str(record["version"]),
        "- Status: " + record["status"],
        "- Source type: " + record["source_type"],
        "- Authority: " + record["authority"],
        "- SHA-256: " + record["sha256"],
        "- Original: " + record["source_path"],
        "- Archived source: " + record["archived_source"],
        "- Derived text: " + (record.get("derived_path") or "none"),
    ]
    for key, value in sorted(metadata.items()):
        lines.append(f"- {key}: {value}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def ingest_resource(
    source_path: Path | str,
    title: str,
    source_type: str,
    authority: str,
    extracted_text: str | None = None,
    store_root: Path | str | None = None,
    metadata: dict | None = None,
    domain: str | None = None,
) -> dict:
    source = Path(source_path).expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(source)
    root = Path(store_root).expanduser() if store_root is not None else default_store_root(domain)
    root.mkdir(parents=True, exist_ok=True)
    records = list(load_manifest(root))
    checksum = _sha256(source)
    for record in records:
        if record.get("sha256") == checksum:
            return record
    same_title = [r for r in records if r.get("title", "").casefold() == title.casefold()]
    version = max((int(r.get("version", 0)) for r in same_title), default=0) + 1
    resource_id = f"{_slug(title)}-v{version}-{checksum[:10]}"
    sources = root / "sources"
    sources.mkdir(parents=True, exist_ok=True)
    archived = sources / f"{checksum[:12]}-{source.name}"
    if not archived.exists():
        shutil.copy2(source, archived)
    text, status = _extract_text(source, extracted_text)
    derived_path = None
    if text is not None:
        derived = root / "derived"
        derived.mkdir(parents=True, exist_ok=True)
        derived_file = derived / (resource_id + ".md")
        header = [
            "# " + title,
            "",
            "- Resource ID: " + resource_id,
            "- Source type: " + source_type,
            "- Authority: " + authority,
            "- Version: " + str(version),
            "- Original source: " + str(source),
            "",
            "## Searchable content",
            "",
        ]
        derived_file.write_text("\n".join(header) + text.strip() + "\n", encoding="utf-8")
        derived_path = str(derived_file)
    record = {
        "resource_id": resource_id,
        "title": title,
        "version": version,
        "source_type": source_type,
        "authority": authority,
        "status": status,
        "sha256": checksum,
        "source_path": str(source),
        "archived_source": str(archived),
        "derived_path": derived_path,
        "metadata": metadata or {},
        "ingested_at": datetime.now(timezone.utc).isoformat(),
    }
    with (root / "manifest.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    _write_receipt(root, record)
    return record


def _iter_single_store(root: Path):
    records = [r for r in load_manifest(root) if r.get("status") == "ready" and r.get("derived_path")]
    latest: dict[str, int] = {}
    for record in records:
        latest[record["title"]] = max(latest.get(record["title"], 0), int(record["version"]))
    for record in records:
        path = Path(record["derived_path"])
        if not path.exists():
            path = root / "derived" / path.name
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        body = text.split("## Searchable content", 1)[-1].strip()
        if not body:
            continue
        newest = latest[record["title"]]
        superseded = f" — SUPERSEDED by v{newest}" if int(record["version"]) < newest else ""
        yield {
            "path": path,
            "line": 1,
            "heading": f"{record['title']} [v{record['version']}; {record['source_type']}; {record['authority']}]{superseded}",
            "text": body,
            "superseded": bool(superseded),
            "resource_id": record["resource_id"],
            "source_type": record["source_type"],
            "authority": record["authority"],
            "metadata": record.get("metadata") or {},
        }


def iter_learned_passages(store_root: Path | str | None = None, domain: str = "all"):
    if store_root is not None:
        yield from _iter_single_store(Path(store_root).expanduser())
        return
    seen_ids: set[str] = set()
    for root in default_all_store_roots(domain):
        if not (root / "manifest.jsonl").exists():
            continue
        for item in _iter_single_store(root):
            rid = item["resource_id"]
            if rid in seen_ids:
                continue
            seen_ids.add(rid)
            yield item
