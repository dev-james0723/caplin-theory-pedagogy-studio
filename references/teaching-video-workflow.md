> Learning Pack selection gate: run this video workflow only when the confirmed LearningBrief includes video. It does not override guided answer policy. The Learning Pack audit/export entrypoint is not a new video renderer.

# Companion whiteboard music lesson — V3

**Mandatory production route:** [Mochi Whiteboard Production v3](mochi-whiteboard-v3-production.md) is the controlling implementation and quality gate for every requested Mochi lesson. Run its real adapter and pilot before a full render; no static slideshow fallback, generic wb build or Codex CLI. Preserve the following pedagogical/evidence requirements. The old generic/default social video settings do not apply.

## Teaching contract and routing

Deliver a private lesson the student can use independently after the completed analysis. A script, storyboard, silent draft or render command is not a completed video. Default to English speech and synchronized English captions, canonical English analytical labels, a readable 1920×1080 whiteboard and chapters. Honor an explicit language, sample-only, text-only or no-video override. Cover every substantive source part; several documents need separately indexed coverage. Length follows learning needs, with no arbitrary two-minute or six-scene cap. Report teaching time and full-performance time separately.

Use `scripts/mochi_whiteboard.py doctor` in the installed unified studio source to locate the bundled or locally installed `whiteboard-video` companion. Read its `SKILL.md` and only its required DSL/render/QA references; its sibling `video-common` provides shared checks. The hand-drawn style is required. HyperFrames/FFmpeg may assemble scenes, narration and music. Adapt a workspace-local copy/config, preserving upstream and its license notices. Social-media hooks, unrelated branding/outros, obligatory accelerated speech and marketing copy do not apply.

The previously inspected upstream was `dev-james0723/simon-skills@3ad0a25127c17da48a0e869c9efbf4136c40848b`; verify the installed version before relying on implementation details. At that revision, `s.image`/`s.imageFile` embed score PNGs; `wb build` invokes remote Volcengine TTS and cleanup, despite offline-sounding documentation. Do not invoke it blindly. Its macOS `say` fallback has no word timestamps, and per-scene speech/background mixing does not prove support for exact musical listening windows. Check the current runtime and adapt integration in the lesson workspace. Installation alone proves neither dependencies nor rendering.

Read [Original musical examples](original-musical-examples.md) when composing contrasts and [Mochi character guide](mochi-character.md) when designing scenes. Read `score-harmony-analyzer` when source transcription is needed. Discover current notation, speech, rendering and download tools; read the narrow relevant skill before using it. Do not require all optional media skills or install providers speculatively.

## 1. Set learning objectives and preserve coverage

Finish the musical analysis before scripting. Preserve the source and analysis revision. Search learned course evidence where applicable; keep verified notation, instructor interpretations, Caplin principles and the tutor's interpretation distinct. Set a small number of observable objectives, such as identifying an HC and explaining both its harmonic arrival and phrase context. Briefly supply necessary prerequisites rather than reteaching every basic term.

Keep this coverage table in the lesson notes:

| Source part / measures | Objective and supported conclusion | Evidence / confidence | Scene / chapter | Visual | Listening task / audio |
|---|---|---|---|---|---|
| Actual passage, question or handout part | What the learner can explain | Source locator and reasoning | Stable ID | Page / crop / diagram | Verified passage or original example; N/A when appropriate |

Every substantive question, essay argument, annotation correction and handout section needs coverage or an explicit unresolved status. Explain how evidence builds an essay's argument. For feedback, show the student's reading and the smallest justified correction. Do not infer a persistent weakness from one error; preserve the main skill's two-independent-events rule.

A handout without notation may use diagrams and labeled original examples; never fabricate source-score screenshots. Pending OCR/transcription remains pending. A cropped score cannot establish an unseen whole form: bound the analysis and identify what additional pages would decide it.

## 2. Teach from the whole piece to the detail and back

Open a piece lesson with work/movement, key when verified, a simple formal map and the student's location in it. Show actual score pages, including the annotated score produced for the assignment. Across the lesson, provide a complete view through readable page turns/sections and an attached annotated PDF when available; a form diagram or permanently tiny page thumbnail is not a complete score view.

Use this cycle, adapting the number of scenes to the topic:

