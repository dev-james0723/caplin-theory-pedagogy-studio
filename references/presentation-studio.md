# Presentation Studio — Kynlo Presentation Studio

## Spoken script companion

For all spoken scripts and full speaker notes, automatically read the registered kynlo-spoken-script skill before drafting and final review. On this Mac use ~/.agents/skills/kynlo-spoken-script/SKILL.md. Keep intentional natural speech details, render every filler BLUE, and preserve the semantic colors in supported speaker-note runs or a colored companion DOCX/HTML. Default to roughly 70% or more presenter-led introduction/explanation and up to 30% questions/interaction by planned delivery time, including question wording, waits, responses and interactive follow-ups. Count rhetorical/self-answered questions too, and report unrelated media or breaks separately rather than diluting the ratio. Use fewer questions when appropriate; whole slides can be declarative. State observations directly, avoid repeated engagement checks and obligatory question openings/endings, and include a smooth continuation if nobody answers. Follow a different explicit current brief or verified assignment when applicable; do not inherit an unrelated activity ratio. Keep course evidence and the existing presentation engine. Presenter colors do not change the audience slide design.


Use this integrated workflow whenever the user requests a PowerPoint/PPT/PPTX or teaching presentation through Theory Pedagogy. Course discussion alone does not request a deck. Theory Pedagogy owns content, source evidence and musical judgment; the shared Kynlo Presentation Studio module owns visual selection, the shared slide master and HTML/native-PPTX generation. Do not create another renderer or silently use a different engine.

The adapter is `scripts/presentation_studio.py`. It resolves `KYNLO_PRESENTATION_ROOT` when explicitly configured; otherwise it uses the installed shared package at `~/.agents/skills/kynlo-presentation-studio` or its Codex link. Read that package's `SKILL.md` and relevant references. Keep one shared module rather than copying its engine or private course files into this skill. A missing module is an unavailable presentation route, not permission to bypass it.

## 1. Show images before choosing

Run the adapter with the existing Node runtime:

```sh
python3 scripts/presentation_studio.py --node /path/to/existing/node gallery
```

The JSON returns the offline gallery HTML, four visual board images, and individual preview paths. **Actually display the preview images with the host's image tool or open the gallery visibly before requesting a new-deck choice. A text list or unseen filesystem link is insufficient.** Show the Editorial, Swiss and open-source boards and offer Academic's clean-score version; the user can enlarge all sample slides in the gallery. If the user already named a specific template, show that selected preview and honor the choice without asking it again. For an existing-deck revision, show the current template preview and retain it unless the user changes it. An explicit user request to skip previews takes precedence.

Ask for a template code or palette using the host's supported question tool, and wait for the answer before building. The user may delegate the choice after seeing the previews. The gallery's “選用” and copy controls are local: they do not send a message automatically. Read the visible selection through an authorized browser tool or use the user's reply; never invent a choice or claim a click was received when it was not.

Record the actual choice:

```sh
python3 scripts/presentation_studio.py --node /path/to/existing/node select \
  --theme forest-ink --selected-by user --out /new/template-selection.json
```

Use `delegated` only after the user asked the assistant to choose. The receipt binds the chosen theme to the current visual gallery; it records the caller's assertion and cannot independently prove what a person viewed. If images cannot be displayed, state that limitation and wait for a way to show them or the user's explicit request to proceed without them.

## 2. Build from course and musical evidence


### Mandatory PowerPoint audience-clean rule — KYNLO-PPT-NO-CORNER-CHROME (2026-12-09)

For every PowerPoint/PPTX or teaching deck for the recipient, including new decks, revisions, imported templates and template-derived layouts, apply this persistent user preference before all decorative template conventions. It is a release requirement, not an optional style suggestion.

- **No decorative top-left eyebrow, kicker, small subtitle, section tag, or presenter-only timing label.** Examples to omit: `Q&A · separate 8:00–10:00`, `02 / LISTEN`, and redundant section names. Keep the real slide title and any substantively necessary explanatory text in the main content hierarchy.
- **No visible slide/page numbering or internal slide IDs in the bottom-right or elsewhere as decorative chrome.** Examples to omit: `V09`, `09`, `Slide 9`, and `09/12`. Stable IDs may remain in the master/spec, filenames, notes or other non-projected production metadata.
- Put presentation timing, section cues, slide IDs, and delivery instructions in speaker notes, the outline, or presenter-only metadata, never on the audience canvas by default.
- Preserve meaningful score/measure/beat numbers, musical analysis labels, figure captions, source citations and credits, substantive data/version references, and actual slide titles. Do not delete legitimate content merely because it is small or near a corner. Only include the otherwise prohibited audience-facing chrome if the recipient explicitly requests it for that deck.
- During authoring, omit the corresponding text objects from the editable PPTX and audience HTML/spec; do not merely hide them with white text, cropping or off-slide positioning. Check slide masters/layouts, imported templates and all individual slides. Existing style samples and upstream template decoration are references only; this rule overrides them.
- **Before delivery:** inspect each slide's editable text objects and rendered audience view for both categories, including the title and Q&A slides. Remove any violations, render again, and confirm the expected content remains. Record PASS/FAIL/NOT RUN truthfully; never claim visual QA without performing it.


Retrieve only the relevant course sources. Preserve the course/external/inference distinction in the content and speaker notes. Keep approved activities, scope and sequence. A generated example is assistant-created pedagogy, never instructor evidence.

Use Music Artifact Lab for exact notation and source-derived engraving when required. Keep MusicXML and engraving hashes tied to the same revision. Show a faithful clean score first; introduce only later annotations that help the observation, as separate native objects with a specific meaning. Guizang's visual style must not add decorative musical markings or obscure notation.

Write one shared slide specification using the selected family/palette, stable IDs, native editable text/shapes/tables and complete notes. Source layout IDs such as A01 or S08 guide manual reconstruction; they do not generate exact locked layouts. Do not re-enter Theory Pedagogy recursively when it already supplied the content.

```sh
python3 scripts/presentation_studio.py --node /path/to/existing/node build \
  --spec /path/to/master.json --selection /path/to/template-selection.json \
  --out /new/presentation-output
```

`build` requires an explicit visual-choice receipt and calls the shared module's renderer. The output retains `template-selection.json`, `spec.json`, notes, MusicXML sources, HTML and native PPTX. Use the module's acceptance and visual QA tools; validate actual musical meaning separately. Preserve `PASS`, `FAIL` and `NOT RUN`, including native Microsoft PowerPoint/projector checks and existing dependency/license limits. Deliver the requested formats, with source artifacts available for further editing.
