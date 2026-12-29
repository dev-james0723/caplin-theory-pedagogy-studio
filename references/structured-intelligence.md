# Structured intelligence model

The persistent database lives at ~/.local/share/theory-pedagogy-assistant/intelligence.sqlite3. Raw sources and derived text remain separately archived; the SQLite database is the durable record for structured links, claims, revisions, and learning models, so routine synchronization must be non-destructive.

Core graph:

Source -> Lecture -> Segment -> Claim -> Concept / Pedagogy Method -> Piece -> Passage
                         \-> Music Region -> Alignment Evidence -> Passage

Artifact Lab links may connect a timestamped lecture music region to a passage only when the mapping is `verified` or `probable`. Semantic identity, AMT hypotheses, and weak alignment remain review evidence and do not create durable passage identity by themselves.

Generated theory examples live as assistant-created pedagogical artifacts linked to a concept, never as instructor/course claims.

Evidence links can connect instructor claims, verified score facts, assignment corrections, generated teaching material, and later revisions without overwriting history.

## Professor Evidence Model

A single instructor statement is an observation, not a general teaching principle. Generalize only after at least two independent evidence instances. Keep supporting and counterexample claims available for inspection.

## Personal Error Model

Track only concrete corrected behaviors tied to course work. Never infer intelligence, motivation, personality, diagnosis, or ability. A pattern requires at least two independent correction events.

## Revision history

New score or pedagogical analyses supersede older analyses rather than deleting them. Preserve alternatives and record deciding evidence.

## Retrieval direction

- Piece/measure question: retrieve passage -> score evidence -> instructor evidence -> assistant analysis.
- Concept question: retrieve concept -> lecture examples -> repertoire examples -> pedagogy methods.
- Teaching-method question: retrieve pedagogy method -> all independent lecture examples -> course materials -> external context.