1. **Orient:** show the relevant full page/section and its place in the form; then enlarge the target measures. Ask a concrete listening question before revealing the answer.
2. **Listen:** show the unannotated excerpt and play it without competing narration. Leave a short prediction pause with an explicit pause-video prompt when more thinking time is useful.
3. **Notice and reason:** progressively draw brackets, arrows, harmonic/bass labels and boundaries. Connect at least two evidence types when available to the function, not just its bar count.
4. **Compare:** replay the decisive approach and arrival; compare neighboring phrases or an original controlled contrast. Explain a plausible alternative and what evidence decides between readings.
5. **Return:** locate the result on the annotated page and larger form map. Explain how the local event changes the hearing of the whole piece.
6. **Retrieve and transfer:** ask for a reasoned answer on a different passage or modified example, then reveal the explanation after a usable pause. End with a concise note-ready takeaway.

At section boundaries, zoom back out. For sentence/period, compare motives and closing functions; for rounded binary, show tonal and sectional return; for expansion/extension, locate the affected function and boundary using the relevant Caplin/course definition. Do not force the user's brainstorming examples onto the actual piece. Keep idea, phrase, theme and movement-level section distinct.

A split screen can pair the annotated page with the enlarged excerpt; approximately one-third/two-thirds is a starting option, not a rule. If notation becomes too small, alternate views. Use chapters/timestamps, replay prompts and labeled slow versions for pace control. A fixed MP4 cannot detect an answer, wait indefinitely or adapt to performance; never claim that it does.

## 3. Use Caplin as evidence, not decorative authority

At selected conceptual turning points, connect **theory → visible score evidence → audible result → analytical judgment**. Prefer a brief paraphrase such as “As Caplin explains…” with an on-screen source card and a fuller citation in lesson notes. Do not repeat an attribution for every sentence.

Use a direct quotation only after checking the exact wording in the original source. Derived knowledge maps are paraphrases, not a bank of quotations. Verify the book/edition and printed page if cited; OCR batch filenames such as `knowledge-pages-1-200.md` do not themselves establish printed pages. If exact pagination is unavailable, cite the relevant map heading and source line range as such; consult `source-provenance.md`.

Separate the theory source from the tutor's application to the current piece. Do not imply that Caplin analyzed this particular passage unless his actual example has been checked. Preserve course-specific definitions and plausible analytical disagreement. Show confidence and the evidence that could change the conclusion. Keep quotations short and do not reproduce long copyrighted passages.

## 4. Preserve readable score evidence

- Rasterize/capture the actual score. Log source checksum/version, edition, PDF page versus printed page, printed measure range, crop coordinates, pickup, real-measure mapping and repeat occurrence.
- Preserve an untouched crop and the annotated version. Include relevant staves, bass, clefs, key/time signatures, accidentals and surrounding context. Never crop away the notes deciding the claim.
- Keep musical notation as faithful engraving. Hand-drawn treatment belongs to overlays and diagrams, not an AI redraw of staff notation. Make the score visible before discussing its details; animate the explanation over it.
- Use consistent colors with text labels or bracket shapes, never color alone. Progressive reveal reduces clutter; the completed annotated score remains available separately.
- Avoid showing a full page, dense excerpt, long paragraph, citation, captions and Mochi at once. Keep required captions; remove redundant prose or sequence views. Reserve space for captions and the character away from notes and labels.
- The source crop, symbolic excerpt, playback, highlighting and narration must identify the same passage and traversal. Maintain stable passage IDs even when an edition's page layout changes.

## 5. Render and schedule faithful musical demonstrations

Treat exact excerpts as rendered performances, not generic sound effects. Prefer verified MusicXML/MXL/MuseScore supplied with the source; otherwise transcribe/OMR and compare against the actual score. For every used excerpt, verify each sounding note, rest, duration, accidental, tie, voice, pickup and repeat boundary. Whole-score spot checks or an automatic chord label do not establish an exact excerpt.

Use a notation-aware renderer such as installed MuseScore export, or verified MIDI with an appropriate sampled instrument/SoundFont. Check the installed export syntax. Recover clef/key/meter/tempo/instrument state at the crop boundary. Include the onset of a tied note or label contextual preroll; do not silently retrigger it. Record repeat traversal and tempo. Preserve the final release tail without adding an ending absent from the source. A piano reduction of other instrumentation must be labeled.

