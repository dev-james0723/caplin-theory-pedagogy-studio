#!/usr/bin/env python3
"""Validate a score-harmony-analyzer output directory."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any

from analysis_core import semantic_fingerprint
from analysis_core import sha256_file


SCHEMA = Path(__file__).resolve().parents[1] / "assets" / "analysis.schema.json"


def check(condition: bool, text: str, evidence: str) -> dict[str, Any]:
    return {"text": text, "passed": bool(condition), "evidence": evidence}


def read_csv_ids(path: Path, field: str) -> set[str]:
    with path.open(newline="", encoding="utf-8") as handle:
        return {row[field] for row in csv.DictReader(handle) if row.get(field)}


def validate_unit(unit: Path) -> dict[str, Any]:
    from music21 import converter
    from jsonschema import Draft202012Validator

    expected = [
        "analysis.json",
        "analysis.md",
        "harmony.csv",
        "cadences.csv",
        "review_queue.csv",
        "normalized.musicxml",
        "annotated.musicxml",
    ]
    checks: list[dict[str, Any]] = []
    for name in expected:
        path = unit / name
        checks.append(check(path.is_file() and path.stat().st_size > 0, f"{name} exists", str(path)))
    if not all(item["passed"] for item in checks):
        return {"unit": str(unit), "passed": False, "checks": checks}

    try:
        payload = json.loads((unit / "analysis.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        checks.append(check(False, "analysis JSON parses", str(exc)))
        return {"unit": str(unit), "passed": False, "checks": checks}
    required = {
        "schema_version",
        "analysis_version",
        "source",
        "status",
        "key",
        "summary",
        "harmonic_events",
        "cadence_candidates",
        "review_queue",
    }
    checks.append(
        check(required.issubset(payload), "analysis JSON has required top-level keys", str(sorted(payload)))
    )
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    schema_errors = sorted(
        Draft202012Validator(schema).iter_errors(payload), key=lambda item: list(item.path)
    )
    checks.append(
        check(
            not schema_errors,
            "analysis JSON satisfies analysis.schema.json",
            "valid" if not schema_errors else "; ".join(error.message for error in schema_errors[:5]),
        )
    )
    if not required.issubset(payload) or schema_errors:
        return {"unit": str(unit), "passed": False, "checks": checks}

    harmony_sequence = [event["event_id"] for event in payload["harmonic_events"]]
    json_harmony = set(harmony_sequence)
    csv_harmony = read_csv_ids(unit / "harmony.csv", "event_id")
    checks.append(
        check(
            len(json_harmony) == len(harmony_sequence),
            "harmonic event IDs are unique",
            f"{len(json_harmony)} unique of {len(harmony_sequence)}",
        )
    )
    checks.append(
        check(json_harmony == csv_harmony, "JSON and harmony CSV event IDs agree", f"{len(json_harmony)} IDs")
    )
    cadence_sequence = [event["cadence_id"] for event in payload["cadence_candidates"]]
    json_cadences = set(cadence_sequence)
    csv_cadences = read_csv_ids(unit / "cadences.csv", "cadence_id")
    checks.append(
        check(
            len(json_cadences) == len(cadence_sequence),
            "cadence IDs are unique",
            f"{len(json_cadences)} unique of {len(cadence_sequence)}",
        )
    )
    checks.append(
        check(json_cadences == csv_cadences, "JSON and cadence CSV IDs agree", f"{len(json_cadences)} IDs")
    )
    json_review = {item["item_id"] for item in payload["review_queue"]}
    csv_review = read_csv_ids(unit / "review_queue.csv", "item_id")
    checks.append(
        check(
            json_review == csv_review,
            "JSON and review-queue CSV item IDs agree",
            f"{len(json_review)} IDs",
        )
    )
    symbolic = Path(payload["source"]["symbolic_path"])
    if symbolic.is_file():
        actual_symbolic_hash = sha256_file(symbolic)
        checks.append(
            check(
                actual_symbolic_hash == payload["source"]["symbolic_sha256"],
                "symbolic source hash matches",
                actual_symbolic_hash,
            )
        )
    if payload["status"]["omr"] != "not_required" and not payload["status"]["human_verified"]:
        provisional = all(
            item.get("decision_status") != "confirmed" for item in payload["cadence_candidates"]
        )
        checks.append(
            check(provisional, "unchecked OMR has no confirmed cadence labels", payload["status"]["omr"])
        )

    normalized = converter.parse(str(unit / "normalized.musicxml"), forceSource=True)
    annotated = converter.parse(str(unit / "annotated.musicxml"), forceSource=True)
    before = semantic_fingerprint(normalized)
    after = semantic_fingerprint(annotated)
    checks.append(check(before == after, "annotation preserves note/rest semantics", before))
    recorded_fingerprint = payload.get("validation", {}).get("semantic_fingerprint")
    checks.append(
        check(
            bool(recorded_fingerprint) and before == recorded_fingerprint,
            "normalized MusicXML matches the recorded analysis fingerprint",
            f"recorded={recorded_fingerprint}; current={before}",
        )
    )
    checks.append(
        check(
            bool(recorded_fingerprint) and after == recorded_fingerprint,
            "annotated MusicXML matches the recorded analysis fingerprint",
            f"recorded={recorded_fingerprint}; current={after}",
        )
    )
    checks.append(
        check(len(annotated.recurse().notes) > 0, "annotated MusicXML reparses with notes", str(len(annotated.recurse().notes)))
    )
    return {"unit": str(unit), "passed": all(item["passed"] for item in checks), "checks": checks}


def discover_units(run: Path) -> list[Path]:
    if (run / "analysis.json").is_file():
        return [run]
    units: list[Path] = []
    if (run / "analysis" / "analysis.json").is_file():
        units.append(run / "analysis")
    units.extend(sorted(path for path in run.glob("analysis-unit-*") if (path / "analysis.json").is_file()))
    return units


def validate_manifest(run: Path) -> list[dict[str, Any]]:
    manifest_path = run / "manifest.json"
    if not manifest_path.is_file():
        return [check(False, "root manifest exists", str(manifest_path))]
    try:
        payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [check(False, "root manifest parses", str(exc))]
    checks = [
        check(
            payload.get("status") in {"complete_symbolic", "review_required"},
            "manifest has a completed/reviewable state",
            str(payload.get("status")),
        ),
        check(bool(payload.get("units")), "manifest records analysis units", str(len(payload.get("units", [])))),
    ]
    unit_paths: list[str] = []
    for index, unit in enumerate(payload.get("units", []), start=1):
        symbolic_path = Path(str(unit.get("symbolic_path", "")))
        analysis_path = Path(str(unit.get("analysis_path", "")))
        unit_paths.append(str(analysis_path))
        checks.append(
            check(analysis_path.is_dir(), f"manifest unit {index} analysis path exists", str(analysis_path))
        )
        if symbolic_path.is_file():
            actual = sha256_file(symbolic_path)
            checks.append(
                check(
                    actual == unit.get("symbolic_sha256"),
                    f"manifest unit {index} symbolic hash matches",
                    actual,
                )
            )
    checks.append(
        check(
            len(unit_paths) == len(set(unit_paths)),
            "manifest unit paths are unique",
            f"{len(set(unit_paths))} unique of {len(unit_paths)}",
        )
    )
    source = payload.get("source", {})
    source_path = Path(source.get("path", "")) if source.get("path") else None
    if source_path and source_path.is_file():
        actual_hash = sha256_file(source_path)
        checks.append(
            check(actual_hash == source.get("sha256"), "manifest source hash matches", actual_hash)
        )
    else:
        checksum = str(source.get("sha256", ""))
        checks.append(
            check(
                len(checksum) == 64 and all(char in "0123456789abcdef" for char in checksum.lower()),
                "manifest retains a plausible source hash",
                "source file is not currently accessible",
            )
        )

    if payload.get("omr_status") == "completed_unchecked":
        omr = run / "omr"
        has_symbolic = any(omr.rglob("*.mxl")) or any(omr.rglob("*.musicxml"))
        checks.extend(
            [
                check((omr / "audiveris.log").is_file(), "OMR log is preserved", str(omr)),
                check(has_symbolic, "OMR symbolic export is preserved", str(omr)),
                check(any(omr.rglob("*.omr")), "Audiveris project is preserved", str(omr)),
            ]
        )
    if any(unit.get("symbolic_member") for unit in payload.get("units", [])):
        selection_path = run / "mxl-selection.json"
        checks.append(
            check(selection_path.is_file(), ".mxl root-member selection is recorded", str(selection_path))
        )
        if selection_path.is_file():
            selections = json.loads(selection_path.read_text(encoding="utf-8")).get("selections", [])
            selected_members = {item.get("selected_member") for item in selections}
            declared_members = {
                unit.get("symbolic_member")
                for unit in payload.get("units", [])
                if unit.get("symbolic_member")
            }
            checks.append(
                check(
                    declared_members.issubset(selected_members),
                    "manifest .mxl members agree with selection receipt",
                    str(sorted(selected_members)),
                )
            )
    return checks


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate one score-harmony-analyzer run directory")
    parser.add_argument("run", help="pipeline run or analysis-unit directory")
    args = parser.parse_args()
    run = Path(args.run).expanduser().resolve()
    units = discover_units(run)
    if not units:
        print(json.dumps({"status": "error", "message": "no analysis units found"}), file=sys.stderr)
        return 6
    results: list[dict[str, Any]] = []
    for unit in units:
        try:
            results.append(validate_unit(unit))
        except Exception as exc:
            results.append(
                {
                    "unit": str(unit),
                    "passed": False,
                    "checks": [
                        check(
                            False,
                            "validator completed without an internal exception",
                            f"{type(exc).__name__}: {exc}",
                        )
                    ],
                }
            )
    manifest_checks = [] if (run / "analysis.json").is_file() else validate_manifest(run)
    passed = all(result["passed"] for result in results) and all(
        item["passed"] for item in manifest_checks
    )
    receipt = {
        "status": "passed" if passed else "failed",
        "run": str(run),
        "manifest_checks": manifest_checks,
        "units": results,
    }

    target = run if (run / "analysis.json").is_file() else run / "qa"
    target.mkdir(parents=True, exist_ok=True)
    (target / "validation.json").write_text(
        json.dumps(receipt, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    lines = ["# Validation receipt", "", f"Status: **{receipt['status']}**", ""]
    if manifest_checks:
        lines.extend(["## Manifest", ""])
        for item in manifest_checks:
            mark = "PASS" if item["passed"] else "FAIL"
            lines.append(f"- {mark}: {item['text']} - {item['evidence']}")
        lines.append("")
    for result in results:
        lines.append(f"## `{result['unit']}`")
        lines.append("")
        for item in result["checks"]:
            mark = "PASS" if item["passed"] else "FAIL"
            lines.append(f"- {mark}: {item['text']} - {item['evidence']}")
        lines.append("")
    (target / "validation.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(receipt, indent=2))
    return 0 if passed else 6


if __name__ == "__main__":
    raise SystemExit(main())
