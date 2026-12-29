# OMR runtime and troubleshooting

## Supported engine

The candidate targets Audiveris 5.11.0 or a compatible later version. Audiveris is local, open-source OMR for printed Common Western Music Notation. It does not support handwritten scores and its own documentation says the recognition output must be reviewed and corrected.

Official sources:

- Handbook and scope: <https://audiveris.github.io/audiveris/_pages/handbook/>
- Batch CLI: <https://audiveris.github.io/audiveris/_pages/guides/advanced/cli/>
- Binary installers: <https://audiveris.github.io/audiveris/_pages/tutorials/install/binaries/>
- Input formats: <https://audiveris.github.io/audiveris/_pages/tutorials/quick/load/>
- Scanning guidance: <https://audiveris.github.io/audiveris/_pages/guides/advanced/scanning/>
- Known notation limits: <https://audiveris.github.io/audiveris/_pages/reference/limitations/>
- Audiveris 5.11.0 release: <https://github.com/Audiveris/audiveris/releases/tag/5.11.0>

## macOS installation candidate

Use the official architecture-specific DMG. On Apple Silicon the expected asset is:

```text
Audiveris-5.11.0-macosx-arm64.dmg
```

The DMG bundles its own Java runtime, so system Java is not required. The macOS app is unsigned; follow the official one-time Privacy & Security approval instructions. Do not bypass Gatekeeper or remove quarantine metadata silently.

After installation, the expected executable is:

```text
/Applications/Audiveris.app/Contents/MacOS/Audiveris
```

The skill also honors `AUDIVERIS_BIN` and `--audiveris-bin`.

## Batch invocation

The script uses an argument array equivalent to:

```bash
/Applications/Audiveris.app/Contents/MacOS/Audiveris \
  -batch -export -save \
  -output /absolute/run/omr \
  -- /absolute/input.pdf
```

On macOS the bundled wrapper sets `JAVA_TOOL_OPTIONS` to include `-Djava.awt.headless=true` for the Audiveris child process only. This prevents Java AppKit registration from aborting a batch PDF conversion in a non-GUI agent session. The user's existing Java flags and global configuration remain unchanged.

Audiveris 5.11.0 expects Tesseract language data with legacy engine support (official [`tessdata` 4.1.0](https://github.com/tesseract-ocr/tessdata/tree/4.1.0)). Install the desired languages through Audiveris **Tools → Languages**, or point `TESSDATA_PREFIX` at a compatible, existing tessdata directory according to the [official OCR language guide](https://audiveris.github.io/audiveris/_pages/guides/main/languages/). A `tessdata_fast`/LSTM-only English file may be detected as installed but fail OCR in Audiveris; musical recognition can proceed, with score text requiring review.

`-export` produces MusicXML and invokes transcription. `-save` retains `.omr` recovery/correction data. Always check both the process exit code and the existence of non-empty, parseable `.mxl`/MusicXML outputs.

## Scan preparation

Audiveris recommends roughly 300 DPI, or about 400 DPI for small symbols; excessive upscaling wastes memory without restoring information. Prefer straight, evenly lit grayscale scans with no page shadow or warping. Do not apply scanner “text” or “line art” modes that destroy fine notation.

## Failure routing

| Symptom | Action |
|---|---|
| Audiveris not found | Run `--doctor`; install the official DMG only after user approval. |
| Gatekeeper blocks the app | Follow the official Finder/System Settings flow; do not disable Gatekeeper globally. |
| Exit code is non-zero | Preserve `audiveris.log`; do not analyze guessed notes. |
| Exit code 0 but no MusicXML | Treat as processing failure, not success. |
| Some pages fail | Rerun selected pages or page-by-page and report the partial coverage. |
| Missing heads/stems/voices | Correct in Audiveris GUI, export again, then rerun symbolic analysis. |
| Several `.mxl` files appear | Analyze each movement/unit independently; do not choose one silently. |

Known Audiveris limitations include opposed stems, some tuplets, chord-name accidentals, octave-shift handling, and lossy MusicXML export. Retain the `.omr` file so corrections are possible.