Aim for natural sampled sound and appropriate dynamics/articulation; avoid pedal or rubato that obscures the lesson. If no source tempo is supplied, label the chosen demonstration tempo. Slow versions preserve pitch and relative rhythm. Label melody-only, bass-only, chord reduction and hypothetical rewrites; pair reductions with the full texture. Never use prompt-to-music/SFX generation as evidence for exact notation or call synthesis a recorded human performance.

Plan generous, purposeful playback: whole phrase before and after explanation, antecedent/consequent comparison, cadence approach and arrival, a returning section, or larger sections when that answers the question. Give each replay a listening task. Do not limit music to a token opening excerpt. Use [original examples](original-musical-examples.md) when complexity hides the concept.

Save symbolic files, MIDI where used, WAV, renderer/instrument settings, tempo/repeat traversal and a note/measure event map. Derive highlights from actual timed events, including tempo changes and pickups, not equal-width measures or one fixed number of seconds per bar. Any human-performance cursor needs alignment to that recording, not these synthetic timings.

If notes or the renderer cannot be verified, mark that example blocked and continue independent work. Do not substitute guessed music or silence and call it finished.

## 6. Natural narration, synchronized captions and Mochi

Choose a warm, clear, humanlike adult teaching voice at a natural pace. A cute cat does not require a baby/cartoon voice. The macOS Daniel voice used in the early sample is not an acceptable default final voice for this user; a mechanical fallback is only a clearly labeled layout preview.

Before a first production voice is selected, audition a short representative script with antecedent, consequent, cadential, composer names, measure ranges and Roman numerals. Compare suitable available candidates when needed, select the best supported option without mandatory repeated approval, and record provider/voice/version/settings for consistency. Reuse a successful choice across lessons; recheck after a provider or language change. Installing V3 does not itself select or validate a new voice.

Use local synthesis only if it meets the quality target, or an already authorized service. Credentials do not authorize new charges or transfer of private text. If that authorization is missing, first prepare the concrete script, provider, cost and data preview, then ask only for the missing authorization. Do not repeat permission already covering the same effects. Do not clone an identifiable person's voice without explicit authorization and consent where needed.

Narration and captions default to English; honor the user's language choice and preserve canonical English labels. Maintain separate pronunciation and display text, e.g. say “half cadence” while displaying HC. Render numerals as readable figured notation and say their intended function/figures clearly, not an ambiguous stream of numbers.

Align captions to final recorded speech, using provider/alignment timestamps or verified timing of separately generated phrases. Character counts are not final alignment; phrase timing is not word-level timing. Deliver burned-in captions plus SRT/VTT with correct word boundaries, punctuation and comfortable line lengths. Reflow for each language. Inspect pronunciation and naturalness with listening-capable tools when available; record perceptual verification as unavailable if it cannot be performed, never as passed based on waveforms.

Schedule narration and musical examples as separate clips, with dedicated unobscured listening windows. Background music is normally unnecessary. Recompute scene duration, chapter offsets, overlays and subtitle timing after music insertions or voice changes. Use Mochi's bundled master and guide for greeting, pointing, listening and reflection; keep the cat quiet during musical evidence and clear of score/captions. Prioritize teaching clarity over complex lip sync.

## 7. Append the complete performance

For a lesson about an identified piece, end with an uninterrupted performance of the complete analyzed piece or movement. A short sample-only request may omit this; a standalone theory/handout lesson with no piece need not invent a finale. If the analyzed unit is ambiguous, establish that scope before labeling anything “in full.” Do not truncate the performance to meet an arbitrary lesson-duration target.

At production time, search YouTube for the correct work/movement. Prefer a complete, clear score-following video with a suitable performance; then consider recognized performers and high view counts. Popularity is a tie-breaker after correct identity, completeness, audibility and score readability. If there is no suitable score-following video, use a suitable notable/high-view recording and, when feasible, synchronize the supplied score pages yourself. Record title, performer if known, uploader, source URL, access date, duration and view count/date only if actually checked. Do not invent a performer or describe an upload as official without evidence.

