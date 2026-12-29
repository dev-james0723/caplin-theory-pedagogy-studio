#!/usr/bin/env python3
"""Symbolic harmony and cadence-candidate analysis for score-harmony-analyzer.

The numeric evidence scores in this module are deterministic heuristic scores.
They are not calibrated probabilities and must never be presented as accuracy.
"""

from __future__ import annotations

import copy
import csv
import hashlib
import json
import math
import re
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Iterable, Sequence


ANALYSIS_VERSION = "0.2.0-candidate"


class AnalysisScopeError(ValueError):
    """The requested symbolic slice contains no analyzable score material."""


@dataclass
class HarmonicEvent:
    event_id: str
    measure: int | str | None
    beat: float | None
    offset: float
    offset_in_measure: float
    duration: float
    pitches: list[str]
    pitch_classes: list[int]
    bass: str | None
    soprano: str | None
    chord_symbol: str
    roman: str
    scale_degree: int | None
    inversion: int | None
    beat_strength: float
    structural: bool
    boundary_evidence: list[str] = field(default_factory=list)
    evidence_score: float = 0.0
    confidence_band: str = "low"
    decision_status: str = "provisional"
    warnings: list[str] = field(default_factory=list)


@dataclass
class CadenceCandidate:
    cadence_id: str
    type: str
    label: str
    arrival_event_id: str
    departure_event_id: str | None
    measure: int | str | None
    beat: float | None
    local_key: str
    progression: str
    soprano_scale_degree: int | None
    cadential_six_four: bool
    evidence: list[str]
    contradictions: list[str]
    evidence_score: float
    confidence_band: str
    decision_status: str


def confidence_band(score: float) -> str:
    if score >= 0.80:
        return "high"
    if score >= 0.60:
        return "medium"
    return "low"


def rounded_score(value: float) -> float:
    return round(max(0.0, min(0.95, value)), 3)


def parse_measure_range(value: str | None) -> tuple[int, int] | None:
    if not value:
        return None
    match = re.fullmatch(r"\s*(\d+)\s*(?:-|:)\s*(\d+)\s*", value)
    if not match:
        raise ValueError("measure range must look like START-END, for example 12-24")
    start, end = int(match.group(1)), int(match.group(2))
    if start < 0 or end < start:
        raise ValueError("measure range must be non-negative and END must be >= START")
    return start, end


