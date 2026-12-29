# Theory Pedagogy Artifact Lab

Use this workflow when a Theory Pedagogy task needs real musical artifacts rather than text-only explanation.

The Artifact Lab reuses the shared tutor framework and the already-installed music pipelines. Do not create a second notation, OMR, or lecture-audio engine inside this skill.

## 1. Theory Example Generator

Use this when a concept benefits from a controlled audible/visible comparison.

Command:

    python3 scripts/artifact_lab.py generate-example "tonicization vs modulation" -o OUTPUT

Add --render when local Verovio/PyMuPDF/MuseScore rendering is available and the task needs engraved PDF/SVG, verified MIDI, and a local WAV synthesized from the same MusicXML:

    python3 scripts/artifact_lab.py generate-example "triad inversions" -o OUTPUT --render

Built-in first-cut contrast sets:

- tonicization vs modulation
- cadence vs dominant arrival
- triad inversions

The shared framework also exposes an exact symbolic piano builder so later concepts can be authored from explicit pitches/durations instead of image generation.

Rules:

- MusicXML is the editable authority for generated notation.
- Engraving, MIDI, and rendered WAV must derive from that same MusicXML. If MuseScore audio rendering is unavailable, record `validation_unavailable` rather than substituting generated music.
- Generated examples are assistant-created pedagogical material, never course evidence.
- Label every generated model as requiring analytical review.
- Prefer the smallest example that preserves the concept's necessary context.
- When comparing A/B examples, hold irrelevant features constant where musically valid.
- Never use an image generator to represent exact notes.

## 2. Universal Score Reader

Use this whenever exact pitch, rhythm, bass, harmony, Roman numeral, cadence, or measure-level evidence matters.

For MusicXML:

    python3 scripts/artifact_lab.py read-score SCORE.musicxml \
      --source-id SOURCE_ID \
      -o OUTPUT

For PDF/image/MXL/MuseScore input, the same command routes through the installed score-harmony-analyzer and therefore uses OMR/conversion rather than ordinary OCR:

    python3 scripts/artifact_lab.py read-score SCORE.pdf \
      --source-id SOURCE_ID \
      -o OUTPUT

Optional bounded local-key/range hints:

    --key "G major" --measures 12-28

Rules:

- MusicXML may be parsed directly into anchored symbolic observations.
- Printed notation must use the OMR pipeline.
- Install the required Tesseract OCR language data through Audiveris `Tools → Languages` or point `TESSDATA_PREFIX` at compatible locally installed language data. Confirm actual OMR on an original synthetic fixture before processing a learner's score. [Official OCR language setup](https://audiveris.github.io/audiveris/_pages/guides/main/languages/).
- A successful OMR export is still a draft transcription until visual source comparison verifies it.
- The analyzer's exit 2 can indicate a completed draft requiring review. The adapter accepts it only with a matching review-required manifest, source hash and complete symbolic-output records. Other exit statuses or invalid/incomplete receipts remain unavailable.
- Keep OMR status separate from harmonic/analytical confidence.
- Never invent unread notes, bass lines, accidentals, barlines, voices, or measures.
- Handwritten, graphic, tablature, or highly non-standard notation stays manual/review-gated.

## 3. Lecture Music Mapper

Use this whenever a lecture/class/lesson recording contains music, even if a transcript only says [music].

Command:

    python3 scripts/artifact_lab.py map-lecture LECTURE_AUDIO \
      -o OUTPUT \
      --known-score SCORE.musicxml

When timestamped transcript segments are available, provide a JSON list containing:

    segment_id, start_seconds, end_seconds, text, locator

and run:

    --transcript-segments TRANSCRIPT_SEGMENTS.json

The pipeline preserves:

lecture timestamp
-> nearby instructor statement
-> music region
-> candidate/confirmed work identity
-> known-score alignment
-> measure/beat evidence
-> Theory Pedagogy retrieval map

Policy:

- Prefer known-score alignment whenever a reliable score is available.
- Piece identification comes before AMT when the work is unknown.
- Semantic identification alone is never verified identity.
- Basic Pitch/AMT note output is supplementary evidence, never verified notation.
- Weak/below-threshold alignment cannot create a measure mapping.
- Only verified/probable mappings may be written into persistent passage links.
- External Google semantic identification is OFF by default. Use --allow-external-google only when the user's authorization covers sending the selected excerpt externally.

## Evidence layers

Never merge these:

1. verified/authoritative score evidence;
2. audio-derived identification/alignment/note evidence;
3. instructor/course interpretation;
4. assistant analytical/pedagogical inference;
5. assistant-generated teaching examples.

When a generated example is used to explain a professor's point, cite the professor/course evidence separately and label the generated example as illustrative.

## Doctor

Before a substantial artifact task, check routing without processing private media:

    python3 scripts/artifact_lab.py doctor

A doctor result only proves that the shared framework and entry scripts are present. It does not prove that Audiveris, Verovio, Basic Pitch, alignment runtimes, or a particular source will pass.

For this installed revision, doctor also verifies the imported shared package, pinned framework commit and unchanged source tree. Missing imports, a changed default runtime or missing adapters return `incomplete` with exit code 2. The adapter itself lives in this skill, so it does not depend on an untracked framework `cli.py`. `TUTOR_FRAMEWORK_ROOT` remains an explicit override and is reported separately from the default pin.

Generated `manifest.json` files must parse as JSON, including when `--render` is omitted. A successful PDF/image/conversion subprocess still returns `review_required: true`; a failed lecture subprocess cannot promote a partial manifest into passage links. See `local-runtime-validation.md` for the bounded installed checks.