Retrieve the selected recording with an available appropriate download workflow, such as `yt-dlp`, within the user's authorized local task. Read a relevant installed download skill when available; do not pretend one exists. Respect known source restrictions and permissions, and never bypass DRM or access controls. A composition's public-domain status does not establish rights in a particular recording or edition; local lesson assembly does not authorize public redistribution.

Inspect the downloaded file, work identity, completeness and actual repeat/edition traversal. Include the complete musical performance; document any trimming of unrelated pre/post-roll. Preserve repeat occurrences and align any added score-following overlays to the recording's actual rubato and page changes. If reliable alignment is unavailable, use accurate static context or the source's own score following rather than a misleading moving cursor. Keep provenance and source asset separate for reproducibility, while including the performance as the final chapter in the requested combined video.

Introduce it with “Now listen to a performance of the piece in full,” and two or three listening goals tied to the lesson, then stop narrating through the music. Provide a chapter marker so the learner can replay or skip the finale. Keep credits legible and unobtrusive; identify whether the score edition differs.

If a suitable usable recording cannot be obtained, complete the teaching portion and state that the full-performance chapter is missing. A working source link is a useful fallback, but does not fulfill an appended finale. Do not silently replace it with a synthetic full performance; offer that labeled alternative when appropriate and honor the user's choice.

## 8. One lesson manifest; rebuild only affected material

Keep one lesson-local `lesson-manifest.json` or equivalent structured file as the source of truth for all layers. This is project data, not a new global database. Include:

- lesson/analysis revision, source paths and hashes, work/movement, document coverage and learning objectives;
- passage IDs with page/crop coordinates, printed/real measures, pickups and repeat occurrences;
- claims with source locators, confidence, distinction between fact/theory/interpretation and unresolved questions;
- symbolic assets/hashes, verification status, renderer/instrument/tempo settings, audio paths and measured event maps;
- original-example IDs, learning target, A/B changes, source-versus-rewrite labels and notation/audio verification;
- narration language, script revision, pronunciation text, voice settings and actual audio duration/alignment;
- stable scene/chapter IDs, asset references, speech/listening windows, caption offsets and Mochi master version;
- full-performance provenance, scope, edition/repeat mapping and actual timing;
- QA results and limitations, with execution states `script_ready`, `assets_verified`, `rendered`, `validated` or `blocked` for each affected component.

Use the same identifiers in annotations, examples, audio, captions and notes. Do not maintain competing handwritten versions of measure numbers or timings. Cache by actual inputs and configuration, not filenames alone. A changed accidental invalidates related symbolic/audio/rendered scenes; an analytical correction invalidates claims, captions and affected annotations. A voice change invalidates timing and dependent scene/caption offsets, not unchanged OMR. A tempo change invalidates audio and cursor timing. Retain prior exports without presenting them as current.

Before a long render, make a short local pilot containing the actual voice, one score excerpt, progressive annotation, a music window, caption transitions and Mochi. Resolve concrete integration failures before scaling. Reuse passed checks for unchanged inputs; do not rerun all transcription or full rendering after a cosmetic local correction.

## 9. Validate and deliver honestly

Use the smallest sufficient checks and save the evidence:

- **Coverage and teaching:** all substantive parts and selected objectives are covered; examples return to the original; an explained retrieval/transfer prompt and takeaway are present. Preserve ambiguity instead of making a provisional label definitive in narration.
- **Notation/audio:** inspect the source against every exact excerpt and original example specification. Check duration/boundaries, accidental/tie/voice/repeat handling, and event-map alignment. A valid WAV is not proof of musical accuracy or naturalness. Audition when possible and report the exact limits otherwise.
- **Layout/motion:** run the chosen renderer's checks; if HyperFrames is used, run its applicable checks too. Inspect representative frames for every scene, dense crops, annotation reveals, transitions and the finale. View a motion preview to verify progressive drawing. Confirm score/captions are legible at intended viewing size and nothing is obscured by Mochi.
- **Media:** confirm expected streams and measured duration with a media probe; fully decode the export. Check expected non-silent speech/music windows, clipping, unintended overlap and start/end cuts. Inspect listening-window transitions and finale boundaries.
- **Timing/captions:** verify ordering, bounds, actual spoken text, selected language and alignment after every inserted clip. Check every passage's highlights and final-performance page changes against their own audio. Do not label an estimated time map as verified.
- **Finale/provenance:** verify complete musical extent, correct work/movement, edition/repeat differences, usable source, credits and any missing requirement. Distinguish checked popularity from assumptions.

