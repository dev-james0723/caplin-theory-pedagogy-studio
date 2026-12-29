# Acceptance and truthful receipts

## Skill integrity

- `scripts/verify_install.py` checks the wrapper, required shared renderer/QA resources and all 41 vendored file hashes. `--check-links` is only for a genuinely installed shared skill; do not run it to claim a staged candidate is installed.
- Run `tests/test_contract.py` with the actual Node runtime. It checks rejection of changed score hashes, malformed XML, early reveal/marking, overlapping clean scores, unsupported effects/content, invalid text and output overwrites. These tests do not establish visual or musical correctness.
- Keep the upstream AGPL source and license unchanged. Inspect the [runtime and dependency limitations](research-receipt.md) before use beyond local testing.

## Per-deck gates


### Mandatory PowerPoint audience-clean rule — JAMES-PPT-NO-CORNER-CHROME (2026-12-09)

For every PowerPoint/PPTX or teaching deck for James, including new decks, revisions, imported templates and template-derived layouts, apply this persistent user preference before all decorative template conventions. It is a release requirement, not an optional style suggestion.

- **No decorative top-left eyebrow, kicker, small subtitle, section tag, or presenter-only timing label.** Examples to omit: `Q&A · separate 8:00–10:00`, `02 / LISTEN`, and redundant section names. Keep the real slide title and any substantively necessary explanatory text in the main content hierarchy.
- **No visible slide/page numbering or internal slide IDs in the bottom-right or elsewhere as decorative chrome.** Examples to omit: `V09`, `09`, `Slide 9`, and `09/12`. Stable IDs may remain in the master/spec, filenames, notes or other non-projected production metadata.
- Put presentation timing, section cues, slide IDs, and delivery instructions in speaker notes, the outline, or presenter-only metadata, never on the audience canvas by default.
- Preserve meaningful score/measure/beat numbers, musical analysis labels, figure captions, source citations and credits, substantive data/version references, and actual slide titles. Do not delete legitimate content merely because it is small or near a corner. Only include the otherwise prohibited audience-facing chrome if James explicitly requests it for that deck.
- During authoring, omit the corresponding text objects from the editable PPTX and audience HTML/spec; do not merely hide them with white text, cropping or off-slide positioning. Check slide masters/layouts, imported templates and all individual slides. Existing style samples and upstream template decoration are references only; this rule overrides them.
- **Before delivery:** inspect each slide's editable text objects and rendered audience view for both categories, including the title and Q&A slides. Remove any violations, render again, and confirm the expected content remains. Record PASS/FAIL/NOT RUN truthfully; never claim visual QA without performing it.


1. **Shared content:** IDs/order, text, tables, notes, asset identities and source hashes match the master; both formats exist when both are requested. Unsupported properties must fail visibly.
2. **PowerPoint structure:** inspect native text boxes, shapes, tables, pictures, notes and any declared native transition in the PPTX package. PowerPoint picture objects are not editable musical notation. Re-open/edit in a compatible application when available and record the application actually used.
3. **Visual correspondence:** use `qa-dual.py` or equivalent to render every HTML and PPTX slide at the same size, then inspect all side-by-side images. Diagnose clipping, score scale, line wrapping, text baselines, contrast and fonts. Pixel difference is a diagnostic, not a pass/fail substitute for human review.
4. **Music:** compare the exact original MusicXML and engraving; verify clefs, pitches, rhythms, accidentals, key, meter, analysis and meaning against the source. Check the clean stage has no pre-existing markings or answer leak. Mark generated/OMR-derived notation as requiring review until independently checked.
5. **Presenter and effects:** check slide navigation, notes correspondence, offline behavior and browser motion separately. Native `<p:fade/>` in a file is structural evidence, not proof that PowerPoint plays it correctly. Test actual audience/presenter display routing and projector readability in person when required.
6. **Privacy:** HTML contains speaker notes; MusicXML and images may be private. Do not upload or publish them without authorization.

For each gate report `PASS`, `FAIL`, `NOT RUN`, or `NOT APPLICABLE` with the actual tool/application. A local screenshot, package check, or successful export cannot establish release readiness, native PowerPoint behavior or pedagogical accuracy by itself.
