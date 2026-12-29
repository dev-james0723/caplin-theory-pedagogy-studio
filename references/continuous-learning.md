# Continuous learning protocol

This skill supports explicit persistent learning without rewriting its behavioral instructions.

## Trigger

Enter Learn mode when the user says **learn this**, asks to remember/retain/add course material, or clearly supplies a Theory Pedagogy source for future reuse. If the user says **do not save**, **session only**, or equivalent, use the material only in the current conversation.

## Source handling

1. Preserve the original source and compute a SHA-256 checksum.
2. Deduplicate exact repeats and version changed resources with the same logical title.
3. Keep source type and authority separate: official course material, instructor/class evidence, student work, external research, machine transcription, or AI synthesis.
4. Never silently promote student or AI text into instructor/course authority.
5. Store newly learned material under ~/.local/share/theory-pedagogy-assistant/. Do not append raw course content to SKILL.md.

## Transcript and recording packages

- If a reliable transcript is supplied with a recording, preserve both but use the supplied transcript as text evidence unless the user asks for retranscription.
- If audio/video arrives without a transcript, archive the text layer as `pending_transcription`; never pretend speech was transcribed when it was not.
- When the recording contains musical demonstrations, use `scripts/artifact_lab.py map-lecture` so music spans remain first-class evidence instead of collapsing to `[music]`.
- Prefer a supplied/authoritative MusicXML score with `--known-score`; only verified/probable alignment may create a persistent passage link.
- Semantic piece identification and Basic Pitch/AMT remain candidate evidence. External semantic audio transfer is disabled by default.
- Preserve timestamps, speaker identity, ASR uncertainty, music-region review state, and score-alignment uncertainty only when actually available.

## Score packages

Use `scripts/artifact_lab.py read-score` whenever a learned source depends on exact notation. MusicXML is read through the shared symbolic framework; printed Western-notation PDF/images and conversion formats route through the installed `score-harmony-analyzer`. Preserve the original score, Artifact Lab receipt, analyzer artifacts and review status. OMR and harmonic labels are reviewable evidence, not final truth.

Keep these layers separate:

1. verified score evidence;
2. OMR/conversion-derived symbolic evidence awaiting source review;
3. instructor/course interpretation from transcript or course materials;
4. assistant analytical/pedagogical inference;
5. assistant-generated symbolic teaching examples, which are never course evidence.

## Transcript to score mapping

A mapping between transcript language and score measures must be one of:

- verified: direct evidence identifies the passage;
- probable: multiple clues support the mapping but one element remains uncertain;
- unresolved: insufficient evidence; do not attach the claim to a measure range.

Never manufacture a timestamp, measure number, speaker, pitch, chord, or mapping.

## Structured intelligence

Use the SQLite intelligence index for Sources -> Lecture Segments -> Concepts -> Pedagogy Methods -> Musical Pieces/Passages -> Claims -> Connections. Rebuildable indexes are not the source of record; original/derived files and the manifest are.

Require at least two independent correction events before describing a recurring student error pattern. Require at least two independent instructor evidence instances before generalizing a recurring professor emphasis. Preserve counterexamples.

## Ingestion receipt

After learning, report title, version, status, authority, unresolved gaps, and retrieval verification. A successful archive with pending_extraction or pending_transcription is not equivalent to searchable learning.
