# Harmonic-analysis method

## Scope

This is a high-precision first-pass assistant for common-practice tonal music. It is not a universal theory engine. Post-tonal, polytonal, graphic, jazz chord-scale, figured-bass realization, and Schenkerian tasks require different methods.

## Symbolic normalization

1. Parse MusicXML/MXL with music21.
2. Exclude unpitched-only parts.
3. Convert written parts to sounding pitch when MusicXML instrument/transposition data permits it.
4. Preserve printed measure numbers and do not expand repeats by default.
5. Restrict to the user-specified measure range before estimating key.

An uncertain transposing instrument invalidates reliable pitch-class aggregation. Treat it as a warning or stop condition rather than silently combining written wind pitches with sounding strings.

## Key selection

Precedence is:

1. user-supplied local/global key;
2. one unambiguous major/minor key encoded in the symbolic score;
3. music21 statistical key estimate.

If the file contains multiple encoded keys, the run does not silently select the
first one; it falls back to a global estimate and the passage should be split into
shorter measure ranges with explicit local keys. Even one encoded key is metadata,
not proof that the entire excerpt stays in that local key. The key evidence score
is a heuristic readability aid, not probability.

## Harmonic events

`Score.chordify()` creates a literal verticality at every musical change. That is evidence, not a complete harmonic reduction. The candidate records all verticalities and marks a structural subset using:

- chord completeness;
- recognizable triad/seventh shape;
- metrical strength;
- duration;
- density and altered-spelling warnings.

Official music21 references:

- Chordify: <https://music21.org/music21docs/usersGuide/usersGuide_09_chordify.html>
- Roman numerals: <https://music21.org/music21docs/moduleReference/moduleRoman.html>
- Chord symbols: <https://music21.org/music21docs/moduleReference/moduleHarmony.html>
- Key analysis: <https://music21.org/music21docs/moduleReference/moduleAnalysisDiscrete.html>

`romanNumeralFromChord()` can label almost any pitch collection, so a returned figure does not guarantee that the sonority is a meaningful structural chord. Dense or highly altered results enter the review queue.

## Cadence candidates

A harmonic progression is necessary but insufficient evidence for a formal cadence. The detector combines:

- V-I, V-vi/VI, IV-I, or dominant-arrival pattern;
- dominant and tonic inversion;
- final soprano scale degree;
- duration and metrical strength;
- fermata, final/double barline, or excerpt-ending evidence;
- adjacent cadential-six-four pattern where present.

Definitions:

- **PAC candidate:** root-position V(7)-I/i with scale degree 1 in the highest sounding voice.
- **IAC candidate:** authentic dominant-to-tonic arrival that fails at least one PAC condition.
- **HC candidate:** root-position dominant arrival at a plausible boundary without immediate tonic resolution.
- **DC candidate:** primary V(7)-vi in major or V(7)-VI in minor.
- **PC:** plagal-motion candidate. IV-I alone is not enough to assert formal cadential function.

For an orchestral score, the highest sounding pitch may be an instrumental doubling rather than the structural soprano. Keep all cadence labels provisional until the user or analyst verifies phrase structure and outer voices.

## Confidence semantics

`evidence_score` is a deterministic score used to sort review work. It is not calibrated accuracy. Report these dimensions separately:

- OMR status: not required, completed unchecked, or human verified;
- key evidence;
- harmony evidence;
- cadence evidence;
- decision status: provisional or unresolved until human review.

Unchecked OMR must never produce a confirmed downstream label.

## Planned high-precision extensions

The first candidate deliberately favors transparent rules. Future versions should add:

- local-key windows with multiple algorithm agreement;
- voice-specific non-chord-tone classification;
- harmonic-template alternatives and Viterbi smoothing;
- explicit written/sounding pitch-state audit by part;
- source-page/system mapping and review crops;
- semantic note/rest/tie hash before and after annotation;
- Caplin-specific formal-function analysis after cadence verification.
