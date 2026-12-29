---
name: score-harmony-analyzer
description: Convert printed Western sheet-music PDFs or images, MusicXML/MXL, and MuseScore files into reviewable symbolic notation and an automatic first-pass harmonic analysis. Use this skill whenever the user asks to read notes from a score, perform music OMR, identify chords or Roman numerals, find PAC/IAC/HC/DC cadences, inspect tonal harmony, annotate a score, or analyze scanned classical notation - even when they simply attach a score and ask what the harmony is. Do not use it for audio-only transcription, tablature, handwritten notation, or purely historical program notes.
---

# Score Harmony Analyzer

Turn a score image into symbolic evidence before interpreting it. Ordinary text OCR does not understand staves, voices, durations, accidentals, or ties; use the OMR stage for PDF/image inputs.

## Quick start

Resolve the directory containing this `SKILL.md` as the skill root; do not assume
the current working directory is the skill directory.

1. Run the deterministic preflight before promising automatic transcription:

   ```bash
   cd /path/to/score-harmony-analyzer
   python3 scripts/score_harmony.py --doctor
   ```

2. Run the complete pipeline in a new output folder:

   ```bash
   python3 scripts/score_harmony.py INPUT_SCORE \
     --output OUTPUT_FOLDER \
     --language bilingual
   ```

3. Open `analysis/annotated.musicxml` (or each `analysis-unit-NN/annotated.musicxml`) in MuseScore and compare several exposed pitches, accidentals, barlines, voices, and rhythms against the source. Report `validation_unavailable` if visual comparison cannot be performed.

If `music21` or `jsonschema` is missing, create an isolated virtual environment
outside the skill folder, install `requirements.txt`, and invoke the scripts with
that environment's Python. Do not install packages into the system interpreter.

## Input routing

- For `.pdf`, `.png`, `.jpg`, `.jpeg`, `.tif`, `.tiff`, or `.bmp`, require Audiveris and run its batch OMR export.
- For `.musicxml`, `.xml`, or `.mxl`, skip OMR and analyze the symbolic score directly.
- For `.mscz` or `.mscx`, use MuseScore CLI to export MusicXML before analysis.
- For audio-only input, stop and explain that audio transcription is a different workflow.
- For handwritten scores, tablature, graphic notation, or highly non-standard contemporary notation, do not claim automated reliability; offer a manual, bounded review instead.

Read `references/omr-runtime.md` when Audiveris is missing or fails. Read `references/analysis-method.md` before changing the harmonic or cadence heuristics. Read `references/output-contract.md` when integrating the JSON/CSV output with another system.

## Workflow

### 1. Establish scope

Use printed Common Western Music Notation as the supported default. If the user gives a key, movement, or measure range, pass it explicitly:

```bash
python3 scripts/score_harmony.py score.pdf -o analysis \
  --key "E-flat major" --measures 34-48 --pitch-state auto
```

Without an explicit key, the script estimates one and records that choice. For modulating excerpts, analyze shorter ranges with a supplied local key rather than forcing one global key over the whole work.

### 2. Preserve source evidence

Write all generated files to a dedicated output folder. Keep the Audiveris `.omr` project because it retains correction information that MusicXML cannot. Never replace or modify the user's source score.

### 3. Run OMR when needed

The script invokes Audiveris in headless batch mode and captures its log. Treat a produced `.mxl` as a draft transcription, not ground truth. If OMR fails, return the log and dependency/status report instead of inventing notes from an unread score.

### 4. Analyze symbolic music

The script converts transposing parts to sounding pitch when the MusicXML contains instrument transposition data, excludes unpitched-only parts, chordifies verticalities, and labels each viable event in the selected tonal key. It retains both raw events and a structural subset so passing tones do not silently become equally weighted harmonies.

### 5. Detect cadence candidates

Use pattern plus boundary evidence:

- PAC candidate: root-position V(7)-I, final tonic in the soprano, and plausible boundary evidence.
- IAC candidate: V(7)-I with a non-tonic soprano or an inverted arrival/departure.
- HC candidate: root-position V at a plausible boundary without an immediate tonic resolution.
- DC candidate: V(7)-vi in major or V(7)-VI in minor.
- Plagal-motion candidate: IV-I; do not automatically equate every IV-I with a formal cadence.

Phrase structure is not derivable from chord labels alone. Keep the word `candidate` and expose evidence and confidence.

### 6. Validate before interpretation

Before presenting conclusions:

- confirm the OMR process exited successfully and produced parseable MusicXML;
- reopen `annotated.musicxml` with music21;
- where MuseScore is available, render or open the annotation for visual review;
- spot-check at least the first, middle, and last analyzed systems against the source;
- distinguish `OMR status` from `analysis confidence` in the receipt.

If the source is orchestral, explicitly check transposing instruments and the lowest sounding bass. If the score modulates, state which measures use an estimated rather than supplied key.

## Output contract

Expect these files:

```text
OUTPUT_FOLDER/
├── manifest.json
├── analysis/
│   ├── analysis.md
│   ├── analysis.json
│   ├── harmony.csv
│   ├── cadences.csv
│   ├── review_queue.csv
│   ├── normalized.musicxml
│   └── annotated.musicxml
└── omr/
    ├── *.mxl
    ├── *.omr
    └── audiveris.log
```

When a prerequisite is missing, expect `manifest.json`, `prerequisites.json`, and
`prerequisites.md` only. A partial or failed run keeps its evidence and adds
`failure.json` plus `failure.md`; do not treat those folders as completed analyses.

The Markdown report should lead with limitations and cadence candidates, then give the structural harmonic table. Use measure and beat references; never imply that a confidence score measures objective musical truth.

## Safety and honesty boundaries

- Never use ordinary text OCR as a substitute for OMR.
- Never silently continue from failed or missing OMR output.
- Never label the transcription `verified` without comparing it with the source.
- Never present cadence candidates as a substitute for phrase/form analysis.
- Do not upload copyrighted or private scores to third-party services unless the user explicitly authorizes that transfer. This candidate uses local tools by default.
- Preserve source files and write only to a dedicated analysis folder.

## Validation commands

```bash
python3 scripts/score_harmony.py --doctor
python3 -m unittest discover -s tests -p 'test_*.py'
python3 scripts/score_harmony.py tests/fixtures/cadence-suite.musicxml \
  --output /tmp/score-harmony-test --key "C major" --language bilingual
python3 scripts/validate_run.py /tmp/score-harmony-test
```
