# Colour format and offline renderer

Every intentional filler word is **blue**. This is an owner requirement. The other colours below are proposed defaults and may be changed if the recipient asks. Do not treat every occurrence of a polyfunctional word such as “so”, “well”, “like”, “right”, “actually”, or “you know” as a filler: tag the intended function in context.

Deliver the actual coloured HTML and editable DOCX. Chat, a Markdown code block, or raw HTML pasted into Markdown cannot substitute for these files. The renderer is offline and has no LLM API, paid-service, package-download, or network dependency.

## Palette and meaning

All colours are on white. The renderer explicitly applies the colour to each Word run and uses matching CSS in the standalone HTML.

| Role | Colour | Meaning and treatment |
| --- | --- | --- |
| `speech` | `#202124` | Ordinary spoken words |
| `filler` | `#0057B8` | Every intentional filler; blue takes priority over neighbouring roles |
| `emphasis` | `#6B21A8` | Spoken emphasis; also bold |
| `audience` | `#006B57` | Audience address, question, or invitation to respond |
| `cue` | `#5B6472` | Unspoken direction; italic and enclosed in square brackets |
| Presenter timing and sources | `#5B6472` | Unspoken reference material in the separate presenter guide |

The compact legend labels all five roles. Headings and bracketed cues are not spoken. The role colours each have at least 4.5:1 contrast against white; colour also has structural support through the legend, bold emphasis, and bracketed italic cues. Colour alone does not distinguish every spoken function for a reader who cannot see the palette. Use the structured JSON or the Word character-style names for an explicit role record.

### Overlapping meaning

Use **adjacent flat segments**, never nested spans or a list of roles. A filler inside a question or emphasized sentence gets its own `filler` segment:

```json
[
  { "role": "audience", "text": "What would, " },
  { "role": "filler", "text": "um, " },
  { "role": "audience", "text": "change your mind?" }
]
```

For an emphasized sentence, use `emphasis`, `filler`, `emphasis` in the same way. The filler is blue; adjacent emphasis remains purple and bold. A filler segment is not bold merely because the surrounding words are emphasized. A segment has exactly one role. Preserve the author’s chosen words and punctuation; use segment boundaries only to mark functions.

## Command

Use `sh`, including on a Mac:

```sh
sh /absolute/path/to/kynlo-spoken-script/scripts/render-script.sh \
  /absolute/path/to/script.json \
  --output-prefix /absolute/path/to/output/rehearsal-script
```

This writes:

| Suffix | Purpose |
| --- | --- |
| `.html` | Standalone coloured script; open directly in a browser |
| `.docx` | Editable Word document with real per-run colours and character styles |
| `.txt` | Speakable text only, for rehearsal or downstream speech tools |
| `.presenter-guide.html` | Separate timing and source reference, styled in grey |
| `.presenter-guide.txt` | Plain-text version of the presenter guide |

This renderer puts timing in a separate presenter guide, keeping it out of the main script HTML, DOCX, and speakable text. That is an export design choice, not a restriction on what the presenter may include in presenter notes. Source records and paragraph-to-source mappings also appear in the guide. No decorative page/slide identifiers or page-number fields are automatically generated. A supplied section label may include a useful presenter reference such as “Slide 3 — Listening example”; the renderer preserves it. the Studio’s default against visible slide IDs concerns audience-facing slides, not these presenter documents.

Files are not overwritten by default. Use `--force` only when replacing the specified output set is intended. All input is validated before any output is created. Without `--force`, a failed write removes newly created output files. Forced replacement is atomic per file but is not a transaction across the entire output set; a filesystem failure can leave a mixture of old and new files. Re-run after resolving the failure.

To validate without generating files:

```sh
sh /absolute/path/to/kynlo-spoken-script/scripts/render-script.sh \
  /absolute/path/to/script.json --validate-only
```

Interpreter selection, in order: `CODEX_PRIMARY_RUNTIME_PYTHON` if set, otherwise `KYNLO_SCRIPT_PYTHON` if set, otherwise `python3`. Set these variables to a Python executable, not a command with arguments. Python 3.8 or later with its standard library is sufficient. An explicitly selected but unavailable interpreter causes a failure; the script does not silently switch interpreters or install anything.

The renderer uses portable standard-library OOXML so a normal Mac Python installation can create the Word document without `python-docx` or LibreOffice. Rendering the DOCX for visual inspection is a separate verification step and may require a suitable document renderer. Structural validation is not a claim that every page has been visually checked.

## JSON schema, version 1

JSON must be UTF-8. Unknown fields, duplicate keys, malformed JSON, non-finite constants, invalid types, invalid roles, missing required fields, unsupported XML characters, and unresolved source IDs are errors. Object key order is immaterial. Array order is the exact script order.

### Document

| Field | Required | Type and rule |
| --- | --- | --- |
| `title` | Yes | Nonempty string; document heading, not spoken |
| `sections` | Yes | Nonempty array of section objects |
| `version` | No | Integer `1`; if omitted, version 1 is assumed |
| `language` | No | Language tag such as `en-US`; default `en-US` |
| `sources` | No | Array of source objects; default empty |

