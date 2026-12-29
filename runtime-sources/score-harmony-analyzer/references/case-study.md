# Case study: Mozart cadence-excerpt packet

## Original goal

Create one reusable skill that accepts a score PDF/image, recognizes the notes, and automatically proposes chords, Roman numerals, and cadence types.

## Source characteristics

The development source is an 11-page PDF of Mozart orchestral excerpts. Each page contains one approximately 3860 x 5260 grayscale raster at 600 DPI. The score is visually clear, but it is dense orchestral notation with transposing instruments and the pages contain excerpts rather than one continuous work.

The source PDF and extracted page images are deliberately not bundled with this candidate. A public-domain composition does not automatically make a particular edition or scan redistributable.

## Reusable findings

- Text extraction returns no useful notation because musical symbols require OMR.
- Extracting embedded images can be useful for visual inspection, but Audiveris can accept multi-page PDF directly.
- A compilation of unrelated excerpts should be processed by page or excerpt when continuity would otherwise be falsely inferred.
- Orchestral scoring makes written-versus-sounding pitch a validation gate.
- A generated MusicXML file proves only that OMR completed; it does not prove that pitches, accidentals, voices, or durations are correct.

## Validation target

For this packet, a credible run must:

1. detect 11 pages and preserve page order;
2. create a parseable symbolic output or report the exact OMR failure;
3. retain the `.omr` project and captured log;
4. flag the run as review-required;
5. visually compare representative first, middle, and last excerpts;
6. verify transposing-instrument handling before interpreting orchestral verticalities;
7. avoid calling any cadence confirmed solely because a V-I pair was found.
