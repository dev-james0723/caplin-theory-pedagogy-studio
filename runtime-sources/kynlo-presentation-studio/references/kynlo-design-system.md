# Kynlo Labs slide design system v1.0

## Design principle
The audience should see the MUSICAL OR INTELLECTUAL RELATION, not the presenter's markup. Meaningful restraint outranks decorative polish. Produce presentations that could plausibly have been built by a careful university instructor/pianist, not an AI design preset.

## Global layout


### Mandatory PowerPoint audience-clean rule — KYNLO-PPT-NO-CORNER-CHROME (2026-12-09)

For every PowerPoint/PPTX or teaching deck, including new decks, revisions, imported templates and template-derived layouts, apply this persistent user preference before all decorative template conventions. It is a release requirement, not an optional style suggestion.

- **No decorative top-left eyebrow, kicker, small subtitle, section tag, or presenter-only timing label.** Examples to omit: `Q&A · separate 8:00–10:00`, `02 / LISTEN`, and redundant section names. Keep the real slide title and any substantively necessary explanatory text in the main content hierarchy.
- **No visible slide/page numbering or internal slide IDs in the bottom-right or elsewhere as decorative chrome.** Examples to omit: `V09`, `09`, `Slide 9`, and `09/12`. Stable IDs may remain in the master/spec, filenames, notes or other non-projected production metadata.
- Put presentation timing, section cues, slide IDs, and delivery instructions in speaker notes, the outline, or presenter-only metadata, never on the audience canvas by default.
- Preserve meaningful score/measure/beat numbers, musical analysis labels, figure captions, source citations and credits, substantive data/version references, and actual slide titles. Do not delete legitimate content merely because it is small or near a corner. Only include the otherwise prohibited audience-facing chrome if the recipient explicitly requests it for that deck.
- During authoring, omit the corresponding text objects from the editable PPTX and audience HTML/spec; do not merely hide them with white text, cropping or off-slide positioning. Check slide masters/layouts, imported templates and all individual slides. Existing style samples and upstream template decoration are references only; this rule overrides them.
- **Before delivery:** inspect each slide's editable text objects and rendered audience view for both categories, including the title and Q&A slides. Remove any violations, render again, and confirm the expected content remains. Record PASS/FAIL/NOT RUN truthfully; never claim visual QA without performing it.

- Aspect ratio: 16:9 unless required otherwise.
- Default: paper-white or off-white canvas, very dark text, one restrained semantic accent. Avoid gratuitous high-saturation Swiss template accents in academic mode. For production and startup talks, choose a coherent Guizang preset and stay consistent.
- Use strong hierarchy with 1 point per slide. Sample projected sizes: heading 32–44 pt; body 22–28 pt; credits/footnotes 14–16 pt when legible. For complex music notation prioritize staff/accidental visibility over arbitrary type-size rules.
- Align consistently, use generous margins and whitespace. Prefer quiet visual pacing to cards/grids everywhere.
- Animation and slide transitions: off by default, unless they carry stepwise revelation that improves learning. Avoid fancy WebGL for formal teaching; use static/low-power background.
- No thin colored line beneath every heading, no decorative arrows, unnecessary circles, floating stickers, random icons, gratuitous boxes, rainbow-coded notes, gratuitous gradients, stock images or decorative callouts.
- A plain slide containing a question, a score or a short listening instruction is allowed and often optimal. Never force one image per slide.
- Keep speaker notes clear, useful and distinct from on-screen content. All lecture-only prompts, answers and explanatory detail belong in the notes, not as leaked answers on the projected slide.

## Marking budget (academic)
- **Stage 0:** show a pristine score or unannotated faithful excerpt (with provenance). Do not obscure any beam, accidental, articulation, tie, ledger line, phrase marking, staff or label.
- **Stage 1:** ask what to hear/notice. Reveal only an essential note, pair, voice, chord or boundary. One semantic accent maximum when practical.
- **Stage 2:** after discussion, add a second contrast only if it truly advances the conclusion. Prefer reproducing the excerpt on a subsequent slide rather than writing over the original.
- **Stage 3:** remove highlights for a transfer/example/check. Students should demonstrate understanding without your markup.
- Any added mark must have an explicit meaning; explain why it is there, why one is enough, and how it affects what the student should notice. A score highlight is not a decorative flourish.
- Original PDF/scan/musicxml source is immutable; mark a copy only. Label original vs modified. Avoid misleading pseudo-handwritten marks.

## Which Guizang style?
- Scholarly/score presentation: start from a restrained adaptation of Style A or B, or a native editable PPTX. Text-only, static and clean-score slides are intentional and permitted. Remove optional WebGL; avoid neon Swiss accents if they distract.
- Music literature and cultural talks: editorial Style A may suit archival photographs and citations, but respect historical source fidelity.
- D Festival product/strategy: Style B for information architecture, Style A for narrative/event highlights, always truthful screenshots/data.
- Rafii/Kynlo/STELRO engineering: sober grid, real diagrams, version labels and status qualifiers. No implied verification from a concept rendering.
- Presentations need not share one universal look, but they must share the Studio’s restraint and integrity.

## Revision contract
1. List the EXACT requested changes.
2. Preserve all approved material, interactive activities and correct analyses outside the requested scope.
3. Make the smallest meaningful change and compare affected slide IDs against the prior version.
4. Do not silently simplify away a necessary voice-leading explanation, learning objective, source citation or teacher requirement.
5. Provide before/after and a render/notation QA result. Preserve earlier artifact versions until explicitly authorized to remove them.

## Accessibility and presentation hygiene
- High color contrast, comfortable projection sizes, sensible tab/keyboard navigation in HTML, legible score cropping, offline fallback where needed.
- Include meaningful alt text/caption for images and audio cue descriptions; source identity for all archival images.
- No auto-advance during live teaching unless explicitly requested.
- Avoid placing crucial source references under footer/clipped areas; distinguish score source from analytical interpretation.