#!/usr/bin/env python3
"""CLI for adding private course or repertoire material to the unified learning store."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from learning_store import ingest_resource


def main() -> int:
    parser = argparse.ArgumentParser(description="Ingest a form-analysis or Theory Pedagogy learning resource.")
    parser.add_argument("source", help="path to the source file")
    parser.add_argument("--title", required=True, help="logical resource title")
    parser.add_argument("--source-type", default="course-material")
    parser.add_argument("--authority", default="course-material")
    parser.add_argument("--domain", choices=["studio", "form", "pedagogy"], default="studio")
    parser.add_argument("--text-file", help="optional transcript/extracted text file")
    parser.add_argument("--store", help="override persistent store path")
    parser.add_argument("--course-date", help="optional course date metadata")
    parser.add_argument("--metadata", action="append", default=[], help="KEY=VALUE metadata pair")
    args = parser.parse_args()

    extracted = Path(args.text_file).expanduser().read_text(encoding="utf-8") if args.text_file else None
    meta: dict[str, str] = {}
    if args.course_date:
        meta["course_date"] = args.course_date
    for item in args.metadata:
        if "=" in item:
            k, v = item.split("=", 1)
            meta[k.strip()] = v.strip()

    domain = None if args.domain == "studio" else args.domain
    record = ingest_resource(
        args.source,
        title=args.title,
        source_type=args.source_type,
        authority=args.authority,
        extracted_text=extracted,
        store_root=args.store,
        metadata=meta,
        domain=domain,
    )
    print(json.dumps(record, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
