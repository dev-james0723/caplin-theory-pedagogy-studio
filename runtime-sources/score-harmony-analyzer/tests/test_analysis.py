from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock


SKILL = Path(__file__).resolve().parents[1]
SCRIPTS = SKILL / "scripts"
FIXTURE = SKILL / "tests" / "fixtures" / "cadence-suite.musicxml"
sys.path.insert(0, str(SCRIPTS))

from analysis_core import (  # noqa: E402
    analyze_symbolic_score,
    parse_key_label,
    parse_measure_range,
    prepare_score,
)
from score_harmony import EXIT_PREREQUISITES, PipelineError, main  # noqa: E402


class AnalysisTests(unittest.TestCase):
    def test_measure_range(self) -> None:
        self.assertEqual(parse_measure_range("12-24"), (12, 24))
        with self.assertRaises(ValueError):
            parse_measure_range("24-12")

    def test_word_accidental_key_labels(self) -> None:
        from music21 import key

        self.assertEqual(parse_key_label("E-flat major", key).tonic.name, "E-")
        self.assertEqual(parse_key_label("E flat major", key).tonic.name, "E-")
        self.assertEqual(parse_key_label("E♭ major", key).tonic.name, "E-")
        self.assertEqual(parse_key_label("F-sharp major", key).tonic.name, "F#")
        self.assertEqual(parse_key_label("F sharp major", key).tonic.name, "F#")
        self.assertEqual(parse_key_label("F♯ major", key).tonic.name, "F#")

    def test_fixture_finds_expected_candidate_types(self) -> None:
        _, key_info, events, cadences, warnings = analyze_symbolic_score(
            FIXTURE,
            key_override="C major",
            measure_range=None,
            omr_status="not_required",
        )
        self.assertEqual(key_info["label"], "C major")
        types = {candidate.type for candidate in cadences}
        self.assertTrue({"PAC", "IAC", "HC", "DC", "PC"}.issubset(types))
        weak_arrival = next(
            event for event in events if event.measure == 1 and event.beat == 2.5
        )
        self.assertFalse(
            any(candidate.arrival_event_id == weak_arrival.event_id for candidate in cadences),
            "the weak mid-measure V-I must not be labeled as a cadence",
        )
        self.assertFalse(
            any(candidate.measure == 2 and candidate.beat == 1.0 for candidate in cadences),
            "measure-level fermata evidence must not leak onto an earlier sonority",
        )
        hc_six_four = next(
            candidate
            for candidate in cadences
            if candidate.type == "HC" and candidate.measure == 4
        )
        self.assertTrue(hc_six_four.cadential_six_four)
        self.assertTrue(all(candidate.decision_status == "provisional" for candidate in cadences))
        self.assertGreater(len(events), 8)
        self.assertFalse(any("OMR transcription is unchecked" in item for item in warnings))

    def test_cli_emits_complete_symbolic_bundle(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "run"
            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / "score_harmony.py"),
                    str(FIXTURE),
                    "--output",
                    str(output),
                    "--key",
                    "C major",
                    "--language",
                    "bilingual",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, msg=result.stderr)
            expected = {
                "manifest.json",
                "analysis/analysis.json",
                "analysis/analysis.md",
                "analysis/harmony.csv",
                "analysis/cadences.csv",
                "analysis/review_queue.csv",
                "analysis/normalized.musicxml",
                "analysis/annotated.musicxml",
            }
            for relative in expected:
                self.assertTrue((output / relative).is_file(), relative)
            payload = json.loads((output / "analysis/analysis.json").read_text())
            self.assertEqual(payload["status"]["pipeline"], "complete_symbolic")
            self.assertTrue(payload["validation"]["annotated_musicxml_reparsed"])
            self.assertTrue(payload["validation"]["semantic_fingerprint_match"])

            validation = subprocess.run(
                [sys.executable, str(SCRIPTS / "validate_run.py"), str(output)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(validation.returncode, 0, msg=validation.stderr)

    def test_minor_modal_v_i_is_not_authentic_cadence(self) -> None:
        from music21 import bar, chord, key, meter, stream

        with tempfile.TemporaryDirectory() as temp:
            score = stream.Score()
            part = stream.Part()
            measure = stream.Measure(number=1)
            measure.append(key.Key("a"))
            measure.append(meter.TimeSignature("4/4"))
            modal_v = chord.Chord(["E3", "G3", "B3"], quarterLength=2)
            tonic = chord.Chord(["A3", "C4", "E4"], quarterLength=2)
            measure.append([modal_v, tonic])
            measure.rightBarline = bar.Barline("final")
            part.append(measure)
            score.insert(0, part)
            path = Path(temp) / "minor.musicxml"
            score.write("musicxml", fp=str(path))
            _, _, _, cadences, _ = analyze_symbolic_score(
                path, "a minor", None, "not_required"
            )
            self.assertFalse(any(item.type in {"PAC", "IAC"} for item in cadences))

    def test_transposing_part_conversion_failure_stops(self) -> None:
        from music21 import chord, instrument, note, stream

        score = stream.Score()
        part = stream.Part()
        part.insert(0, instrument.Clarinet())
        part.append(note.Note("C4"))
        score.insert(0, part)
        modules = {
            "stream": stream,
            "note": note,
            "chord": chord,
            "instrument": instrument,
        }
        with mock.patch.object(
            stream.Part, "toSoundingPitch", side_effect=RuntimeError("conversion failed")
        ):
            with self.assertRaisesRegex(ValueError, "avoid mixing written and sounding pitch"):
                prepare_score(score, modules, [], pitch_state="written")

    def test_symbolic_key_metadata_precedes_statistical_estimate(self) -> None:
        from music21 import bar, chord, key, stream

        with tempfile.TemporaryDirectory() as temp:
            score = stream.Score()
            part = stream.Part()
            measure = stream.Measure(number=1)
            measure.append(key.Key("G"))
            measure.append(chord.Chord(["C4", "E4", "G4"], quarterLength=4))
            measure.rightBarline = bar.Barline("final")
            part.append(measure)
            score.insert(0, part)
            path = Path(temp) / "encoded-key.musicxml"
            score.write("musicxml", fp=str(path))
            _, key_info, _, _, warnings = analyze_symbolic_score(
                path, None, None, "not_required"
            )
            self.assertEqual(key_info["label"], "G major")
            self.assertEqual(key_info["source"], "symbolic_key_signature")
            self.assertTrue(any("encoded score key" in item for item in warnings))
            self.assertFalse(any("estimated global key" in item for item in warnings))

    def test_monophonic_input_requires_review(self) -> None:
        from music21 import key, note, stream

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            score = stream.Score()
            part = stream.Part()
            part.insert(0, key.Key("C"))
            for pitch_name in ("C4", "D4", "E4", "F4"):
                part.append(note.Note(pitch_name, quarterLength=1))
            score.insert(0, part)
            source = root / "melody.musicxml"
            score.write("musicxml", fp=str(source))
            output = root / "run"
            result = main([str(source), "--output", str(output)])
            self.assertEqual(result, 2)
            payload = json.loads((output / "analysis/analysis.json").read_text())
            self.assertEqual(payload["status"]["pipeline"], "review_required")
            self.assertEqual(
                payload["status"]["analysis_scope"], "insufficient_harmonic_content"
            )
            self.assertTrue(any("no structural" in item for item in payload["warnings"]))
            self.assertGreater(len(payload["review_queue"]), 0)

    def test_invalid_musicxml_persists_structured_failure(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "broken.musicxml"
            source.write_text("<score-partwise><broken>", encoding="utf-8")
            output = root / "run"
            with self.assertRaises(PipelineError) as raised:
                main([str(source), "--output", str(output)])
            self.assertEqual(raised.exception.exit_code, 5)
            failure = json.loads((output / "failure.json").read_text())
            manifest = json.loads((output / "manifest.json").read_text())
            self.assertEqual(failure["status"], "processing_failed")
            self.assertEqual(manifest["status"], "processing_failed")

    def test_empty_measure_selection_is_invalid_scope(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "run"
            with self.assertRaises(PipelineError) as raised:
                main(
                    [
                        str(FIXTURE),
                        "--output",
                        str(output),
                        "--measures",
                        "99-100",
                    ]
                )
            self.assertEqual(raised.exception.exit_code, 4)
            failure = json.loads((output / "failure.json").read_text())
            self.assertEqual(failure["status"], "invalid_input")
            self.assertIn("no notes were found", failure["message"])

    def test_mxl_container_selects_declared_score_not_first_xml(self) -> None:
        container = """<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles><rootfile full-path="real.musicxml" media-type="application/vnd.recordare.musicxml+xml"/></rootfiles>
</container>
"""
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive_path = root / "two-scores.mxl"
            with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                archive.writestr("decoy.musicxml", '<score-partwise version="4.0"/>')
                archive.writestr("META-INF/container.xml", container)
                archive.writestr("real.musicxml", FIXTURE.read_bytes())
            output = root / "run"
            result = main(
                [str(archive_path), "--output", str(output), "--key", "C major"]
            )
            self.assertEqual(result, 0)
            selection = json.loads((output / "mxl-selection.json").read_text())
            self.assertEqual(selection["selections"][0]["selected_member"], "real.musicxml")
            payload = json.loads((output / "analysis/analysis.json").read_text())
            self.assertEqual(payload["source"]["symbolic_member"], "real.musicxml")
            self.assertEqual(payload["summary"]["raw_harmonic_events"], 15)

    def test_repeated_chord_uses_strongest_later_boundary_location(self) -> None:
        from music21 import bar, chord, key, stream

        with tempfile.TemporaryDirectory() as temp:
            score = stream.Score()
            part = stream.Part()
            for number in (1, 2):
                measure = stream.Measure(number=number)
                if number == 1:
                    measure.insert(0, key.Key("C"))
                measure.append(chord.Chord(["G2", "D3", "G4", "B4"], quarterLength=4))
                if number == 2:
                    measure.rightBarline = bar.Barline("final")
                part.append(measure)
            score.insert(0, part)
            path = Path(temp) / "repeated-v.musicxml"
            score.write("musicxml", fp=str(path))
            _, _, _, cadences, _ = analyze_symbolic_score(
                path, "C major", None, "not_required"
            )
            half_cadences = [item for item in cadences if item.type == "HC"]
            self.assertEqual(len(half_cadences), 1)
            self.assertEqual(half_cadences[0].measure, 2)
            self.assertIn("final_barline", half_cadences[0].evidence)

    def test_distant_v_i_across_rests_is_not_authentic_cadence(self) -> None:
        from music21 import bar, chord, key, note, stream

        with tempfile.TemporaryDirectory() as temp:
            score = stream.Score()
            part = stream.Part()
            for number in range(1, 11):
                measure = stream.Measure(number=number)
                if number == 1:
                    measure.insert(0, key.Key("C"))
                    measure.append(
                        chord.Chord(["G2", "D3", "F4", "B4"], quarterLength=4)
                    )
                elif number == 10:
                    measure.append(
                        chord.Chord(["C3", "E3", "G4", "C5"], quarterLength=4)
                    )
                    measure.rightBarline = bar.Barline("final")
                else:
                    measure.append(note.Rest(quarterLength=4))
                part.append(measure)
            score.insert(0, part)
            path = Path(temp) / "distant-v-i.musicxml"
            score.write("musicxml", fp=str(path))
            _, _, _, cadences, _ = analyze_symbolic_score(
                path, "C major", None, "not_required"
            )
            self.assertFalse(
                any(item.type in {"PAC", "IAC"} and item.measure == 10 for item in cadences)
            )

    def test_adjacent_whole_note_v_i_does_not_also_create_hc(self) -> None:
        from music21 import bar, chord, key, stream

        with tempfile.TemporaryDirectory() as temp:
            score = stream.Score()
            part = stream.Part()
            first = stream.Measure(number=1)
            first.insert(0, key.Key("C"))
            first.append(chord.Chord(["G2", "D3", "F4", "B4"], quarterLength=4))
            second = stream.Measure(number=2)
            second.append(chord.Chord(["C3", "E3", "G4", "C5"], quarterLength=4))
            second.rightBarline = bar.Barline("final")
            part.append([first, second])
            score.insert(0, part)
            path = Path(temp) / "adjacent-v-i.musicxml"
            score.write("musicxml", fp=str(path))
            _, _, _, cadences, _ = analyze_symbolic_score(
                path, "C major", None, "not_required"
            )
            self.assertTrue(any(item.type == "PAC" and item.measure == 2 for item in cadences))
            self.assertFalse(any(item.type == "HC" and item.measure == 1 for item in cadences))

    def test_validator_detects_both_musicxml_files_replaced(self) -> None:
        from music21 import chord, stream

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            output = root / "run"
            result = main(
                [str(FIXTURE), "--output", str(output), "--key", "C major"]
            )
            self.assertEqual(result, 0)
            replacement = stream.Score()
            part = stream.Part()
            part.append(chord.Chord(["F3", "A3", "C4"], quarterLength=4))
            replacement.insert(0, part)
            replacement.write(
                "musicxml", fp=str(output / "analysis/normalized.musicxml")
            )
            replacement.write(
                "musicxml", fp=str(output / "analysis/annotated.musicxml")
            )
            validation = subprocess.run(
                [sys.executable, str(SCRIPTS / "validate_run.py"), str(output)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(validation.returncode, 6)
            receipt = json.loads((output / "qa/validation.json").read_text())
            fingerprint_checks = [
                item
                for item in receipt["units"][0]["checks"]
                if "recorded analysis fingerprint" in item["text"]
            ]
            self.assertEqual(len(fingerprint_checks), 2)
            self.assertTrue(all(not item["passed"] for item in fingerprint_checks))

    def test_validator_rejects_invalid_status_types(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "run"
            result = main(
                [str(FIXTURE), "--output", str(output), "--key", "C major"]
            )
            self.assertEqual(result, 0)
            analysis_path = output / "analysis/analysis.json"
            payload = json.loads(analysis_path.read_text())
            payload["status"]["pipeline"] = "TOTALLY_INVALID"
            payload["status"]["human_verified"] = "not-a-boolean"
            analysis_path.write_text(json.dumps(payload), encoding="utf-8")
            validation = subprocess.run(
                [sys.executable, str(SCRIPTS / "validate_run.py"), str(output)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(validation.returncode, 6)
            receipt = json.loads((output / "qa/validation.json").read_text())
            schema_check = next(
                item
                for item in receipt["units"][0]["checks"]
                if item["text"] == "analysis JSON satisfies analysis.schema.json"
            )
            self.assertFalse(schema_check["passed"])

    def test_validator_receipt_survives_missing_key_and_invalid_json(self) -> None:
        for corruption in ("missing_key", "invalid_json"):
            with self.subTest(corruption=corruption), tempfile.TemporaryDirectory() as temp:
                output = Path(temp) / "run"
                result = main(
                    [str(FIXTURE), "--output", str(output), "--key", "C major"]
                )
                self.assertEqual(result, 0)
                analysis_path = output / "analysis/analysis.json"
                if corruption == "missing_key":
                    payload = json.loads(analysis_path.read_text())
                    payload.pop("harmonic_events")
                    analysis_path.write_text(json.dumps(payload), encoding="utf-8")
                else:
                    analysis_path.write_text("{ this is not JSON", encoding="utf-8")
                validation = subprocess.run(
                    [sys.executable, str(SCRIPTS / "validate_run.py"), str(output)],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(validation.returncode, 6, msg=validation.stderr)
                receipt_path = output / "qa/validation.json"
                self.assertTrue(receipt_path.is_file())
                receipt = json.loads(receipt_path.read_text())
                self.assertEqual(receipt["status"], "failed")

    def test_unresolved_structural_sonority_requires_review(self) -> None:
        from music21 import bar, chord, key, pitch, stream

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            score = stream.Score()
            part = stream.Part()
            measure = stream.Measure(number=1)
            measure.insert(0, key.Key("C"))
            half_sharp_d = pitch.Pitch("D~4")
            measure.append(
                chord.Chord(
                    [pitch.Pitch("C4"), half_sharp_d, pitch.Pitch("F#4")],
                    quarterLength=4,
                )
            )
            measure.rightBarline = bar.Barline("final")
            part.append(measure)
            score.insert(0, part)
            source = root / "unresolved.musicxml"
            score.write("musicxml", fp=str(source))
            output = root / "run"
            result = main([str(source), "--output", str(output), "--key", "C major"])
            self.assertEqual(result, 2)
            payload = json.loads((output / "analysis/analysis.json").read_text())
            self.assertEqual(
                payload["status"]["analysis_scope"], "insufficient_harmonic_content"
            )
            self.assertEqual(payload["summary"]["resolved_structural_harmonic_events"], 0)
            self.assertTrue(any("none received" in item for item in payload["warnings"]))

    def test_analysis_ignores_stale_music21_path_cache(self) -> None:
        from music21 import bar, chord, converter, key, stream

        def score_with_chord(key_name: str, pitches: list[str]) -> stream.Score:
            score = stream.Score()
            part = stream.Part()
            measure = stream.Measure(number=1)
            measure.insert(0, key.Key(key_name))
            measure.append(chord.Chord(pitches, quarterLength=4))
            measure.rightBarline = bar.Barline("final")
            part.append(measure)
            score.insert(0, part)
            return score

        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "replaced.musicxml"
            score_with_chord("C", ["C4", "E4", "G4"]).write(
                "musicxml", fp=str(path)
            )
            original_mtime = path.stat().st_mtime
            converter.parse(str(path), forceSource=False)
            score_with_chord("F#", ["F#3", "A#3", "C#4"]).write(
                "musicxml", fp=str(path)
            )
            older = original_mtime - 120
            os.utime(path, (older, older))
            _, _, events, _, _ = analyze_symbolic_score(
                path, "F# major", None, "not_required"
            )
            self.assertEqual(events[0].pitch_classes, [1, 6, 10])

    def test_missing_omr_writes_report_without_analysis(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "score.pdf"
            source.write_bytes(b"%PDF-1.4\n%%EOF\n")
            output = root / "run"
            readiness = {
                "ready_musicxml": True,
                "ready_omr": False,
                "dependencies": {
                    "music21": {"available": True},
                    "jsonschema": {"available": True},
                    "audiveris": {"available": False},
                },
            }
            with mock.patch("score_harmony.doctor", return_value=readiness):
                with self.assertRaises(PipelineError) as raised:
                    main([str(source), "--output", str(output)])
            self.assertEqual(raised.exception.exit_code, EXIT_PREREQUISITES)
            report = json.loads((output / "prerequisites.json").read_text())
            self.assertEqual(report["status"], "prerequisites_missing")
            self.assertFalse(report["analysis_created"])
            self.assertIn("Audiveris", report["missing"])
            self.assertFalse((output / "analysis").exists())


if __name__ == "__main__":
    unittest.main()
