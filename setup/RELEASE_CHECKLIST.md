# Release qualification and runtime evidence

The v1.1.0 public `main` merge is `bf7b30f4bed36cec0f00e286d524ada923688c00`. Independent OpenAI Plugin Directory review is still a separate process. v1.1.1 adds cross-client setup on top of that merge. The following evidence for the music workflows was obtained on v1.1.0; it is not a new clean-recipient runtime qualification. Maintain local-only CI and the protected release process.

## Current runtime evidence

| Capability | Observed evidence |
|---|---|
| Core Studio | Source manifest files verified; isolated source installer and 107/107 local Studio regression tests passed, plus five installer tests. |
| Assignment Proof Engine | Separate public framework `8a4635e`; 10 integration tests passed, including accurate mode and actual separate PDFs. |
| Musical printed-score OMR | Real Audiveris 5.11.0 on original synthetic fixture: 6 measures, 15 note events, 60 pitches exactly matched the source. Patched headless macOS batch route; `processed_review_required` retained. Text OCR needs compatible legacy Tesseract language data; no text OCR pass claimed. |
| Offline ASR | Actual faster-whisper-small local inference on a synthetic spoken passage; all three sentences matched, 7.55 seconds and three segments. |
| Local music analysis | Real local segmentation, Basic Pitch/CoreML, 12/12 original pitches, recipient repertoire fingerprint and review-only score alignment (DTW heuristic 0.9499). Artifact Lab lecture wrapper returned `mapped_with_review`; external Google transfer false. |
| Google Gemini Audio | One authorized live request with original two-second test signal, model `gemini-3.8-flash`, HTTP 200, zero invented piece candidates, one candidate performance observation and no false score verification. No credential printed. |
| Presentation | 23/23 local regression tests with retained PptxGenJS 4.0.1 MIT CJS artifact and isolated JSZip runtime, no resolvable `image-size`; editable PPTX and 15-theme gallery checked. A clean recipient network/npm install remains to be separately validated. |
| Mochi | Actual v1.1.0 doctor ready: pinned Chromium 1243 and local enhanced Nora voice quality 2. Fresh playable pilot deferred at publisher direction because external scratch reservation could not be admitted. Do not claim a full video acceptance pass. |
| Interactive HTML tutorial | Bilingual English/Traditional Chinese UI Arsenal reference-driven implementation; headless Chromium checked at 1440×900, 1180×820, 768×1024, 440×956 and 390×844. All nine bilingual sections, twenty actual English/Traditional Chinese clipboard checks, direct language URL, reversible language switch, mobile navigation, five-pose keyboard-accessible storyboard, local images and no network requests passed. |

## Public directory publication

1. Finish the deferred native Mochi playable pilot when isolated scratch is available; validate visual and audio output under the current source/runtime revision. Verify external text OCR only with the compatible official language model if that capability is needed.
2. v1.1.0 is accessible from public GitHub `main`. The actual remote Codex marketplace installation and automatic local Traditional Chinese guide opening were exercised. A tag and formal GitHub release are separate from the merged public source. The source installer is intentionally conservative about overwriting other installations.
3. Use the single-plugin ZIP rooted at `plugins/caplin-theory-pedagogy-studio` for the OpenAI Platform Skills-only / Desktop-only submission. Do not upload the repository or marketplace wrapper as the portal package. Verify the imported metadata, icon and skills.
4. The candidate marketplace was registered and the actual local Codex CLI installed and enabled v1.1.0; six installed plugin files matched the candidate byte-for-byte, then the temporary test installation was removed. This validates local marketplace installation, not the public directory. The intended verified individual publisher is James Au. The plugin is free, for all available regions; optional third-party provider fees are the user's own. The authorized publisher must complete applicable attestations and respond to review requests. Submit only once the readiness gaps are resolved. Publication happens after the provider approves the exact version; no private creation, draft upload or source build is public listing evidence.

## v1.1.1 cross-client setup candidate

- Codex: actual local CLI registration, plugin install and inventory readback verified v1.1.1 and both skill sources. Repeat returned already installed. The host-reported manifest and both skill contents matched the checkout. Temporary test registration removed.
- Claude Code: actual isolated configuration and plugin install, both skill manifests, version and enablement verified. Standalone link uses a verified source and preserves existing conflicting files. Repeated installation was read-only; an older disabled v1.1.0 local plugin upgraded and enabled as v1.1.1 in the isolated test.
- Perplexity Computer: verified source-only plugin manifest and ZIP; account-side import uses the documented Plugins UI and local-device authorization. No account import or local device execution was exercised on the test host.
- 31 setup/adapter tests and 31 scoped Studio contract/learning-pack tests passed. The 402-file source manifest and guide script verified locally. The release dashboard performs batch-level qualification.
- v1.1.1 has no published tag or public listing until the release dashboard and provider processes finish. The deferred Mochi playable pilot and full clean-recipient runtime qualification remain open.
