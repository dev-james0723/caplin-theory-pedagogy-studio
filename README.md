# Caplin & Theory Pedagogy Studio (`caplin-theory-pedagogy-studio`)

[繁體中文說明](README.zh-Hant.md) · [Skill Contract (`SKILL.md`)](SKILL.md)

**Caplin & Theory Pedagogy Studio** is James Au's unified 2-in-1 composite AI agent skill merging **Caplin Classical Form Private Tutor (`caplin-form-tutor` v3.7)** and **IU Music Theory Pedagogy Assistant (`theory-pedagogy-assistant`)** into one cohesive music-theory analysis, pedagogy, symbolic/audio artifact, learning-pack, presentation, and whiteboard-video studio.

## Install v1.1.1

**Share this repository and the [English Setup Prompt](setup/SETUP_PROMPT.md) or [繁體中文 Setup Prompt](setup/SETUP_PROMPT.zh-Hant.md).** The setup skill guides full desktop installation, opens the illustrated [interactive learning guide](guide/index.html), configures the local runtimes and asks the user to enter their own optional Google Gemini key securely in their Terminal.

For a published GitHub release, register its marketplace and install the Studio:

```sh
codex plugin marketplace add dev-james0723/caplin-theory-pedagogy-studio --ref v1.1.1
codex plugin add caplin-theory-pedagogy-studio@caplin-theory-studio
```

If the release tag has not been created yet, use `--ref main` only after verifying that main contains the v1.1.1 manifest. In desktop Codex or ChatGPT, select the installed plugin and paste the setup prompt. The setup agent downloads the repository, verifies its manifest, opens the tutorial, installs source companions and follows [the runtime installation guide](setup/runtime-installation.md). Advanced components require their platform-specific local runtimes; full Mochi video generation requires compatible macOS and a verified pilot. Optional Gemini audio uses the recipient's own key and explicit recording authorization.

### Cross-client one-click local setup

From the verified checkout, inspect the selected installed AI clients first:

```sh
python3 -B setup/install_hosts.py --host codex --host claude-code --host perplexity-computer
```

With the recipient's approval, append `--install` to the selected hosts. The adapter installs and verifies supported local Codex/Claude Code clients without overwriting a conflicting marketplace. For Claude Code directly, use `claude plugin install caplin-theory-pedagogy-studio --marketplace 'dev-james0723/caplin-theory-pedagogy-studio#v1.1.1'` after the release tag exists, then invoke `/caplin-theory-pedagogy-studio:setup`. For Perplexity Computer, follow [the portable plugin import and local-device setup](setup/perplexity-computer.md); any account-side import must use its own authorized interface. One-click local setup still respects the user's chosen host, permissions and private credentials.

For manual local setup from the verified checkout:

```sh
python3 -B setup/install_sources.py
python3 -B setup/install_sources.py --install --only guide --open-guide
python3 -B setup/install_sources.py --install
```

Then follow the runtime guide, run actual component smoke tests, and open the tutorial again with `python3 -B setup/install_sources.py --open-guide`. [Support](SUPPORT.md) · [Privacy](PRIVACY.md) · [Terms](TERMS.md) · [License](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES.md).

## Unified Architecture

```mermaid
flowchart TD
    U["User Query / Score / Audio / Assignment"] --> R["Unified Task Router (SKILL.md)"]
    R --> C["Part I: Caplin Form & Assignment Proof Engine"]
    R --> P["Part II: IU Theory Pedagogy & R005/R006 Retrieval"]
    R --> A["Part III: Music Artifact Lab & Audio-Score Pipelines"]
    R --> S["Part IV: Delivery Studios & Persistent Intelligence"]

    C --> C1["Bundled Caplin Maps (pp. 1-759) + Decision Guide"]
    C --> C2["12 Hard Rules + v3.6 Assignment Engine (Score-First PDF + Standalone Self-Proof)"]
    C --> C3["Goal-Driven Learning Packs (scripts/learning_pack.py)"]

    P --> P1["5-Tier Course Hierarchy ([課程材料] / [外部來源] / [解釋/推論])"]
    P --> P2["Private Course KB + R005 Open Music Theory v2 + R006 Hutchinson"]

    A --> A1["Theory Example Generator (Editable MusicXML + MuseScore PDF/WAV)"]
    A --> A2["Universal Score Reader (MusicXML + score-harmony-analyzer OMR)"]
    A --> A3["Lecture Music Mapper & Offline faster-whisper + Repertoire Fingerprint"]

    S --> S1["Presentation Studio (james-simplistic-ppt-skill + No-Corner-Chrome)"]
    S --> S2["Mochi Whiteboard v3 Video Studio (scripts/mochi_whiteboard.py)"]
    S --> S3["James Spoken Script (70/30 Explanation-Led + Blue Fillers)"]
    S --> S4["Unified Learning Store & SQLite Knowledge Graph v2"]
```

## Merged Capabilities (100% Lossless Consolidation)

