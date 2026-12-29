# Kynlo Labs Presentation Studio: staged unified dual output

This skill builds an interactive Guizang-based HTML deck and an editable PPTX from the same version-1 slide master. See `SKILL.md`, `references/dual-output.md`, and `examples/listening-example.spec.json`.

Display the local visual gallery before choosing a template and palette for each new presentation. `scripts/template-gallery.mjs --show` returns gallery and image paths; `references/visual-selection.md` describes displaying previews and recording the choice for `--selection`. The style catalog includes Guizang's five Editorial palettes and four Swiss palettes, plus a separate academic adaptation. Source slide layout IDs can be requested for manual native reconstruction; choosing an ID does not automatically generate that exact layout. See `references/guizang-style-guide.md` for typography, source layouts, and the limits of native reconstruction. The shared subset covers native text, geometric shapes, tables, picture objects, speaker notes, and an optional native slide fade. MusicXML sources are preserved next to score engravings. Special HTML effects and editable individual musical notes are not generally converted. The original Guizang source, license and hash manifest remain in `vendor/` and `VENDOR_SHA256SUMS.txt`.

Theory Pedagogy's Presentation Studio adapter uses this shared module for requested presentations. Its course knowledge base, Learn mode and musical evidence remain with Theory Pedagogy; the presentation module does not contain private course materials.

The PptxGenJS route reuses an existing dependency, but its currently installed transitive dependency tree has outstanding security advisories. The optional Artifact Tool backend is restricted to internal evaluation and testing by its installed license. See `references/research-receipt.md` before wider use. No dependency, global skill link, or background update is installed by this package.

Additional pinned MIT-licensed design references and their editable reconstructions are described in [open-source designs](references/open-source-designs.md).
