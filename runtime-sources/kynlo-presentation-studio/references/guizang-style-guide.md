# Guizang visual sources for the shared master

The actual design source is the vendored [Guizang skill](../vendor/guizang-ppt-skill/SKILL.md), pinned at `c91369c449d34755d320a8b81d0734000d99d1ab`. Before designing, inspect its chosen template and references rather than treating a palette as a complete style. Current user instructions and clean-score-first teaching take priority over upstream animation, decoration and image defaults.

For each new presentation, the user can choose the Editorial or Swiss base template and one of the associated palettes below, or request the separate academic adaptation. The user can also name source layout references for individual slides. An author must reconstruct those layouts with shared native objects; the IDs do not generate the original layouts by themselves. Run `scripts/render-dual.mjs --list-templates` to list the available template and palette IDs. See the [dual-output guide](dual-output.md) for selection at build time.

## Style A: editorial magazine / electronic ink

Use [template.html](../vendor/guizang-ppt-skill/assets/template.html), [five palettes](../vendor/guizang-ppt-skill/references/themes.md), [layouts](../vendor/guizang-ppt-skill/references/layouts.md) and [components](../vendor/guizang-ppt-skill/references/components.md). The source uses a serif-led hierarchy, generous margins, mono metadata, and alternating light/dark editorial pacing. Palette IDs:

| Master `theme` | Guizang palette |
|---|---|
| `monocle-classic` | Ink Classic / Monocle |
| `indigo-porcelain` | Indigo Porcelain |
| `forest-ink` | Forest Ink |
| `kraft-paper` | Kraft Paper |
| `dune` | Dune |

The master maps the source's exact ink, paper and tint values. Editorial's `accent` and `muted` helper tokens are wrapper adaptations, not extra upstream palette colors. Source layout references are `A01` Hero Cover, `A02` Act Divider, `A03` Big Numbers, `A04` Quote + Image, `A05` Image Grid, `A06` Pipeline, `A07` Hero Question, `A08` Big Quote, `A09` Comparison, and `A10` Lead Image + Side Text. The IDs are wrapper names for the ten numbered upstream layouts.

## Style B: Swiss internationalism

Use [template-swiss.html](../vendor/guizang-ppt-skill/assets/template-swiss.html), [four palettes](../vendor/guizang-ppt-skill/references/themes-swiss.md), [the Swiss layout library](../vendor/guizang-ppt-skill/references/layouts-swiss.md) and [the S01–S22 layout lock](../vendor/guizang-ppt-skill/references/swiss-layout-lock.md). The source uses 16-column / 8px-grid spacing, generous typography contrast, large light-weight headlines, thin dividers and one accent. Palette IDs: `ikb`, `lemon-yellow`, `lemon-green`, `safety-orange`.

The registered source layouts are S01 Index Cover, S02 Vertical Timeline + KPI, S03 Split Statement, S04 Six Cells, S05 Three Layers, S06 KPI Tower, S07 Horizontal Bar, S08 Duo Compare, S09 Dot Matrix Statement, S10 Split Closing, S11 Horizontal Timeline, S12 Manifesto + Ink Banner, S13 Three Forces, S14 Loop Form, S15 Matrix + Hero Stat, S16 Multi-card Brief, S17 System Diagram, S18 Why Now, S19 Four Cards, S20 Stacked KPI Ledger, S21 Tech Spec Sheet, and S22 Image Hero. The upstream S08 map extension and experimental layouts are not implemented by the shared renderer.

## Translating to HTML and PowerPoint

Choose the source layout before placing content. Set `design_reference` and translate its visible hierarchy into one set of editable positions. `design_reference` is metadata only: the current renderer does **not** generate or verify the complete upstream layout skeleton or pass the Swiss layout-lock validator merely from an ID. For fidelity, compare the authored HTML and PPTX against the actual source layout as well as against each other. Use native shapes, text and tables; preserve source assets and speaker notes.

The catalog transcribes the five Editorial and four Swiss palette values into both outputs. It supplies light, dark and accent surfaces, but cannot reproduce every CSS effect, WebGL background or exact 200/300 font weight in PPTX. CSS fonts are not downloaded; choose available local fonts and verify cross-application substitution. The source's white-on-Safety-Orange accent pair falls below 4.5:1 contrast, so the renderer reports a warning when it is used as a surface; choose a legible foreground in the master when appropriate. `academic-clean` is the Studio’s own restrained adaptation, not a tenth Guizang palette.