### Section

| Field | Required | Type and rule |
| --- | --- | --- |
| `paragraphs` | Yes | Nonempty array of paragraph objects |
| `label` | No | Nonempty presenter heading; not spoken; may include a slide ID when useful |
| `timing` | No | Nonempty string, such as `0:00–0:45; estimate`; printed only in the presenter guide |

### Paragraph

| Field | Required | Type and rule |
| --- | --- | --- |
| `segments` | Yes | Nonempty array of segment objects |
| `sources` | No | Array of distinct source IDs defined by the document; the guide identifies the section and paragraph |

A paragraph may contain only a cue, but the document must contain some spoken text. Put pauses and performance directions in cue segments. Keep all timing estimates in `section.timing`, rather than inserting timestamps or duration labels into the script’s spoken words or cues.

### Segment

| Field | Required | Type and rule |
| --- | --- | --- |
| `role` | Yes | Exactly `speech`, `filler`, `emphasis`, `audience`, or `cue` |
| `text` | Yes | Nonempty string; may include Unicode, punctuation, spaces, tabs, and LF line breaks |
| `quoted` | No | Boolean; default `false`. Set `true` only for an explicit literal quotation or metalinguistic mention whose `um`/`uh` is not an inserted delivery filler |

Supply cue contents without enclosing brackets; the renderer adds `[` and `]` and italicizes them. Cue segments are omitted from speakable extraction. A cue such as “Play the opening phrase” is a direction; the words the speaker actually says belong in spoken roles. The renderer never silently converts spoken words into cues.

The exact `text` strings are retained: the renderer does not trim, rewrite, normalize Unicode, change punctuation, add inter-segment spaces, or classify words. Put required spaces in the segments themselves. Spoken extraction concatenates the non-cue segments in each paragraph, separates spoken paragraphs with a blank line, and ends the file with one newline. It excludes titles, headings, the legend, cue-only paragraphs, timing, and sources. Removing an inline cue does not add a space; the surrounding spoken segments must already contain the intended spacing.

HTML text and attributes are escaped. Word text is serialized as XML with preserved whitespace; tabs and LF line breaks are represented as native Word elements. CR characters, unsupported XML control characters, and lone surrogate code points are rejected with an error instead of silently changed.

Paragraphs containing supplementary music symbols (`U+1D100`–`U+1D1FF`, including the treble clef `𝄞`) receive extra line height: a 30 pt minimum in DOCX and 2.5 times the text size in HTML. This prevents tall inline notation from colliding with neighbouring lines in the tested rendering while preserving the exact text and colours. Other paragraphs keep the ordinary spacing. Glyph availability and metrics still depend on the reader’s installed fonts; inspect unusual notation in the final target viewer.

### Filler checks and quoted language

Bare, case-insensitive `um` and `uh` must be wholly inside `filler` segments, unless the literal quoted text is explicitly marked `quoted: true`. This check includes concatenated spoken paragraphs so splitting a token across multiple segments cannot conceal it. A cue mentioning either token also needs `quoted: true`.

```json
{ "role": "speech", "text": "The transcript reads, ‘um, let me think.’", "quoted": true }
```

`quoted: true` is an author assertion, not an automatic detector or a way to exempt an actual delivery filler. Keep its scope to the quoted or discussed language. Source metadata is nonspoken reference text and is exempt from the filler check. Words such as `umbrella` are not bare `um` and are accepted. Polyfunctional fillers such as `well` and `so` are deliberately not auto-detected; the author must label every intentional filler.

### Source

| Field | Required | Type and rule |
| --- | --- | --- |
| `id` | Yes | Unique nonempty string using letters, digits, `_`, or `-`; internal reference key |
| `label` | Yes | Nonempty human-readable source title or attribution |
| `url` | No | Absolute `https://` or `http://` URL, without credentials or whitespace |
| `locator` | No | Nonempty passage, section, or other location description |

The renderer does not fetch or verify sources. Source URLs become escaped hyperlinks in the guide; dangerous URL schemes are rejected. Adding a source reference records provenance; it does not establish that the source supports the paragraph. Check support during authoring.

```json
{
  "title": "A sourced explanation",
  "sections": [
    {
      "label": "The finding",
      "timing": "0:00–0:30; estimate",
      "paragraphs": [
        {
          "segments": [
            { "role": "speech", "text": "Replace this example with a verified claim." }
          ],
          "sources": ["reference"]
        }
      ]
    }
  ],
  "sources": [
    {
      "id": "reference",
      "label": "Illustrative reference — replace before use",
      "url": "https://example.com/",
      "locator": "Relevant passage"
    }
  ]
}
```

## Review before delivery

Check the structured script for completeness and spoken naturalness before rendering. Check both rich outputs for all five roles and for blue fillers inside audience and emphasis passages. Compare spoken extraction to the intended spoken words, including punctuation and Unicode. Inspect the final Word rendering page by page and the HTML in a browser when those viewers are available. Verify text does not clip, cues cannot be mistaken for speech, and document headings are not stranded. Report any visual-review limitation explicitly; do not replace the coloured files with plain text.
