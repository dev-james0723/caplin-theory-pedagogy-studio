# Packaged validation snapshot

Candidate version: `0.2.0-candidate`  
Validated: 2026-09-02

- Skill metadata/structure: passed
- Python compile: passed
- Regression suite: 30/30 passed
- Symbolic end-to-end fixture: passed
- JSON Schema, manifest/hash, ID, MusicXML reparse, and annotation semantic checks: passed
- MuseScore 4.4.2 annotation render: passed
- Synthetic with-skill eval: 4/4 passed
- Real OMR: `validation_unavailable` because Audiveris was not installed or licensed

The supplied 11-page Mozart PDF correctly produced a structured
`prerequisites_missing` receipt without fabricated notes. Optical recognition
and source-versus-transcription review remain mandatory after Audiveris is
installed with the user's approval.

See the candidate repository's top-level `VALIDATION.md` for exact commands,
hashes, environment details, not-done items, and residual risks.
