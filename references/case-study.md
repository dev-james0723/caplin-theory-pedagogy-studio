# Case study: from OCR textbook to evidence-based tutor

## Original goal

Create a private tutor that can explain Caplin's theory in Cantonese and analyse student-submitted scores, with sentence and period as the highest-priority topics.

## Constraints

- The book arrived as four OCR Markdown exports rather than a searchable clean edition.
- Musical examples are primarily remote image links; the notation itself is usually absent from the text layer.
- OCR corrupts some Roman numerals, accidentals, figured bass, headings, and words at page boundaries.
- The result must teach the reasoning, not merely output labels.
- Copyrighted source prose should be paraphrased, not copied into the skill.

## Working method

1. Audit all four source chunks and record their line, word, byte, and image-link counts.
2. Read every text line and build four paraphrased knowledge maps with chapter coverage, concepts, diagnostics, edge cases, Cantonese teaching cues, retrieval keywords, and source-line anchors.
3. Convert Caplin's functional priorities into a score-analysis protocol: establish real measures and tonal context; map harmony/cadences; identify ideas and phrase functions; only then assign theme and movement-level labels.
4. Add an explicit sentence/period/hybrid decision guide so symmetry alone cannot determine the answer.
5. Add source-honesty rules for cropped scores and image-only textbook examples.
6. Test the tutor on a normative sentence, a normative period, and a misleading `V–I = cadence` claim.

## Analytical design choice

The tutor treats form as an organization of functions rather than a pattern of measure counts. Its evidence chain is:

`visible score → harmony/cadence + motive/grouping → phrase function → theme type → thematic function → movement section`

This prevents common mistakes such as calling every `V–I` a cadence, every `2+2+4` a sentence, every return of main-theme material a recapitulation, or every agitated sequence a development core.

## Known limits

- Full-text ingestion is complete for the supplied Markdown, but it is not equivalent to note-by-note transcription of the 1,048 linked score images.
- Exact pitch, voicing, inversion, articulation, register, and measure details must be verified from a submitted score or the original example image.
- Analytical ambiguity is real. The skill is designed to expose evidence and confidence rather than manufacture certainty.

## Execution state

This directory is a **candidate**, not an installed skill. Installation or publication requires the user's explicit confirmation.
