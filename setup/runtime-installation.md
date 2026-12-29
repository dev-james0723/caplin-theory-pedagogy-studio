# Recipient runtime installation

Use these commands in a recipient-owned desktop terminal after the user requests the full Studio setup. This package includes the exact companion sources and the local Mochi runtime lock. It does not include a Python interpreter, `node_modules`, an operating-system application, model weights, a browser, or a personal account. Install those from the documented upstream sources. Never overwrite an unrelated existing runtime or run a paid operation simply because a credential exists. Use the actual architecture and approved storage location, and record the resolved dependency versions and results.

## 1. Host and companion source setup

The complete observed baseline is macOS on Apple Silicon with Python 3.12.8 for the core and Python 3.11.11 for the separated audio engines. POSIX and Python-only components can work on other platforms when their dependencies support them. Windows requires a separately validated POSIX environment for shell launchers; native Windows has different venv paths. Linux and Windows have no validated Mochi Swift/Apple Nora/CoreAudio sampled-piano pipeline. Report that component separately on those platforms. Do not promise a native full-video equivalent until it exists and passes the same gates.

Install Git, Python 3.12 and 3.11 (through the user's existing package manager or the official Python/uv distributions), Node.js 20.12+ and npm, FFmpeg/FFprobe, and `pdftotext` (Poppler) from official sources. Source links are [Python](https://www.python.org/downloads/), [uv](https://docs.astral.sh/uv/), [Node](https://nodejs.org/en/download), [FFmpeg](https://ffmpeg.org/download.html), and [Poppler](https://poppler.freedesktop.org/). On macOS an existing verified Homebrew installation can install missing formulae with `brew install ffmpeg poppler node`. Review the actual available packages first and honor any OS installer or Gatekeeper prompt. Do not move or overwrite the user's existing application/runtime directories.

From the verified public repository root, run `python3 -B setup/install_sources.py`, then `python3 -B setup/install_sources.py --install --only guide --open-guide` to open the interactive usage guide, followed by `python3 -B setup/install_sources.py --install`. Read its successful receipt for the actual installed paths and any conflicts. The source installer uses the repository companion sources and preserves their provenance. The standalone target conventions are:

```sh
STUDIO_REPO="$(pwd -P)"
studio_root="$HOME/.agents/skills/kynlo-music-theory-studio"
score_root="$HOME/.codex/skills/score-harmony-analyzer"
ppt_root="$HOME/.agents/skills/kynlo-presentation-studio"
spoken_root="$HOME/.agents/skills/kynlo-spoken-script"
whiteboard_root="$HOME/.codex/skills/whiteboard-video"
studio_runtime="$HOME/.local/share/kynlo-music-theory-studio/runtime"
framework_dir="$studio_runtime/tutor-framework"
assignment="$studio_runtime/tutor-framework-assignment"
theory_runtime="$HOME/.local/share/theory-pedagogy-assistant-runtime"
audio_runtime="$HOME/.local/share/kynlo-form-tutor/audio-score-runtime"
mochi_runtime="$HOME/.local/share/kynlo-mochi-runtime/whiteboard-v3"
```

Resolve any different paths from the install receipt before proceeding, and use the local source copy rather than modifying the plugin cache. `score-harmony-analyzer`, `kynlo-presentation-studio`, and `kynlo-spoken-script` come from the package; public GitHub repositories for the original owner's exact wrappers were not verified. Mochi uses the included [Simon Skills](https://github.com/trustfuture/simon-skills) whiteboard and video-common snapshot, the matching upstream-file hashes, and the included local adapter. The installer retrieves the exact 22,220,806-byte SIL OFL font from the pinned repository revision and verifies the SHA256, or reuses a matching installed font. Never replace that snapshot with an arbitrary latest checkout.

Use `command -v` and each application's version command to find the actual binaries. Install missing [MuseScore Studio](https://musescore.org/en/download) and [Audiveris](https://audiveris.github.io/audiveris/_pages/tutorials/install/binaries/) using the appropriate official OS/architecture build. The OMR reference baseline is [Audiveris 5.11.0](https://github.com/Audiveris/audiveris/releases/tag/5.11.0), with `Audiveris-5.11.0-macosx-arm64.dmg` on Apple Silicon. That DMG includes Java; follow its documented one-time OS security approval if required. For example on macOS, after verifying these paths exist and are executable:

```sh
export MUSESCORE_BIN='/Applications/MuseScore 4.app/Contents/MacOS/mscore'
export AUDIVERIS_BIN='/Applications/Audiveris.app/Contents/MacOS/Audiveris'
export SCORE_HARMONY_ANALYZER_ROOT="$score_root"
```

Musical rendering and OMR can be independently unavailable. OMR supports printed conventional Western notation and requires visual comparison of the extracted score; a PNG/PDF or parseable generated MXL does not establish exact musical correctness. Follow `score-harmony-analyzer/references/omr-runtime.md`. On macOS the updated score-analyzer sets `-Djava.awt.headless=true` only for the Audiveris batch child so PDF processing does not require AppKit registration in a non-GUI session. Provision an OCR language through Audiveris Tools → Languages, or use `TESSDATA_PREFIX` with compatible existing Tesseract data. Audiveris 5.11.0 uses legacy OCR for text attributes; use the official [Tesseract tessdata 4.1.0 language files](https://github.com/tesseract-ocr/tessdata/tree/4.1.0), such as [eng.traineddata](https://github.com/tesseract-ocr/tessdata/blob/4.1.0/eng.traineddata), rather than `tessdata_fast`/LSTM-only files. Music-symbol recognition does not prove text OCR.

## 2. Pinned Tutor Framework and three separate Python environments

The public framework is [Tutor Framework](https://github.com/kynlo-labs/tutor-framework/tree/4962379278ade82269e72fe901cfde51c73ca688), commit `4962379278ade82269e72fe901cfde51c73ca688`, expected Git tree `0627f83a80a6becff61ec00732e3fc08cb91bbf5`. Use the following only for a fresh destination; if the directory exists, check its repository remote, cleanliness, revision and tree first and reuse only an exact match. Never reset a user's existing checkout.

```sh
mkdir -p "$studio_runtime"
git clone --no-checkout https://github.com/kynlo-labs/tutor-framework.git "$framework_dir"
git -C "$framework_dir" checkout --detach 4962379278ade82269e72fe901cfde51c73ca688
git -C "$framework_dir" rev-parse HEAD 'HEAD^{tree}'
git -C "$framework_dir" status --porcelain --untracked-files=all -- src
```

The two resulting Git identities must match those above and the `src` status must be empty. `pyproject.toml` declares Python >=3.11 and no base runtime dependencies, plus PDF `PyMuPDF>=1.28,<2` and notation `verovio>=6.2,<7` extras. The Studio entrypoints use this checkout's actual `src` directory. Install the extras' dependencies directly so package build by-products do not contaminate the pinned source directory.

The assignment engine is deliberately a separate framework revision. The Artifact Lab/Learning Pack pin above does not include `assignment_engine.py` and `assignment_pdf.py`. Use the public [assignment pin](https://github.com/kynlo-labs/tutor-framework/tree/8a4635e5cbef4058444a906e27d606cb952e4ecb) at `8a4635e5cbef4058444a906e27d606cb952e4ecb`, expected tree `2f145e0da7f523bdba3ee9d50986fa2aedd02e42`. Set `STUDIO_REPO` to the verified public repository checkout path first. In a new dedicated checkout only:

```sh
git clone --no-checkout https://github.com/kynlo-labs/tutor-framework.git "$assignment"
git -C "$assignment" checkout --detach 8a4635e5cbef4058444a906e27d606cb952e4ecb
git -C "$assignment" rev-parse HEAD 'HEAD^{tree}'
git -C "$assignment" status --porcelain --untracked-files=all
# Confirm the exact base commit/tree and a clean checkout before applying.
assignment_patch="$STUDIO_REPO/runtime-sources/assignment-engine-portability.patch"
git -C "$assignment" apply --check "$assignment_patch"
git -C "$assignment" apply "$assignment_patch"
git -C "$assignment" diff --check
git -C "$assignment" diff --stat
export KYNLO_ASSIGNMENT_FRAMEWORK_ROOT="$assignment"
```

Only the staged patch's two assignment engine/exporter files and its integration test should differ. Reuse an existing patched dedicated checkout only after verifying base revision, expected changes and `git apply --reverse --check` for the exact patch. Never apply it to a shared framework checkout or swap out the Artifact Lab pin. The source-preserving legacy mode intentionally includes 1–3 disclosed errors for a user-selected challenge exercise. For an accurate ordinary assignment, explicitly call `audit_assignment` and `render_assignment` with `require_intentional_errors=False` and an empty error register. The patch's actual integration test exercises both legacy and accurate modes; it does not independently verify the musical accuracy of a real score interpretation.

Use separate environments because the speech/music segmenter uses TensorFlow/Keras 2.13 and older NumPy while the audio transcription and main theory runtime have other native dependencies. Choose working recipient interpreter paths with the equivalent Python minor versions, and use the following fresh-env commands. If a runtime already exists, inspect versions, never modify an incompatible env in place, and resolve further installs separately. The explicit Python package versions here are the locally observed candidate baseline, not a fresh cross-platform lock.

```sh
core_python="$(command -v python3.12)"
audio_python="$(command -v python3.11)"
test -x "$core_python" && test -x "$audio_python"
mkdir -p "$theory_runtime" "$audio_runtime/segmenter" "$audio_runtime/transcription"
"$core_python" -m venv "$theory_runtime/.venv"
"$audio_python" -m venv "$audio_runtime/segmenter/.venv"
"$audio_python" -m venv "$audio_runtime/transcription/.venv"
core_py="$theory_runtime/.venv/bin/python"
segment_py="$audio_runtime/segmenter/.venv/bin/python"
transcription_py="$audio_runtime/transcription/.venv/bin/python"

"$core_py" -m pip install 'PyMuPDF==1.28.2' 'verovio==6.4.1' \
  -r "$score_root/requirements.txt" 'music21==9.9.2' 'jsonschema==4.26.0' \
  'faster-whisper==1.2.1' 'librosa==1.0.1' pypdfium2 Pillow

# Apple Silicon baseline for the isolated speech/music segmenter.
"$segment_py" -m pip install 'inaSpeechSegmenter==0.7.6' \
  'tensorflow==2.13.1' 'tensorflow-macos==2.13.1' 'numpy==1.23.5' 'scipy==1.11.4'

# macOS Basic Pitch baseline, also hosts score alignment and fingerprinting.
"$transcription_py" -m pip install 'basic-pitch==0.4.0' 'coremltools==9.0' \
  'librosa==0.11.0' 'music21==9.9.2' 'numpy==2.4.6' 'scipy==1.17.1'
```

For non-macOS, omit Apple-specific packages and resolve compatible official CPU TensorFlow and Basic Pitch model backends for the actual platform. A separate ONNX candidate is `basic-pitch[onnx]==0.4.0` and its declared dependencies. Re-run each backend's real smoke task. The exact Apple Silicon environment is the only observed baseline and platform wheels may differ. If a pin is unavailable or incompatible, record the resolver failure, review a compatible version, and validate that component before marking it ready. Never install conflicting audio packages into the other environments to force a success.

For every environment, run `python -m pip check`, record `python --version` and `python -m pip freeze` locally, and confirm the framework imports from its verified `src` path:

```sh
PYTHONPATH="$framework_dir/src" "$core_py" -B -c 'import tutor_framework.domains.music.theory_pedagogy as m; print(m.__file__)'
"$segment_py" -c 'import inaSpeechSegmenter; print(inaSpeechSegmenter.__file__)'
"$transcription_py" -c 'import basic_pitch,librosa,music21; print(basic_pitch.__file__)'
export TUTOR_FRAMEWORK_ROOT="$framework_dir"
export KYNLO_AUDIO_RUNTIME_ROOT="$audio_runtime"
export SCORE_HARMONY_ANALYZER_ROOT="$score_root"
export KYNLO_ASSIGNMENT_FRAMEWORK_ROOT="$assignment"
PYTHONPATH="$assignment/src" "$core_py" -B -m unittest discover \
  -s "$assignment/tests/integration" -p 'test_caplin_v36_assignment.py' -v
```

On completion, open the installed guide again using `python3 -B setup/install_sources.py --open-guide`. The source installer should write recipient-local paths in Studio's `runtime.json` and `learning-pack-runtime.json`; confirm their `framework_root` / `repository` point to `framework_dir`, and `python_runtime` / `python` point to `core_py`, preserving the exact framework commit and tree provenance. `learning-pack-runtime.json` must retain `release_commit` with that same commit. The `scripts/ctps` and `scripts/tpa` wrappers also discover the core environment's conventional path above. Keep original source snapshots intact. The PDF export configuration in the next step is additionally required for rendered Learning Pack PDFs.

## 3. Offline PDF and editable presentation runtime

The presentation and Learning Pack runtime share a recipient Node module directory. Studio supplies the tested MIT-licensed PptxGenJS 4.0.1 CommonJS distribution artifact as `runtime-sources/pptxgenjs-cjs-runtime`, retaining the upstream license and provenance. The local package declares JSZip 3.10.1 as its runtime dependency and excludes the unused vulnerable `image-size` dependency. The isolated presentation suite passed all 23 tests with `image-size` absent. Install the exact local package and the specified visual QA modules; inspect the resulting dependency graph and lockfile. This is a focused dependency remediation rather than a full third-party security audit.

```sh
mkdir -p "$theory_runtime/node"
npm install --prefix "$theory_runtime/node" --save-exact --install-links=true \
  "file:$HOME/.local/share/kynlo-music-theory-studio/runtime/pptxgenjs-cjs-runtime" jszip@3.10.1 playwright@1.62.1 sharp@0.35.6
export KYNLO_NODE_MODULES="$theory_runtime/node/node_modules"
export KYNLO_PRESENTATION_ROOT="$ppt_root"
export KYNLO_PYTHON="$core_py"
export KYNLO_NODE="$(command -v node)"
```

Use an existing verified local [Chrome](https://www.google.com/chrome/) or Chromium executable for PDF/visual checks. [LibreOffice](https://www.libreoffice.org/download/download-libreoffice/) is also needed for the presentation side-by-side QA. `pypdfium2` and Pillow in the core Python environment rasterize that PDF for comparison. The author supplies the actual local fonts; the default shared presentation styles use Georgia/Arial and are not exact font or upstream layout replicas. Confirm `npm ls --prefix "$theory_runtime/node" image-size` does not report an installed package. The PPT wrapper uses source-relative code and the explicit path variables above. The optional `@oai/artifact-tool` evaluation-only backend is not a public production dependency.

Create a recipient-local export-runtime JSON file with exactly `node` (absolute Node executable), `playwright` (absolute `$KYNLO_NODE_MODULES/playwright-core` directory), and `chromium` (actual Chrome executable). Verify all three paths. Add its absolute path under `export_runtime` in the installed `learning-pack-runtime.json`, preserving existing keys. One example with the verified actual executable in `CHROME_BIN`:

```sh
export CHROME_BIN='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
test -x "$CHROME_BIN"
export KYNLO_EXPORT_CONFIG="$theory_runtime/learning-pack-export-runtime.json"
export KYNLO_STUDIO_ROOT="$studio_root"
"$core_py" - <<'PY'
import json, os
from pathlib import Path
p = Path(os.environ['KYNLO_EXPORT_CONFIG'])
data = {'node': os.environ['KYNLO_NODE'], 'playwright': str(Path(os.environ['KYNLO_NODE_MODULES']) / 'playwright-core'), 'chromium': os.environ['CHROME_BIN']}
assert Path(data['node']).is_file() and Path(data['chromium']).is_file()
assert (Path(data['playwright']) / 'package.json').is_file()
if p.exists() and json.loads(p.read_text()) != data:
    raise SystemExit('Existing unrelated export runtime; reconcile before replacing it')
p.write_text(json.dumps(data, indent=2) + '\n')
config = Path(os.environ['KYNLO_STUDIO_ROOT']) / 'learning-pack-runtime.json'
value = json.loads(config.read_text())
value['export_runtime'] = str(p)
config.write_text(json.dumps(value, indent=2) + '\n')
PY
```

The spoken script companion requires only POSIX shell and Python standard library (>=3.8). Its `render-script.sh` accepts `KYNLO_SCRIPT_PYTHON` or `CODEX_PRIMARY_RUNTIME_PYTHON` before searching for `python3`. Keep the installed standalone skill discoverable for automatic presenter-script routing and use the exact bundled renderer. No private voice samples or API account are needed.

## 4. Offline audio models and optional Google Gemini semantic analysis

Local speech transcription uses the official [faster-whisper](https://github.com/SYSTRAN/faster-whisper) CPU model. The script forces Hugging Face offline mode. Install weights once with the user's model-download authorization, then load the cached model locally. The observed snapshot of [Systran/faster-whisper-small](https://huggingface.co/Systran/faster-whisper-small/tree/536b0662742c02347bc0e980a01041f333bce120) is `536b0662742c02347bc0e980a01041f333bce120`. Verify download size, model identity and storage before fetching. Use the explicit snapshot returned by the authorized download for the test, rather than assuming a branch alias resolves to it.

```sh
export HF_HOME="$theory_runtime/hf-cache"
HF_HUB_OFFLINE=0 HF_HUB_DISABLE_TELEMETRY=1 "$core_py" - <<'PY'
from huggingface_hub import snapshot_download
print(snapshot_download('Systran/faster-whisper-small', revision='536b0662742c02347bc0e980a01041f333bce120'))
PY
whisper_snapshot="$HF_HOME/hub/models--Systran--faster-whisper-small/snapshots/536b0662742c02347bc0e980a01041f333bce120"
HF_HUB_OFFLINE=1 "$core_py" -c 'import sys; from faster_whisper import WhisperModel; WhisperModel(sys.argv[1], device="cpu", compute_type="int8", local_files_only=True); print("local model loaded")' "$whisper_snapshot"
```

For [inaSpeechSegmenter](https://github.com/ina-foss/inaSpeechSegmenter), the installed package obtains the speech/music/noise CNN from its [official models release](https://github.com/ina-foss/inaSpeechSegmenter/releases/tag/models) on first initialization and caches it. The Studio pipeline initializes `Segmenter(detect_gender=False)` using a recipient-installed model at `~/.keras/inaSpeechSegmenter/keras_speech_music_noise_cnn.hdf5` by default, or an explicit `KYNLO_SEGMENTER_MODEL` path. It binds that local model during isolated inference and fails closed rather than allowing Keras to attempt a download from a missing or read-only cache. After inspecting the installed package's download source and obtaining model-download authorization, run `"$segment_py" -c 'from inaSpeechSegmenter import Segmenter; Segmenter(detect_gender=False); print("segmenter model loaded")'`. Verify successful loading. The [Spotify Basic Pitch](https://github.com/spotify/basic-pitch) wheel supplies its own model assets; check the exact backend with `"$transcription_py" -c 'from basic_pitch import ICASSP_2022_MODEL_PATH; from basic_pitch.inference import Model; print(ICASSP_2022_MODEL_PATH); Model(ICASSP_2022_MODEL_PATH)'` and `"$audio_runtime/transcription/.venv/bin/basic-pitch" --help`. These are model availability checks. Use actual synthetic or authorized audio to prove inference. On macOS a restricted agent sandbox may prevent the CoreML model compiler from creating its regular temporary working directory; run a bounded local-only diagnostic in an authorized native recipient execution context as needed. The Basic Pitch CLI can exit zero while reporting an inference exception, so verify that note-event CSV, JSON and MIDI outputs actually exist.

Google semantic audio processing is an integral optional network capability for piece and performance-context candidates. Local FFmpeg, inaSpeechSegmenter, Basic Pitch, alignment and faster-whisper are separate from it. To use Gemini the recipient creates their own key in [Google AI Studio](https://aistudio.google.com/apikey), checks account/provider terms, model availability and price, then explicitly authorizes the chosen recording and transfer. No key from the distributed package or its owner is required. Prefer the host's secure, temporary secret entry and inject `GEMINI_API_KEY` (or `GOOGLE_API_KEY`) into the current process environment. Do not include the value in chat, files, shared settings, command arguments or receipts. Do not activate billing or upload audio for a doctor check. Open an interactive Bash/Zsh terminal and let the recipient personally enter the secret at the hidden prompt; do not echo or inspect their input. For the staged opt-in implementation, after the user has authorized the credential-availability check:

```sh
printf 'Your Google Gemini API key (hidden input): '
IFS= read -r -s GEMINI_API_KEY
printf '\n'
if [ -n "$GEMINI_API_KEY" ]; then
    export GEMINI_API_KEY
    "$core_py" "$studio_root/scripts/audio_score_listener.py" --doctor --json --allow-external-google
else
    printf 'Google setup deferred: no key supplied.\n'
fi
```

Check that the credential source is `environment` and the expected model is reported. The packaged code's configurable starting model is `KYNLO_GOOGLE_AUDIO_MODEL` and its fallback list is `KYNLO_GOOGLE_AUDIO_FALLBACK_MODELS`. Verify that the account exposes the audio-capable model before a provider test. For a separately authorized short audio transfer, `audio_score_listener.py --identify-piece AUTHORIZED_AUDIO --allow-external-google --model VERIFIED_MODEL --json` runs the actual provider route. The lecture pipeline and Artifact Lab also accept `--allow-external-google` for its authorized recording. Capture model identity and a bounded success/error status, with no credentials or private contents. Do not treat an API response as verified musical notation or let its failure erase the local results. Keep all other recordings local and clear the temporary key from the environment after testing (`unset GEMINI_API_KEY` in the same terminal).

The repertoire fingerprint database is recipient-owned. Build or update it only from user-provided/authorized score files, using `"$transcription_py" "$studio_root/scripts/repertoire_fingerprint.py" index --index RECIPIENT_INDEX.json SCORE.musicxml`; use the default `~/.local/share/kynlo-form-tutor/repertoire/index.json` when the lecture pipeline needs it. A known score can work without a populated catalogue, but an empty/small catalogue cannot establish arbitrary work identification. Do not import the author's repertoire archive.

## 5. Exact Mochi video runtime (macOS)

The packaged Mochi adapter's frozen lock and engine inputs are verified by `assets/mochi-whiteboard-v3-adapter/baseline.json`. The lock SHA-256 is `5de6622db7c8fccc9db389e8b2ba1a94b6ccdbc31565df1c6f9c0c491254d035`. The lock includes Playwright 1.65.1, whose default Chromium revision is 1255, while the actual accepted video baseline uses Chromium headless shell revision 1243 and version `153.0.8010.12`. The [official Playwright 1.63.0 browser manifest](https://github.com/microsoft/playwright/blob/v1.63.0/packages/playwright-core/browsers.json) identifies that exact revision. Keep the renderer lock unchanged and provision the old exact browser using a separate installer.

Use the verified repository `runtime-sources/mochi-node-lock` directory as `lock_source`. The source installer supplies the runtime copies, which must match. For a fresh runtime with no installed `node_modules` and an authorized local dependency/browser install:

```sh
lock_source="$STUDIO_REPO/runtime-sources/mochi-node-lock"
mkdir -p "$mochi_runtime" "$studio_runtime/mochi-browser-provisioner"
cmp "$lock_source/package.json" "$mochi_runtime/package.json"
cmp "$lock_source/package-lock.json" "$mochi_runtime/package-lock.json"
shasum -a 256 "$mochi_runtime/package-lock.json"
# Keep the exact transitive versions; skip auto-installing the incorrect newer browser.
npm ci --prefix "$mochi_runtime" --ignore-scripts
npm install --prefix "$studio_runtime/mochi-browser-provisioner" --save-exact --ignore-scripts playwright@1.63.0
export PLAYWRIGHT_BROWSERS_PATH="$mochi_runtime/browser-cache"
PLAYWRIGHT_SKIP_BROWSER_GC=1 "$studio_runtime/mochi-browser-provisioner/node_modules/.bin/playwright" install chromium --only-shell
```

Resolve the actual executable inside `chromium_headless_shell-1243`, run `--version` and confirm exactly `153.0.8010.12`. Export `MOCHI_CHROMIUM_EXECUTABLE` as its absolute path. Export `MOCHI_WHITEBOARD_SOURCE="$whiteboard_root"` and `MOCHI_RUNTIME_ROOT="$mochi_runtime"`. The runtime also requires `swift`, `swiftc`, FFmpeg, `ffprobe`, the native Apple Siri enhanced Nora voice (`com.apple.siri.natural.Nora`, quality 2 in the reference) and `/System/Library/Components/CoreAudio.component/Contents/Resources/gs_instruments.dls`. Verify the actual voice identity and quality, and follow the documented macOS voice-install/permission process if missing. Do not download or copy the author's voice bank or credentials. The included Excalidraw-compatible assets, local Swift audio helper and patched adapter preserve the measurable timeline and current pilot gate. Review the exact upstream/adapter integrity, Node and browser dependencies with `python3 scripts/mochi_whiteboard.py doctor` (run from the Studio root). Initialize a new video revision with `python3 scripts/mochi_whiteboard.py init NEW_REVISION` and use `references/mochi-whiteboard-v3-production.md` to create a representative playable pilot. The pilot must contain real score source, progressive reveals, Mochi, measured audio and protected listening windows. Run the real renderer, inspect results, record/verify the current pilot with the adapter, and only then run full-video rendering. Never bypass this gate to claim parity.

## 6. Component-specific acceptance

Use a new temporary directory as `smoke_dir` under approved storage. Check each command's actual exit code and output. These tests use original synthetic inputs or a recipient-provided authorized input, and never write to existing learning history. Start with:

```sh
cd "$studio_root"
"$core_py" -B -m unittest discover -s tests -p 'test_search_retrieval.py' -v
"$core_py" -B scripts/search_knowledge.py 'continuation fragmentation' --domain form --store "$smoke_dir/empty-store" --limit 2
sh -n scripts/ctps
sh -n scripts/tpa
scripts/ctps artifact_lab.py doctor
"$core_py" -B scripts/learning_pack.py doctor
"$core_py" "$score_root/scripts/score_harmony.py" --doctor
"$core_py" "$studio_root/scripts/audio_score_listener.py" --doctor --json --local-only
"$core_py" "$studio_root/scripts/presentation_studio.py" doctor
"$core_py" "$ppt_root/scripts/verify_install.py"
node "$ppt_root/scripts/template-gallery.mjs" --check
sh "$spoken_root/scripts/render-script.sh" "$spoken_root/assets/example-script.json" --validate-only
"$core_py" "$studio_root/scripts/mochi_whiteboard.py" doctor
```

Then prove each requested capability separately:

| Component | Evidence required for actual acceptance |
|---|---|
| Caplin tutoring | Search a bundled concept, return anchored source passages and explain them. Synthetic retrieval tests and reference search establish the local retrieval route. |
| Assignment proof | Analyze an original/supplied score with real measure anchors and prepare/review the requested annotated score + analytical essay and standalone self-proof. Check source and structure, not a guessed score. |
| Learning Pack | Run `learning_pack.py intake HANDOUT --output NEW/intake` with a synthetic Markdown/PDF or authorized source, ask/resolve the brief, author the content using `schema`, then `brief`, `build`, `verify` and `review-pages` per `references/learning-pack-workflow.md`. Require an actual selected PDF/export where requested, including visual review. |
| Theory Pedagogy | Test on a recipient-owned KB or synthetic course notes. Verify `THEORY_PEDAGOGY_KB` points to authorized material and distinguish course evidence, external source and interpretation. Private original course materials are not part of the distribution; obtain lawful sources if needed. |
| Music Artifact Lab | `scripts/ctps artifact_lab.py generate-example 'triad inversions' -o "$smoke_dir/contrast" --render`; inspect `manifest.json`, read one actual generated MusicXML using `scripts/ctps artifact_lab.py read-score SCORE.musicxml --source-id synthetic-smoke -o "$smoke_dir/read"`. For printed OMR use bundled `"$core_py" "$score_root/scripts/score_harmony.py" "$score_root/tests/fixtures/cadence-suite.pdf" -o "$smoke_dir/omr"`; visually compare the result against the fixture. Record actual MuseScore engraving/WAV availability. |
| Lecture audio/performance | Use the contrast's actual original WAV or a short authorized test recording. `"$core_py" scripts/transcribe_lecture.py AUDIO -o "$smoke_dir/asr" --model "$whisper_snapshot"`; `"$core_py" scripts/lecture_audio_pipeline.py AUDIO -o "$smoke_dir/lecture" --known-score KNOWN.musicxml --local-only`. Check actual segmentation, AMT output and timestamped review status. Separately check the explicitly authorized Gemini route if required. |
| PPT and spoken scripts | Display template preview and record actual selected/delegated style via `presentation_studio.py select --theme academic-clean --selected-by user --out "$smoke_dir/selection.json"` (use actual choice and matching spec). For the academic choice, build using `presentation_studio.py build --spec "$ppt_root/examples/listening-example.spec.json" --selection "$smoke_dir/selection.json" --out "$smoke_dir/presentation"`; inspect `deck.pptx`, HTML, notes, hashes, `python "$ppt_root/scripts/inspect-pptx.py" DECK_DIR`, and the existing `qa-dual.py` with real Node/Chrome/LibreOffice paths. Run the companion regressions using `"$core_py" -B -m unittest discover -s "$ppt_root/tests" -p 'test_*.py' -v`. Also `sh "$spoken_root/scripts/render-script.sh" "$spoken_root/assets/example-script.json" --output-prefix "$smoke_dir/spoken"`; verify editable DOCX colored filler runs, HTML and rehearsal/presenter files. |
| Mochi | Actual pilot with readable source and notation, progressive whiteboard motion, narration, captions, timing and musical example. See Step 5 and validate the pilot gate before rendering the full video. |
| Continuous Learn/SQLite | Create one synthetic Markdown test source, ingest into an isolated store with `scripts/ingest_resource.py` using `--title`, `--source-type lecture-notes`, `--authority student` and `--store "$smoke_dir/learned"`; verify by `search_knowledge.py QUERY --store "$smoke_dir/learned"`, and rebuild the isolated SQLite index with `scripts/rebuild_intelligence.py --store "$smoke_dir/learned"`. Check manifest, receipt, retrieval and SQLite store creation. |

For all paths named `NEW`, `AUDIO`, `SCORE`, `KNOWN`, `HANDOUT` and `DECK_DIR` substitute actual inspected paths. A doctor checks dependencies, a fixture establishes only the observed behavior, and an end-user artifact needs its own source/visual/audio QA. Report setup as incomplete when any requested engine, provider, source, platform or device gate remains blocked. Record all independent successful paths even when a separate dependency is unavailable.

## 7. Distribution and licensing checkpoint

This development setup stages owner-supplied sources and pinned runtime references. Preserve all adjacent license notices, original-source hashes and provenance. The Tutor Framework is Apache-2.0, bundled Guizang presentation upstream is AGPL-3.0, SlideCraft/editorial-pptx references and Simon Skills whiteboard are MIT, and the included font's OFL notice must be kept. The Learning Pack's source snapshots retain individual licenses. PyMuPDF's installed package lists AGPL-3.0 or a commercial license, Verovio LGPL-3.0, and Audiveris/MuseScore have their own licenses. Respect dependency and model redistribution terms. The owners' local standalone wrappers and original Studio root lacked a verified top-level public distribution license at the audited revision. Resolve those grants and applicable copyleft obligations, the PptxGenJS advisories, and fresh recipient integration tests before claiming public distribution readiness. The private knowledge bases, course material, books, recordings, credentials, proprietary runtime packages and downloaded model caches are not bundled.

## Existing installation and learning records

This release has a new package identity and uses fresh Kynlo Labs installation paths. Keep the previous installation and its learning data until migration has been verified. In the new session, choose the existing recipient-owned store explicitly with `--store /path/to/your/previous/local/store` or export `KYNLO_PEDAGOGY_STUDIO_STORE` to that path. Separate form and pedagogy stores can be selected with `KYNLO_TUTOR_STORE` and `THEORY_PEDAGOGY_STORE`. The manifest, evidence records and SQLite store stay at their original paths. Verify retrieval and inspect data before requesting any migration. Installed runtimes can be reused by specifying the documented verified framework, Python, model and tool paths; avoid copying or overwriting private data.
