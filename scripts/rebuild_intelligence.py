#!/usr/bin/env python3
"""Synchronize manifest/schema with structured SQLite intelligence without deleting structured links."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from intelligence_store import rebuild_index


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Synchronize Caplin & Theory Pedagogy manifest/schema without deleting structured intelligence."
    )
    parser.add_argument("--store")
    args = parser.parse_args()
    print(json.dumps(rebuild_index(args.store), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
