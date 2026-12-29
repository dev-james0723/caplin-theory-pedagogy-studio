#!/usr/bin/env python3
"""Generate small synthetic MusicXML fixtures with no third-party score content."""

from __future__ import annotations

from pathlib import Path

from music21 import bar, chord, clef, key, meter, stream


HERE = Path(__file__).resolve().parent
CADENCE_OUTPUT = HERE / "fixtures" / "cadence-suite.musicxml"
MODULATION_OUTPUT = HERE / "fixtures" / "modulation-suite.musicxml"


def add_chord(measure: stream.Measure, pitches: list[str], quarter_length: float) -> None:
    item = chord.Chord(pitches, quarterLength=quarter_length)
    measure.append(item)


def make_measure(number: int, sonorities: list[tuple[list[str], float]], boundary: str | None) -> stream.Measure:
    measure = stream.Measure(number=number)
    if number == 1:
        measure.insert(0, clef.BassClef())
        measure.insert(0, meter.TimeSignature("4/4"))
        measure.insert(0, key.Key("C"))
    for pitches, duration in sonorities:
        add_chord(measure, pitches, duration)
    if boundary:
        measure.rightBarline = bar.Barline(boundary)
    return measure


def build_cadence_suite() -> stream.Score:
    score = stream.Score(id="cadence-suite")
    part = stream.Part(id="P1")
    part.partName = "Synthetic reduction"

    # Weak mid-measure V-I: intentionally not a cadence.
    part.append(
        make_measure(
            1,
            [
                (["C3", "E3", "G3", "C5"], 1.0),
                (["G2", "D3", "F4", "B4"], 0.5),
                (["C3", "E3", "G4", "C5"], 0.5),
                (["D3", "F3", "A3", "D5"], 1.0),
                (["G2", "D3", "G4", "B4"], 1.0),
            ],
            None,
        )
    )
    # PAC: V7-I, both root position, tonic in soprano.
    part.append(
        make_measure(
            2,
            [
                (["G2", "D3", "F4", "B4"], 2.0),
                (["C3", "E3", "G4", "C5"], 2.0),
            ],
            "double",
        )
    )
    # IAC: authentic arrival with scale degree 3 in soprano.
    part.append(
        make_measure(
            3,
            [
                (["G2", "D3", "F4", "B4"], 2.0),
                (["C3", "G3", "C4", "E5"], 2.0),
            ],
            "double",
        )
    )
    # HC with cadential six-four preparation.
    part.append(
        make_measure(
            4,
            [
                (["G2", "C4", "E4", "G4"], 2.0),
                (["G2", "D4", "G4", "B4"], 2.0),
            ],
            "double",
        )
    )
    # DC: V7-vi.
    part.append(
        make_measure(
            5,
            [
                (["G2", "D3", "F4", "B4"], 2.0),
                (["A2", "E3", "A4", "C5"], 2.0),
            ],
            "double",
        )
    )
    # Plagal-motion candidate.
    part.append(
        make_measure(
            6,
            [
                (["F2", "C4", "F4", "A4"], 2.0),
                (["C3", "G3", "C4", "E4"], 2.0),
            ],
            "final",
        )
    )
    score.insert(0, part)
    return score


def build_modulation_suite() -> stream.Score:
    score = stream.Score(id="modulation-suite")
    part = stream.Part(id="P1")
    part.partName = "Synthetic modulation reduction"
    c_material = [
        (["C3", "E3", "G3", "C5"], 2.0),
        (["G2", "D3", "F4", "B4"], 2.0),
    ]
    g_material = [
        (["G2", "B3", "D4", "G4"], 2.0),
        (["D3", "A3", "C4", "F#4"], 2.0),
    ]
    for number in range(12, 25):
        measure = stream.Measure(number=number)
        if number == 12:
            measure.insert(0, clef.BassClef())
            measure.insert(0, meter.TimeSignature("4/4"))
            measure.insert(0, key.Key("C"))
        if number == 17:
            measure.insert(0, key.Key("G"))
        material = c_material if number < 17 else g_material
        for pitches, duration in material:
            add_chord(measure, pitches, duration)
        if number in {16, 24}:
            measure.rightBarline = bar.Barline("double" if number == 16 else "final")
        part.append(measure)
    score.insert(0, part)
    return score


def main() -> int:
    CADENCE_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    build_cadence_suite().write("musicxml", fp=str(CADENCE_OUTPUT))
    build_modulation_suite().write("musicxml", fp=str(MODULATION_OUTPUT))
    print(CADENCE_OUTPUT)
    print(MODULATION_OUTPUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