For any necessary check that cannot run, record `validation_unavailable`, the exact reason and the best lower-level evidence. Mark failed checks failed. A partial lesson is not a validated complete V3 video.

Deliver the playable `lesson.mp4`, captions SRT/VTT, chaptered lesson notes with objectives/takeaways/source citations and coverage, plus the annotated score PDF when applicable. Keep editable scenes/timeline, original-example notation, score crops, symbolic/audio assets, manifest and validation recoverable. Use the task's designated outputs directory. Embed/link the video with language, teaching duration, performance duration and material limitations. Do not publish externally as part of local delivery.

After revisions, update the manifest and coverage, rebuild only invalidated components, and recheck affected transitions and downstream timing. Keep the written/annotated deliverable available even when narration, exact playback or the performance finale is blocked.


## 10. V3.3 production compiler contract

For substantial video work, resolve and verify the existing tutor-framework checkout/runtime from the installed Theory Pedagogy runtime and local manifests. The lesson compiler remains the implementation authority for lesson-level contracts when available. Import/run it with `PYTHONPATH="$FRAMEWORK/src"` through `tutor_framework.domains.music.lesson`; if the runtime cannot be verified, record that separately and use the reviewed Mochi whiteboard adapter for rendering only. Do not create a second Caplin Tutor pipeline when this architecture can be extended.

- **Typed source of truth:** use stable lesson, source, passage, measure-visit/repeat-occurrence, example, scene, context, review and rights records. The same symbolic revision must drive notation, playback and any event-derived highlight.
- **One clock:** schedule final speech, music, captions and visual events on the 48 kHz integer sample timebase with exact 24 fps frame boundaries. Derive timing from final media lengths, not character estimates.
- **Protected listening:** a protected listening window contains music/performance only, with no narration, transition sound or unnecessary BGM. Every replay records a listening purpose.
- **Evidence gates:** `passed`, `failed`, `review_required`, and `validation_unavailable` are different states. Reviews bind exact input hashes. A stale review returns to review-required. A render never upgrades evidence.
- **content-addressed rebuild:** cache by actual source hashes, typed parameters and relevant tool/config versions. Verify cached output hashes before reuse. Corrupt or stale output is rebuilt atomically; unrelated assets are not invalidated.
- **Music Example Lab:** A/B/C examples, melody/bass focus, harmonic reductions, motive extraction, slow/replay, source-versus-pedagogical rewrites, cadence contrasts, fragmentation, tonal/thematic return, expansion and extension all remain explicit symbolic derivatives. Controlled changes must be recorded.
- **Context Card:** historical fact, primary-source statement, scholar interpretation, instructor/course interpretation, Caplin theory and tutor judgment remain separate. Each card needs source-level provenance and must explain how it changes what the learner hears, understands or analyzes in the current passage.
- **Transfer:** after teaching the source passage, use a different verified passage or an explicitly labelled pedagogical derivative; ask for evidence before revealing the answer. Candidate score/alignment evidence cannot supply a verified answer.
- **Authorization:** local generation may follow existing authorization. Remote TTS, paid APIs and private-data transfer require an exact provider/asset/cost/scope authorization; credentials alone are not authorization.
- **QA:** fully decode media; verify source notation, symbolic/MIDI/audio correspondence, repeat traversal, caption structure and heard speech when possible, listening isolation, loudness/clipping, notation readability, collisions, transitions, provenance and finale identity/completeness. If no listening-capable tool exists, perceptual listening remains `validation_unavailable`.

For an existing lesson, start with the read-only reconciliation command:

```bash
cd "$FRAMEWORK" # verified local checkout, not a stale hardcoded home
PYTHONPATH="$FRAMEWORK/src" "$FRAMEWORK_PYTHON" -m tutor_framework.domains.music.lesson audit-existing /path/to/lesson-root --output /path/to/compiler-evidence.json
```

Preserve the previous export and its hashes before any migration. The September 28 false-identification and weak-alignment cases are regression fixtures: semantic candidates, Basic Pitch events, and low-confidence alignment must never be converted into verified score facts.