| Module | Origin | Key Files & Entrypoints | Capabilities Preserved |
|---|---|---|---|
| **Caplin Classical Form Tutoring & Score Protocol** | `caplin-form-tutor` | `references/knowledge-pages-1-200.md` .. `599-759.md`, `sentence-period-decision-guide.md`, `score-analysis-protocol.md`, `terminology-zh-hant.md` | Bottom-up & top-down formal function analysis, real-measure hypermeter, cadence syntax, bilingual Cantonese/Traditional Chinese + English labels |
| **12 Hard Rules & Assignment Proof Engine** | `caplin-form-tutor` | `SKILL.md` (Part I), `tutor_framework.domains.music.lesson` | Professor terminology authority, `BI′` & nested brackets, Crux correspondence proof, 5–6 paragraph undergraduate essay voice, `annotated-score-and-essay.pdf` + standalone `self-proof.pdf`, standing 1–3 registered intentional mistakes |
| **Goal-Driven Learning Packs** | `caplin-form-tutor` | `scripts/learning_pack.py`, `learning-pack-runtime.json`, `references/learning-pack-workflow.md`, `references/learning-pack-skills/` | Page intake, 3–5 adaptive questions, `LearningBrief`, guided/coached answer withholding, notes, quizzes, flashcards, cheat sheets, mindmaps |
| **IU Music Theory Pedagogy & Textbook Crosswalk** | `theory-pedagogy-assistant` | `scripts/search_knowledge.py`, `references/evidence-and-citation.md` | 5-tier course source hierarchy, syllabus vs. Canvas conflict tracking, `T001`/`T002` transcript citation rules, full-chunk `R005` (*Open Music Theory* v2) and `R006` (Hutchinson Sept 2025) pedagogical comparisons |
| **Music Artifact Lab** | `theory-pedagogy-assistant` | `scripts/artifact_lab.py`, `scripts/tpa`, `scripts/ctps`, `references/artifact-lab.md` | Theory Example Generator (MusicXML + local MuseScore PDF/WAV), Universal Score Reader (MusicXML + `score-harmony-analyzer` OMR), Lecture Music Mapper |
| **Lecture Audio & Performance Recording Feedback** | Both | `scripts/lecture_audio_pipeline.py`, `scripts/audio_score_listener.py`, `scripts/repertoire_fingerprint.py`, `scripts/score_audio_align.py`, `scripts/transcribe_lecture.py` | Speech/music segmentation (`speech_over_music`), offline `faster-whisper` ASR, Basic Pitch + ordered MIDI onset repertoire fingerprinting, known-score alignment, `--local-only` & authorized Gemini semantic audio candidate feedback |
| **Presentation Studio & Spoken Scripts** | Both | `scripts/presentation_studio.py`, `references/presentation-studio.md` | Shared `james-simplistic-ppt-skill` visual template gallery preview, clean-score-first slides, `JAMES-PPT-NO-CORNER-CHROME`, automatic `james-spoken-script` (70/30 explanation-led, blue fillers) |
| **Mochi Whiteboard v3 Video Studio** | Both | `scripts/mochi_whiteboard.py`, `assets/mochi-whiteboard-v3-adapter/`, `assets/mochi-character-sheet.png` | Verified Mochi character sheet & 5 poses, pilot gate (`record-pilot` / `verify-pilot`), 48 kHz audio/cue timing, full-performance finale |
| **Continuous Learn Mode & SQLite Knowledge Graph v2** | Both (Unified Superset) | `scripts/learning_store.py`, `scripts/ingest_resource.py`, `scripts/intelligence_store.py`, `scripts/learning_models.py`, `scripts/link_evidence.py`, `scripts/query_intelligence.py`, `scripts/rebuild_intelligence.py` | Multi-store compatibility (`studio`, `caplin`, `pedagogy`), `.docx`/`.pdf`/Markdown/audio provenance, cross-Mac derived-file resolution, `SUPERSEDED` version tagging, Schema v2 graph (`Personal Error Model` + `Professor Evidence Model`) |

## Quick Verification & CLI Usage

```sh
# 1. Search across bundled Caplin knowledge maps, Theory Pedagogy KB, and learned stores
python3 scripts/search_knowledge.py "continuation fragmentation" --domain all
python3 scripts/search_knowledge.py "figured bass" --domain pedagogy

# 2. Check local runtime & adapter readiness (no private audio uploaded)
scripts/ctps artifact_lab.py doctor
python3 scripts/learning_pack.py doctor
python3 scripts/audio_score_listener.py --doctor --json
python3 scripts/mochi_whiteboard.py doctor

# 3. Run the complete unified regression test suite
PYTHONPATH=. python3 -m unittest discover -s tests -p "test_*.py" -v
```

## Privacy & Repository Boundary

Private course recordings, Canvas exports, student transcripts, and full copyrighted textbooks remain strictly outside this repository in `~/.local/share/caplin-theory-pedagogy-studio/`, `~/.local/share/caplin-form-tutor/`, `~/.local/share/theory-pedagogy-assistant/`, and `theory-pedagogy-assistant-private-kb`.

## Runtime portability (introduced in v1.1.0)

The unified Studio uses two exact Tutor Framework checkouts: 4962379 for Artifact Lab and Learning Packs, and 8a4635e for the Assignment Proof Engine, with the tested accurate/challenge-mode patch. Plugin setup configures recipient-owned sources and runtimes. Google Gemini audio review remains available through the recipient’s own API key and explicit transfer authorization. Mixed speech/music spans require source review.
