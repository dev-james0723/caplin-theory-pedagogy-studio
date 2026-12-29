#!/usr/bin/env python3
"""Unified search across bundled Caplin knowledge maps, Theory Pedagogy private KB, and learned resources."""
from __future__ import annotations

import argparse
import functools
import importlib.util
import os
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
REFERENCES = SKILL_ROOT / "references"


def default_kb_root() -> Path:
    configured = os.environ.get("THEORY_PEDAGOGY_KB")
    if configured:
        return Path(configured).expanduser()
    for cand in (
        Path.home() / ".agents/skills/theory-pedagogy-assistant-private-kb",
        Path.home() / ".codex/skills/theory-pedagogy-assistant-private-kb",
        SKILL_ROOT.parent.parent / "private-course-kb",
    ):
        if cand.exists():
            return cand
    return Path.home() / ".codex/skills/theory-pedagogy-assistant-private-kb"


def _load_learning_store():
    path = Path(__file__).with_name("learning_store.py")
    spec = importlib.util.spec_from_file_location("unified_learning_store", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@dataclass
class Passage:
    path: Path
    line: int
    heading: str
    text: str
    score: int = 0
    authority: str = ""


def normalize(text: str) -> str:
    return unicodedata.normalize("NFKC", text).casefold()


def terms_for(query: str) -> list[str]:
    normalized = normalize(query).strip()
    tokens = [
        t
        for t in re.findall(r"[\w'’-]+|[\u3400-\u9fff]+", normalized)
        if not t.isdecimal() and len(t) > 1
    ]
    return list(dict.fromkeys([normalized, *tokens]))


@functools.lru_cache(maxsize=256)
def _word_pattern(term: str):
    if re.fullmatch(r"[\w'’ -]+", term) and not re.search(r"[\u3400-\u9fff]", term):
        return re.compile(r"(?<!\w)" + re.escape(term) + r"(?!\w)")
    return None


def _count(haystack: str, term: str) -> int:
    if term not in haystack:
        return 0
    pattern = _word_pattern(term)
    return len(pattern.findall(haystack)) if pattern else haystack.count(term)


def caplin_reference_files() -> list[Path]:
    patterns = (
        "knowledge-pages-*.md",
        "sentence-period-decision-guide.md",
        "score-analysis-protocol.md",
        "terminology-zh-hant.md",
        "source-provenance.md",
    )
    files: set[Path] = set()
    for pattern in patterns:
        files.update(REFERENCES.glob(pattern))
    return sorted(files)


def kb_reference_files(kb_root=None) -> list[Path]:
    root = Path(kb_root).expanduser() if kb_root else default_kb_root()
    if not root.exists():
        return []
    files: list[Path] = []
    for pattern in ("*.md", "*.txt"):
        files.extend(root.rglob(pattern))
    return sorted({p for p in files if p.is_file()})


def reference_files(kb_root=None, domain: str = "all") -> list[Path]:
    out: list[Path] = []
    if domain in ("all", "caplin") and kb_root is None:
        out.extend(caplin_reference_files())
    if domain in ("all", "pedagogy"):
        out.extend(kb_reference_files(kb_root))
    return sorted(set(out))


def passages(path: Path, authority: str = "", split_lists: bool = False) -> list[Passage]:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    output: list[Passage] = []
    heading = "(document start)"
    block: list[str] = []
    block_line = 1

    def flush() -> None:
        nonlocal block
        text = " ".join(x.strip() for x in block if x.strip())
        if text:
            output.append(Passage(path, block_line, heading, text, authority=authority))
        block = []

    for number, line in enumerate(lines, 1):
        if line.startswith("#"):
            flush()
            heading = line.lstrip("#").strip()
            block_line = number
            block = [line]
        elif split_lists and (line.startswith("- ") or re.match(r"^\d+\.\s", line)) and block:
            flush()
            block_line = number
            block = [line]
        elif not line.strip():
            flush()
            block_line = number + 1
        else:
            if not block:
                block_line = number
            block.append(line)
    flush()
    return output


def _authority_for_path(path: Path) -> str:
    low = str(path).casefold()
    if "/transcripts/" in low:
        return "instructor"
    if "/course-material-notes/" in low or path.name in {
        "COURSE_OVERVIEW.md",
        "ASSIGNMENTS_AND_SOURCE_CONFLICTS.md",
        "CANVAS_CAPTURE.md",
    }:
        return "official-course-material"
    if "/research/" in low:
        return "external-research"
    return "course-material"


def rank(query: str, learned_store=None, kb_root=None, domain: str = "all") -> list[Passage]:
    needles = terms_for(query)
    candidates: list[Passage] = []

    if domain in ("all", "caplin") and kb_root is None:
        for path in caplin_reference_files():
            candidates.extend(passages(path, authority="reference-theory", split_lists=True))

    if domain in ("all", "pedagogy") and (kb_root is not None or learned_store is None):
        for path in kb_reference_files(kb_root):
            candidates.extend(passages(path, _authority_for_path(path), split_lists=False))

    try:
        learning = _load_learning_store()
        for item in learning.iter_learned_passages(learned_store, domain=domain):
            candidates.append(
                Passage(
                    Path(item["path"]),
                    item["line"],
                    item["heading"],
                    item["text"],
                    authority=item.get("authority", ""),
                )
            )
    except FileNotFoundError:
        pass

    ranked: list[Passage] = []
    for passage in candidates:
        haystack = normalize(f"{passage.heading}\n{passage.text}")
        heading = normalize(passage.heading)
        counts = [_count(haystack, n) for n in needles]
        if not any(counts):
            continue
        covered = sum(1 for c in counts[1:] if c)
        score = (
            100 * counts[0]
            + 30 * covered
            + sum(min(c, 3) for c in counts[1:])
            + 3 * sum(min(_count(heading, t), 3) for t in needles)
        )
        score += {
            "instructor": 40,
            "official-course-material": 30,
            "course-material": 20,
            "reference-theory": 10,
            "external-research": 5,
            "student": 0,
            "ai-synthesis": -10,
        }.get(normalize(passage.authority), 0)
        if "retrieval keyword" in heading:
            score -= 1000
        if "SUPERSEDED by v" in passage.heading:
            score -= 60
        passage.score = score
        ranked.append(passage)
    return sorted(ranked, key=lambda x: (-x.score, str(x.path), x.line))


def main() -> int:
    p = argparse.ArgumentParser(
        description="Search Caplin knowledge maps, Theory Pedagogy private KB, and learned resources."
    )
    p.add_argument("query", nargs="?")
    p.add_argument("--limit", type=int, default=8)
    p.add_argument("--store")
    p.add_argument("--kb")
    p.add_argument("--domain", choices=["all", "caplin", "pedagogy"], default="all")
    p.add_argument("--list-files", action="store_true")
    a = p.parse_args()
    if a.list_files:
        for path in reference_files(a.kb, domain=a.domain):
            try:
                print(path.relative_to(SKILL_ROOT))
            except ValueError:
                print(path)
        return 0
    if not a.query:
        p.error("provide a search phrase or use --list-files")
    if a.limit < 1:
        p.error("--limit must be at least 1")
    results = rank(a.query, a.store, a.kb, domain=a.domain)[: a.limit]
    if not results:
        print(f"No results for: {a.query}")
        return 1
    for i, r in enumerate(results, 1):
        try:
            loc = r.path.relative_to(SKILL_ROOT)
        except ValueError:
            loc = r.path
        excerpt = re.sub(r"\s+", " ", r.text)
        if len(excerpt) > 520:
            excerpt = excerpt[:517].rstrip() + "..."
        auth_tag = f" | authority={r.authority}" if r.authority else ""
        print(f"[{i}] {loc}:{r.line} | {r.heading}{auth_tag} | score={r.score}")
        print(excerpt)
        print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