def parse_key_label(label: str, m21key: Any) -> Any:
    normalized = label.strip().replace("♭", "-").replace("♯", "#")
    # Accept E-flat/E flat/Eb without producing the invalid spelling E--.
    normalized = re.sub(
        r"^([A-Ga-g])\s*-?\s*flat\b", r"\1-", normalized, flags=re.I
    )
    normalized = re.sub(
        r"^([A-Ga-g])\s*-?\s*sharp\b", r"\1#", normalized, flags=re.I
    )
    normalized = re.sub(r"^([A-Ga-g])b(?=\s|$)", r"\1-", normalized)
    normalized = re.sub(r"\s+", " ", normalized)
    match = re.fullmatch(r"([A-Ga-g](?:[#-])?)\s*(major|maj|minor|min)?", normalized, re.I)
    if not match:
        raise ValueError(
            "key must look like 'C major', 'c minor', 'F# major', or 'E-flat major'"
        )
    tonic = match.group(1)
    mode_token = (match.group(2) or ("minor" if tonic[0].islower() else "major")).lower()
    mode = "minor" if mode_token in {"minor", "min"} else "major"
    tonic = tonic[0].upper() + tonic[1:]
    return m21key.Key(tonic, mode)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def semantic_fingerprint(score: Any) -> str:
    """Hash note/rest/chord timing and pitch content while ignoring annotations."""
    rows: list[dict[str, Any]] = []
    parts = list(getattr(score, "parts", ())) or [score]
    for part_index, part in enumerate(parts):
        for element in part.recurse().notesAndRests:
            measure = element.getContextByClass("Measure")
            try:
                global_offset = _safe_float(element.getOffsetInHierarchy(part))
            except Exception:
                global_offset = _safe_float(getattr(element, "offset", 0.0))
            if getattr(element, "isChord", False):
                pitches = sorted(p.nameWithOctave for p in element.pitches)
                ties = sorted(
                    str(getattr(getattr(n, "tie", None), "type", ""))
                    for n in getattr(element, "notes", ())
                )
                kind = "Chord"
            elif getattr(element, "isNote", False):
                pitches = [element.pitch.nameWithOctave]
                ties = [str(getattr(getattr(element, "tie", None), "type", ""))]
                kind = "Note"
            else:
                pitches, ties, kind = [], [], "Rest"
            rows.append(
                {
                    "part": part_index,
                    "measure": getattr(measure, "number", None),
                    "offset": round(global_offset, 6),
                    "duration": round(
                        _safe_float(getattr(element.duration, "quarterLength", 0.0)), 6
                    ),
                    "kind": kind,
                    "pitches": pitches,
                    "ties": ties,
                }
            )
    encoded = json.dumps(rows, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        result = float(value)
        return result if math.isfinite(result) else default
    except (TypeError, ValueError, OverflowError):
        return default


def _measure_sort_key(value: int | str | None) -> tuple[int, str]:
    if isinstance(value, int):
        return (0, f"{value:09d}")
    return (1, "" if value is None else str(value))


def _is_pitched_element(element: Any, note_mod: Any, chord_mod: Any) -> bool:
    return isinstance(element, (note_mod.Note, chord_mod.Chord)) and not isinstance(
        element, note_mod.Unpitched
    )


def prepare_score(
    score: Any,
    modules: dict[str, Any],
    warnings: list[str],
    pitch_state: str = "auto",
) -> Any:
    """Return a concert-pitch score containing pitched parts only."""
    stream_mod = modules["stream"]
    note_mod = modules["note"]
    chord_mod = modules["chord"]
    instrument_mod = modules["instrument"]

    pitched = stream_mod.Score()
    kept = 0
    skipped = 0
    for part in score.parts:
        has_pitched = any(
            _is_pitched_element(n, note_mod, chord_mod) for n in part.recurse().notes
        )
        if has_pitched:
            copied = copy.deepcopy(part)
            instruments = list(copied.recurse().getElementsByClass(instrument_mod.Instrument))
            has_nonzero_transposition = any(
                getattr(inst, "transposition", None) is not None
                and _safe_float(inst.transposition.chromatic.semitones) != 0.0
                for inst in instruments
            )
            source_state = getattr(copied, "atSoundingPitch", "unknown")
            if pitch_state == "written":
                copied.atSoundingPitch = False
            elif pitch_state == "sounding":
                copied.atSoundingPitch = True
            elif source_state in {"unknown", None}:
                if has_nonzero_transposition:
                    name = copied.partName or copied.id or f"part {kept + 1}"
                    raise ValueError(
                        f"pitch state is ambiguous for transposing {name}; rerun with "
                        "--pitch-state written or --pitch-state sounding after checking the score"
                    )
                copied.atSoundingPitch = False
            try:
                copied.toSoundingPitch(inPlace=True, preserveAccidentalDisplay=True)
            except Exception as exc:
                name = copied.partName or copied.id or f"part {kept + 1}"
                if has_nonzero_transposition:
                    raise ValueError(
                        f"concert-pitch conversion failed for transposing {name}: {exc}; "
                        "analysis stopped to avoid mixing written and sounding pitch"
                    ) from exc
                warnings.append(f"concert-pitch conversion was incomplete for {name}: {exc}")
            pitched.insert(0, copied)
            kept += 1
        else:
            skipped += 1
    if kept == 0:
        raise ValueError("the score contains no pitched notes that can be harmonically analyzed")
    if skipped:
        warnings.append(f"excluded {skipped} unpitched-only or empty part(s)")

    pitched.atSoundingPitch = True
    return pitched


def boundary_map(score: Any, modules: dict[str, Any]) -> dict[int | str | None, list[str]]:
    stream_mod = modules["stream"]
    expressions_mod = modules["expressions"]
    result: dict[int | str | None, set[str]] = defaultdict(set)
    measures = list(score.recurse().getElementsByClass(stream_mod.Measure))
    if measures:
        result[measures[-1].number].add("excerpt_end")

    for measure in measures:
        number = measure.number
        right = getattr(measure, "rightBarline", None)
        bar_type = str(getattr(right, "type", "") or "").lower()
        if bar_type in {"double", "final", "light-heavy", "heavy-light"}:
            result[number].add(f"{bar_type}_barline")

        found_fermata = False
        for element in measure.recurse():
            if isinstance(element, expressions_mod.Fermata):
                found_fermata = True
                break
            for expression in getattr(element, "expressions", ()):
                if isinstance(expression, expressions_mod.Fermata):
                    found_fermata = True
                    break
            if found_fermata:
                break
        if found_fermata:
            result[number].add("fermata")
    return {key: sorted(values) for key, values in result.items()}


def estimate_key(score: Any, key_override: str | None, modules: dict[str, Any]) -> tuple[Any, dict[str, Any]]:
    key_mod = modules["key"]
    if key_override:
        selected = parse_key_label(key_override, key_mod)
        return selected, {
            "label": selected.tonic.name + " " + selected.mode,
            "source": "user_override",
            "evidence_score": 0.95,
            "confidence_band": "high",
        }

    encoded_keys: list[Any] = []
    seen: set[tuple[str, str]] = set()
    for candidate in score.recurse().getElementsByClass(key_mod.Key):
        mode = str(getattr(candidate, "mode", "") or "").lower()
        tonic = getattr(getattr(candidate, "tonic", None), "name", None)
        if tonic and mode in {"major", "minor"} and (tonic, mode) not in seen:
            seen.add((tonic, mode))
            encoded_keys.append(candidate)
    if len(encoded_keys) == 1:
        selected = encoded_keys[0]
        return selected, {
            "label": selected.tonic.name + " " + selected.mode,
            "source": "symbolic_key_signature",
            "evidence_score": 0.78,
            "confidence_band": "medium",
            "interpretation_note": (
                "The encoded key is score metadata, not proof of one unchanged local key."
            ),
        }

    selected = score.analyze("key")
    coefficient = _safe_float(getattr(selected, "correlationCoefficient", 0.0))
    # K-S coefficients are not probabilities; this only maps evidence to a readable band.
    mapped = rounded_score(0.45 + max(0.0, coefficient) * 0.45)
    return selected, {
        "label": selected.tonic.name + " " + selected.mode,
        "source": "music21_key_estimate",
        "correlation_coefficient": round(coefficient, 4),
        "evidence_score": mapped,
        "confidence_band": confidence_band(mapped),
    }


def _roman_is_odd(figure: str) -> bool:
    return figure.count("b") + figure.count("#") >= 3 or "[" in figure or "]" in figure


def collect_harmonic_events(
    score: Any,
    selected_key: Any,
    boundaries: dict[int | str | None, list[str]],
    modules: dict[str, Any],
) -> list[HarmonicEvent]:
    chord_mod = modules["chord"]
    harmony_mod = modules["harmony"]
    roman_mod = modules["roman"]
    stream_mod = modules["stream"]

    chordified = score.chordify()
    raw: list[HarmonicEvent] = []
    per_measure: dict[int | str | None, list[int]] = defaultdict(list)

    for index, sonority in enumerate(chordified.recurse().getElementsByClass(chord_mod.Chord)):
        pitch_classes = sorted({int(p.pitchClass) for p in sonority.pitches})
        if not pitch_classes:
            continue
        measure = sonority.getContextByClass(stream_mod.Measure)
        measure_no = getattr(measure, "number", None)
        beat = getattr(sonority, "beat", None)
        beat_value = None if beat is None else round(_safe_float(beat), 3)
        offset_in_measure = _safe_float(getattr(sonority, "offset", 0.0))
        try:
            global_offset = _safe_float(sonority.getOffsetInHierarchy(chordified))
        except Exception:
            global_offset = offset_in_measure
        duration = _safe_float(getattr(sonority.duration, "quarterLength", 0.0))
        beat_strength = _safe_float(getattr(sonority, "beatStrength", 0.0))
        pitches = sorted((p.nameWithOctave for p in sonority.pitches), key=str)
        bass = sonority.bass().nameWithOctave if sonority.bass() else None
        soprano = max(sonority.pitches, key=lambda p: p.ps).nameWithOctave if sonority.pitches else None
        warnings: list[str] = []

        try:
            # Keep the literal diatonic label here. music21 documents that
            # preferSecondaryDominants can relabel an isolated tonic as V/IV;
            # secondary-dominant decisions require surrounding context.
            rn = roman_mod.romanNumeralFromChord(
                sonority, selected_key, preferSecondaryDominants=False
            )
            figure = str(rn.figure)
            degree = int(rn.scaleDegree) if rn.scaleDegree is not None else None
            inversion = int(rn.inversion())
        except Exception as exc:
            figure, degree, inversion = "unresolved", None, None
            warnings.append(f"Roman-numeral conversion failed: {exc}")

        try:
            chord_symbol = str(harmony_mod.chordSymbolFigureFromChord(sonority))
            if "cannot" in chord_symbol.lower():
                warnings.append("chord symbol was not recognized")
        except Exception as exc:
            chord_symbol = "unresolved"
            warnings.append(f"chord-symbol conversion failed: {exc}")

        recognized_shape = sonority.isTriad() or sonority.isSeventh()
        structural = (
            len(pitch_classes) >= 3
            and (recognized_shape or len(pitch_classes) <= 4)
            and (beat_strength >= 0.25 or duration >= 0.75)
        )
        evidence = 0.36
        if recognized_shape:
            evidence += 0.20
        elif len(pitch_classes) in {3, 4}:
            evidence += 0.10
        if beat_strength >= 0.5:
            evidence += 0.15
        elif beat_strength >= 0.25:
            evidence += 0.08
        if duration >= 1.0:
            evidence += 0.12
        elif duration >= 0.5:
            evidence += 0.06
        if len(pitch_classes) > 4:
            warnings.append("dense verticality may include non-chord tones")
            evidence -= 0.18
        if len(pitch_classes) < 3:
            warnings.append("thin verticality cannot identify a full chord reliably")
            evidence -= 0.18
        if _roman_is_odd(figure):
            warnings.append("heavily altered Roman label may reflect spelling or OMR error")
            evidence -= 0.12

        evidence = rounded_score(evidence)
        event = HarmonicEvent(
            event_id=f"h{len(raw) + 1:05d}",
            measure=measure_no,
            beat=beat_value,
            offset=round(global_offset, 4),
            offset_in_measure=round(offset_in_measure, 4),
            duration=round(duration, 4),
            pitches=pitches,
            pitch_classes=pitch_classes,
            bass=bass,
            soprano=soprano,
            chord_symbol=chord_symbol,
            roman=figure,
            scale_degree=degree,
            inversion=inversion,
            beat_strength=round(beat_strength, 4),
            structural=structural,
            # Measure-level evidence is attached below only to the final viable
            # sonority. Applying a fermata or terminal barline to every chord in
            # the measure creates early, musically impossible cadence matches.
            boundary_evidence=[],
            evidence_score=evidence,
            confidence_band=confidence_band(evidence),
            decision_status="provisional",
            warnings=warnings,
        )
        raw.append(event)
        per_measure[measure_no].append(len(raw) - 1)

    # The last viable sonority of each measure is the only event that can inherit
    # measure-level boundary evidence. Ordinary measure endings are deliberately
    # weak evidence; fermatas, terminal barlines, and excerpt endings strengthen it.
    for measure_no, indices in per_measure.items():
        viable = [i for i in indices if len(raw[i].pitch_classes) >= 3]
        if viable:
            final_event = raw[viable[-1]]
            final_event.structural = True
            final_event.boundary_evidence = sorted(
                set(boundaries.get(measure_no, [])) | {"measure_end"}
            )

    return raw


def reduced_events(events: Sequence[HarmonicEvent]) -> list[HarmonicEvent]:
    result: list[HarmonicEvent] = []
    for event in events:
        if not event.structural or event.roman == "unresolved":
            continue
        if result and event.roman == result[-1].roman and event.pitch_classes == result[-1].pitch_classes:
            # Treat an unchanged sonority as one prolongation. Keep the event
            # with stronger boundary evidence; on a tie, keep the later location
            # so measure/beat references point to the actual arrival/end.
            previous_boundary, _ = _boundary_score(result[-1])
            current_boundary, _ = _boundary_score(event)
            if current_boundary >= previous_boundary:
                result[-1] = event
            continue
        result.append(event)
    return result


def _primary_roman_base(event: HarmonicEvent) -> str | None:
    if "/" in event.roman or event.roman.startswith(("#", "b", "-")):
        return None
    match = re.match(r"^([ivIV]+)", event.roman)
    return match.group(1) if match else None


def _is_primary_tonic(event: HarmonicEvent) -> bool:
    return event.scale_degree == 1 and _primary_roman_base(event) in {"I", "i"}


def _is_primary_dominant(event: HarmonicEvent) -> bool:
    # Functional authentic/half cadences require a major dominant, not modal v.
    return event.scale_degree == 5 and _primary_roman_base(event) == "V"


def _is_primary_subdominant(event: HarmonicEvent) -> bool:
    return event.scale_degree == 4 and _primary_roman_base(event) in {"IV", "iv"}


def _is_deceptive_target(event: HarmonicEvent, mode: str) -> bool:
    expected = "vi" if mode == "major" else "VI"
    return event.scale_degree == 6 and _primary_roman_base(event) == expected


def _temporally_adjacent(
    departure: HarmonicEvent, arrival: HarmonicEvent, tolerance: float = 0.125
) -> bool:
    """True when the next harmony begins as the prior harmony ends, not after a rest."""
    if arrival.offset <= departure.offset:
        return False
    gap = arrival.offset - (departure.offset + departure.duration)
    return gap <= tolerance


def _soprano_degree(event: HarmonicEvent, selected_key: Any, pitch_mod: Any) -> int | None:
    if not event.soprano:
        return None
    try:
        value = selected_key.getScaleDegreeFromPitch(pitch_mod.Pitch(event.soprano))
        return int(value) if value is not None else None
    except Exception:
        return None


def _boundary_score(event: HarmonicEvent) -> tuple[float, list[str]]:
    score = 0.0
    evidence = list(event.boundary_evidence)
    if "fermata" in evidence:
        score += 0.22
    if any("barline" in item for item in evidence):
        score += 0.15
    if "excerpt_end" in evidence:
        score += 0.18
    if "measure_end" in evidence:
        score += 0.08
    if event.duration >= 1.0:
        score += 0.10
        evidence.append("sustained_arrival")
    if event.beat_strength >= 0.5:
        score += 0.10
        evidence.append("strong_metric_position")
    return score, sorted(set(evidence))


def detect_cadence_candidates(
    events: Sequence[HarmonicEvent], selected_key: Any, modules: dict[str, Any]
) -> list[CadenceCandidate]:
    pitch_mod = modules["pitch"]
    reduced = reduced_events(events)
    candidates: list[CadenceCandidate] = []

    for index, arrival in enumerate(reduced):
        departure = reduced[index - 1] if index else None
        before_departure = reduced[index - 2] if index >= 2 else None
        boundary_value, boundary_evidence = _boundary_score(arrival)
        # Duration or meter alone is too weak: a mid-phrase sustained dominant
        # is not a half cadence. Require a real measure/phrase boundary marker
        # as well as enough accumulated evidence.
        if not arrival.boundary_evidence or boundary_value < 0.15:
            continue

        cadence_type: str | None = None
        label = ""
        base = 0.0
        contradictions: list[str] = []
        soprano_degree = _soprano_degree(arrival, selected_key, pitch_mod)

        if (
            departure
            and _temporally_adjacent(departure, arrival)
            and _is_primary_dominant(departure)
            and _is_primary_tonic(arrival)
        ):
            strict_pac = (
                departure.inversion == 0 and arrival.inversion == 0 and soprano_degree == 1
            )
            if strict_pac:
                cadence_type = "PAC"
                label = "perfect authentic cadence candidate"
                base = 0.68
            else:
                cadence_type = "IAC"
                label = "imperfect authentic cadence candidate"
                base = 0.60
                if departure.inversion != 0:
                    contradictions.append("dominant is not in root position")
                if arrival.inversion != 0:
                    contradictions.append("tonic arrival is not in root position")
                if soprano_degree != 1:
                    contradictions.append("soprano does not arrive on scale degree 1")
        elif (
            departure
            and _temporally_adjacent(departure, arrival)
            and _is_primary_dominant(departure)
            and _is_deceptive_target(arrival, selected_key.mode)
        ):
            cadence_type = "DC"
            label = "deceptive cadence candidate"
            base = 0.58
        elif (
            departure
            and _temporally_adjacent(departure, arrival)
            and _is_primary_subdominant(departure)
            and _is_primary_tonic(arrival)
        ):
            cadence_type = "PC"
            label = "plagal-motion candidate"
            base = 0.42
            contradictions.append("IV-I motion alone does not establish a formal cadence")
        elif _is_primary_dominant(arrival) and arrival.inversion == 0:
            immediate_resolution = False
            if index + 1 < len(reduced):
                following = reduced[index + 1]
                immediate_resolution = _is_primary_tonic(following) and _temporally_adjacent(
                    arrival, following
                )
            if not immediate_resolution:
                cadence_type = "HC"
                label = "half cadence candidate"
                base = 0.48

        if cadence_type is None:
            continue

        if cadence_type in {"PAC", "IAC"}:
            cadential_six_four = bool(
                before_departure
                and departure
                and _is_primary_tonic(before_departure)
                and before_departure.inversion == 2
                and _is_primary_dominant(departure)
                and _is_primary_tonic(arrival)
                and _temporally_adjacent(before_departure, departure)
                and _temporally_adjacent(departure, arrival)
            )
        elif cadence_type == "HC":
            cadential_six_four = bool(
                departure
                and _is_primary_tonic(departure)
                and departure.inversion == 2
                and _is_primary_dominant(arrival)
                and _temporally_adjacent(departure, arrival)
            )
        else:
            cadential_six_four = False
        evidence = list(boundary_evidence)
        if departure:
            evidence.append(f"harmonic_motion_{departure.roman}_to_{arrival.roman}")
        if cadential_six_four:
            evidence.append("cadential_six_four_pattern")
            base += 0.04
        if cadence_type in {"PAC", "IAC", "DC"}:
            base += min(0.22, boundary_value)
        else:
            base += min(0.18, boundary_value)
        if min(arrival.evidence_score, departure.evidence_score if departure else 1.0) < 0.60:
            base -= 0.10
            contradictions.append("one or more harmony labels have low evidence")

        score = rounded_score(base)
        status = "provisional"
        # Unchecked OMR and unverified phrase boundaries prevent confirmed status.
        candidates.append(
            CadenceCandidate(
                cadence_id=f"c{len(candidates) + 1:04d}",
                type=cadence_type,
                label=label,
                arrival_event_id=arrival.event_id,
                departure_event_id=departure.event_id if departure else None,
                measure=arrival.measure,
                beat=arrival.beat,
                local_key=selected_key.tonic.name + " " + selected_key.mode,
                progression=(f"{departure.roman}-{arrival.roman}" if departure else arrival.roman),
                soprano_scale_degree=soprano_degree,
                cadential_six_four=cadential_six_four,
                evidence=sorted(set(evidence)),
                contradictions=contradictions,
                evidence_score=score,
                confidence_band=confidence_band(score),
                decision_status=status,
            )
        )
    return candidates


def build_review_queue(
    events: Sequence[HarmonicEvent], cadences: Sequence[CadenceCandidate]
) -> list[dict[str, Any]]:
    queue: list[dict[str, Any]] = []
    for event in events:
        if (event.structural and (event.confidence_band == "low" or event.warnings)) or (
            not event.structural and bool(event.warnings)
        ):
            queue.append(
                {
                    "item_type": "harmony",
                    "item_id": event.event_id,
                    "measure": event.measure,
                    "beat": event.beat,
                    "reason": "; ".join(event.warnings) or "low harmonic evidence",
                    "status": "needs_review",
                }
            )
    for cadence in cadences:
        if cadence.confidence_band != "high" or cadence.contradictions:
            queue.append(
                {
                    "item_type": "cadence",
                    "item_id": cadence.cadence_id,
                    "measure": cadence.measure,
                    "beat": cadence.beat,
                    "reason": "; ".join(cadence.contradictions)
                    or "formal phrase boundary requires human confirmation",
                    "status": "needs_review",
                }
            )
    return queue


def analyze_symbolic_score(
    input_path: Path,
    key_override: str | None,
    measure_range: tuple[int, int] | None,
    omr_status: str,
    pitch_state: str = "auto",
) -> tuple[Any, dict[str, Any], list[HarmonicEvent], list[CadenceCandidate], list[str]]:
    from music21 import chord, converter, expressions, harmony, instrument, key, note, pitch, roman, stream

    modules = {
        "chord": chord,
        "expressions": expressions,
        "harmony": harmony,
        "instrument": instrument,
        "key": key,
        "note": note,
        "pitch": pitch,
        "roman": roman,
        "stream": stream,
    }
    warnings: list[str] = []
    # Never trust music21's path cache for user-supplied evidence. A file can be
    # replaced while retaining an older mtime, which would otherwise let the
    # manifest hash describe new bytes while the analysis uses stale notation.
    parsed = converter.parse(str(input_path), forceSource=True)
    score = prepare_score(parsed, modules, warnings, pitch_state=pitch_state)
    if measure_range:
        score = score.measures(measure_range[0], measure_range[1])
        if not any(score.recurse().notes):
            raise AnalysisScopeError(
                f"no notes were found in requested measures {measure_range[0]}-{measure_range[1]}; "
                "check the printed/imported measure numbers"
            )
        warnings.append(f"analysis restricted to measures {measure_range[0]}-{measure_range[1]}")

    selected_key, key_info = estimate_key(score, key_override, modules)
    boundaries = boundary_map(score, modules)
    events = collect_harmonic_events(score, selected_key, boundaries, modules)
    cadences = detect_cadence_candidates(events, selected_key, modules)
    if not events:
        raise ValueError("MusicXML parsed, but no harmonic verticalities were found")
    structural_events = [event for event in events if event.structural]
    resolved_structural_events = [
        event for event in structural_events if event.roman != "unresolved"
    ]
    if not structural_events:
        warnings.append(
            "no structural three-note sonorities were found; the source may be monophonic "
            "or too sparse for automatic harmony analysis"
        )
    elif not resolved_structural_events:
        warnings.append(
            "structural sonorities were present, but none received a resolved Roman-numeral "
            "label; automatic harmony interpretation is unavailable"
        )
    if omr_status != "not_required":
        warnings.append(
            "OMR transcription is unchecked; all downstream labels remain provisional"
        )
    if key_info["source"] == "music21_key_estimate":
        warnings.append(
            "Roman numerals use one estimated global key; modulating passages need sectional re-analysis"
        )
    elif key_info["source"] == "symbolic_key_signature":
        warnings.append(
            "Roman numerals use one encoded score key; this metadata may not describe every local key"
        )
    return score, key_info, events, cadences, warnings


def analysis_payload(
    source_path: Path,
    symbolic_path: Path,
    omr_status: str,
    key_info: dict[str, Any],
    events: Sequence[HarmonicEvent],
    cadences: Sequence[CadenceCandidate],
    warnings: Sequence[str],
) -> dict[str, Any]:
    structural = [event for event in events if event.structural]
    resolved_structural = [event for event in structural if event.roman != "unresolved"]
    sufficient_harmony = bool(resolved_structural)
    return {
        "schema_version": "1.0",
        "analysis_version": ANALYSIS_VERSION,
        "source": {
            "path": str(source_path.resolve()),
            "sha256": sha256_file(source_path),
            "symbolic_path": str(symbolic_path.resolve()),
            "symbolic_sha256": sha256_file(symbolic_path),
        },
        "status": {
            "pipeline": (
                "review_required"
                if omr_status != "not_required" or not sufficient_harmony
                else "complete_symbolic"
            ),
            "omr": omr_status,
            "human_verified": False,
            "analysis_scope": (
                "harmonic_content_detected" if sufficient_harmony else "insufficient_harmonic_content"
            ),
        },
        "key": key_info,
        "warnings": list(warnings),
        "summary": {
            "raw_harmonic_events": len(events),
            "structural_harmonic_events": len(structural),
            "resolved_structural_harmonic_events": len(resolved_structural),
            "cadence_candidates": len(cadences),
            "high_evidence_cadence_candidates": sum(
                1 for cadence in cadences if cadence.confidence_band == "high"
            ),
        },
        "harmonic_events": [asdict(event) for event in events],
        "cadence_candidates": [asdict(cadence) for cadence in cadences],
        "review_queue": build_review_queue(events, cadences),
        "confidence_note": (
            "evidence_score is a deterministic heuristic score, not a calibrated probability "
            "or measured accuracy. OMR status is reported separately."
        ),
    }


def write_json(payload: dict[str, Any], output_path: Path) -> None:
    output_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def write_harmony_csv(events: Sequence[HarmonicEvent], output_path: Path) -> None:
    fields = [
        "event_id",
        "measure",
        "beat",
        "offset",
        "offset_in_measure",
        "duration",
        "pitches",
        "pitch_classes",
        "bass",
        "soprano",
        "chord_symbol",
        "roman",
        "scale_degree",
        "inversion",
        "beat_strength",
        "structural",
        "boundary_evidence",
        "evidence_score",
        "confidence_band",
        "decision_status",
        "warnings",
    ]
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for event in events:
            row = asdict(event)
            row["pitches"] = " ".join(event.pitches)
            row["pitch_classes"] = " ".join(str(item) for item in event.pitch_classes)
            row["boundary_evidence"] = " | ".join(event.boundary_evidence)
            row["warnings"] = " | ".join(event.warnings)
            writer.writerow({key: row.get(key) for key in fields})


def write_cadence_csv(cadences: Sequence[CadenceCandidate], output_path: Path) -> None:
    fields = [
        "cadence_id",
        "type",
        "label",
        "arrival_event_id",
        "departure_event_id",
        "measure",
        "beat",
        "local_key",
        "progression",
        "soprano_scale_degree",
        "cadential_six_four",
        "evidence_score",
        "confidence_band",
        "decision_status",
        "evidence",
        "contradictions",
    ]
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for cadence in cadences:
            row = asdict(cadence)
            row["evidence"] = " | ".join(cadence.evidence)
            row["contradictions"] = " | ".join(cadence.contradictions)
            writer.writerow({key: row.get(key) for key in fields})


def write_review_csv(queue: Sequence[dict[str, Any]], output_path: Path) -> None:
    fields = ["item_type", "item_id", "measure", "beat", "reason", "status"]
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(queue)


def _escape_cell(value: Any) -> str:
    return str(value if value is not None else "-").replace("|", "\\|").replace("\n", " ")


def write_markdown(payload: dict[str, Any], output_path: Path, language: str) -> None:
    bilingual = language == "bilingual"
    zh = language == "zh-Hant"
    title = "樂譜和聲分析 / Score Harmony Analysis" if bilingual else (
        "樂譜和聲分析" if zh else "Score Harmony Analysis"
    )
    limitations = "限制與狀態 / Limits and status" if bilingual else (
        "限制與狀態" if zh else "Limits and status"
    )
    cad_title = "終止式候選 / Cadence candidates" if bilingual else (
        "終止式候選" if zh else "Cadence candidates"
    )
    harmony_title = "結構和聲事件 / Structural harmonic events" if bilingual else (
        "結構和聲事件" if zh else "Structural harmonic events"
    )
    lines = [
        f"# {title}",
        "",
        f"- Source: `{payload['source']['path']}`",
        f"- Symbolic score: `{payload['source']['symbolic_path']}`",
        f"- OMR status: **{payload['status']['omr']}**",
        f"- Human verified: **{str(payload['status']['human_verified']).lower()}**",
        f"- Analysis key: **{payload['key']['label']}** ({payload['key']['source']})",
        "",
        f"> {payload['confidence_note']}",
        "",
        f"## {limitations}",
        "",
    ]
    for warning in payload["warnings"]:
        lines.append(f"- {warning}")
    if not payload["warnings"]:
        lines.append("- No pipeline warnings were recorded.")

    lines.extend(["", f"## {cad_title}", ""])
    cadences = payload["cadence_candidates"]
    if cadences:
        lines.extend(
            [
                "| ID | Type | Measure | Beat | Progression | Evidence band | Score | Status |",
                "|---|---|---:|---:|---|---|---:|---|",
            ]
        )
        for item in cadences:
            lines.append(
                "| {cadence_id} | {type} | {measure} | {beat} | {progression} | "
                "{confidence_band} | {evidence_score} | {decision_status} |".format(
                    **{key: _escape_cell(value) for key, value in item.items()}
                )
            )
    else:
        lines.append("No cadence candidates met the boundary gate.")

    lines.extend(["", f"## {harmony_title}", ""])
    lines.extend(
        [
            "| ID | Measure | Beat | Chord | Roman | Inversion | Evidence band | Score |",
            "|---|---:|---:|---|---|---:|---|---:|",
        ]
    )
    for item in payload["harmonic_events"]:
        if not item["structural"]:
            continue
        lines.append(
            "| {event_id} | {measure} | {beat} | {chord_symbol} | {roman} | {inversion} | "
            "{confidence_band} | {evidence_score} |".format(
                **{key: _escape_cell(value) for key, value in item.items()}
            )
        )
    lines.extend(
        [
            "",
            "## Review queue",
            "",
            f"{len(payload['review_queue'])} item(s) require human review. See `review_queue.csv`.",
            "",
        ]
    )
    output_path.write_text("\n".join(lines), encoding="utf-8")


def write_annotated_musicxml(
    score: Any, events: Sequence[HarmonicEvent], output_path: Path
) -> None:
    from music21 import expressions, stream

    annotated = copy.deepcopy(score)
    if not annotated.parts:
        raise ValueError("cannot annotate a score with no parts")
    target_part = annotated.parts[0]
    measure_lookup: dict[int | str | None, list[Any]] = defaultdict(list)
    for measure in target_part.getElementsByClass(stream.Measure):
        measure_lookup[measure.number].append(measure)

    occurrence: dict[int | str | None, int] = defaultdict(int)
    last_measure: int | str | None = object()  # type: ignore[assignment]
    selected_measure: Any | None = None
    for event in events:
        if not event.structural:
            continue
        if event.measure != last_measure:
            choices = measure_lookup.get(event.measure, [])
            idx = occurrence[event.measure]
            selected_measure = choices[min(idx, len(choices) - 1)] if choices else None
            occurrence[event.measure] += 1
            last_measure = event.measure
        if selected_measure is None:
            continue
        label = expressions.TextExpression(f"[AUTO] {event.roman}")
        label.placement = "above"
        selected_measure.insert(event.offset_in_measure, label)
    annotated.write("musicxml", fp=str(output_path))


def deterministic_summary(payload: dict[str, Any]) -> dict[str, Any]:
    """Return path/timestamp-free fields for reproducibility checks."""
    return {
        "schema_version": payload["schema_version"],
        "analysis_version": payload["analysis_version"],
        "status": payload["status"],
        "key": payload["key"],
        "warnings": payload["warnings"],
        "summary": payload["summary"],
        "harmonic_events": payload["harmonic_events"],
        "cadence_candidates": payload["cadence_candidates"],
        "review_queue": payload["review_queue"],
    }
