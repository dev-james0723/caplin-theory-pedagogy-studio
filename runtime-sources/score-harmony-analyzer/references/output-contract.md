# Output contract

## Run states

| State | Meaning |
|---|---|
| `complete_symbolic` | A supplied symbolic score was parsed and analyzed. Human musical review may still change labels. |
| `review_required` | OMR is unchecked, or symbolic input lacks enough harmonic content for a complete automatic interpretation. Inspect `status.analysis_scope`. |
| `prerequisites_missing` | A required local component is absent or cannot launch. |
| `invalid_input` | The input or requested measure/page scope is unsupported, unsafe, or empty. |
| `processing_failed` | A stage failed or produced no valid output. |
| `validation_failed` | Outputs were written but could not be reopened or cross-checked. |

Suggested exit codes are 0 complete symbolic, 2 review required, 3 prerequisites missing, 4 invalid input, 5 processing failure, and 6 validation failure.

## Core files

- `manifest.json`: source hash, arguments, dependency versions, stage state, and unit paths.
- `analysis/analysis.json`: canonical analysis record.
- `analysis/analysis.md`: human-readable report.
- `analysis/harmony.csv`: all raw and structural harmonic events.
- `analysis/cadences.csv`: cadence candidates.
- `analysis/review_queue.csv`: low-confidence or contradictory items.
- `analysis/annotated.musicxml`: a copy with `[AUTO]` Roman labels.
- `omr/audiveris.log`, `.omr`, `.mxl`: transcription evidence and recovery material.
- `mxl-selection.json`: declared root member and hashes when an `.mxl` archive was materialized for analysis.

When a required local component is missing, the root contains `manifest.json`,
`prerequisites.json`, and `prerequisites.md`; no `analysis/` folder is created.

If Audiveris exports more than one symbolic unit, each receives its own `analysis-unit-NN/` folder and the root receives `analysis-index.json` and `analysis-index.md`.

## Stable fields

Every harmonic event contains:

```text
event_id, measure, beat, global offset, measure offset, duration,
pitches, pitch classes, bass, soprano, chord symbol, Roman numeral,
scale degree, inversion, beat strength, structural flag,
boundary evidence, evidence score, confidence band, decision status, warnings
```

Every cadence candidate contains:

```text
cadence_id, type, label, arrival/departure event IDs, measure, beat,
local key, progression, soprano scale degree, cadential 6/4 flag,
evidence, contradictions, evidence score, confidence band, decision status
```

## Integration rules

- Treat `analysis.json` as canonical; CSV and Markdown are views.
- Join records by IDs, not row order.
- Do not interpret `evidence_score` as probability.
- Preserve `decision_status` and `omr` status in downstream displays.
- Never drop the review queue merely because an output file exists.
