# Selected open-source design references

These are original sample masters and editable reconstructions inspired by pinned source references, not automatic imports of arbitrary HTML templates. Each new choice uses the same structured slide specification for the Guizang presenter shell and native PowerPoint objects. Preview slides are illustrative only. A theme selection sets colors and fonts; the author must adapt the matching example master and construct slide geometry for the actual content. Source names and licenses appear in the picker and are retained locally.

| Picker | Reference | Visual direction |
| --- | --- | --- |
| N1 Paper & Ink | SlideCraft, Paper & Ink | Warm paper, Georgia, crimson rule and generous margins. |
| N2 Swiss Modern | SlideCraft, Swiss Modern | White, black and red; bold Arial and asymmetric blocks. |
| N3 Notebook Tabs | SlideCraft, Notebook Tabs | Cream paper, mint/lavender/pink tabs and quiet typography. Tabs must remain outside any clean score. |
| N4 Electric Studio | SlideCraft, Electric Studio | White and vivid blue, sans-serif and simple split layouts. |
| N5 Editorial White | editorial-pptx-deck | White, Georgia headings and a thin red rule; sample table is native. |

SlideCraft: [f6b9658](https://github.com/wellkilo/SlideCraft/tree/f6b9658bc6a18888a70f0a3c4af3fb224cdc305b), MIT, original [STYLE_PRESETS.md](../vendor/open-source/slidecraft/references/STYLE_PRESETS.md) and [LICENSE](../vendor/open-source/slidecraft/LICENSE). Editorial deck: [ba7b66f](https://github.com/sharonzhang98/editorial-pptx-deck/tree/ba7b66f5027f5a5fb60ddee385766f893959c7d7), MIT, original [tokens](../vendor/open-source/editorial-pptx-deck/shared/tokens.css), eight HTML layout references and [LICENSE](../vendor/open-source/editorial-pptx-deck/LICENSE). `SOURCE.json` records upstream hashes for copied reference files; `VENDOR_OPEN_SOURCE_SHA256SUMS.txt` records the local inventory. Upstream images, code and sample copy are not used in the generated examples.

The sources specify fonts that may not be installed; the masters use Georgia, Arial and Courier New as locally available approximations. No fonts are embedded. No shadows, gradients, browser effects or upstream image assets are required for these examples. Colors, spacing, wrapping and font metrics can differ between applications; inspect each output. The exact color tokens, source identity and original style are in `assets/guizang-style-catalog.json`, with illustrative masters in `examples/sc-*.spec.json` and `examples/ed-white-red.spec.json`.

For music, preserve the clean-score-first contract, source MusicXML, faithful engraving, meaningful later annotations, notes and course provenance. These design references must never introduce decorative markings on notation. A picture is editable as a movable or replaceable picture, not as individually editable notes.
