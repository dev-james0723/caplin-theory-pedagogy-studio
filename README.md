# Kynlo Labs — Music Theory Studio (`kynlo-music-theory-studio`)

[繁體中文說明](README.zh-Hant.md) · [Skill Contract (`SKILL.md`)](SKILL.md)

**Kynlo Labs — Music Theory Studio** combines guided classical form analysis, music theory pedagogy, symbolic and audio tools, learning packs, editable presentations, and whiteboard video lessons in one evidence-grounded teaching environment.

## Install v1.2.0

[Install the official ChatGPT/Codex desktop Plugin](https://chatgpt.com/plugins/plugins_6b33b5a018a48191b2bdb7fa840373d4) · [Pinned v1.2.0 source](https://github.com/kynlo-labs/kynlo-music-theory-studio/tree/v1.2.0)

**Share this repository and the [English Setup Prompt](setup/SETUP_PROMPT.md) or [繁體中文 Setup Prompt](setup/SETUP_PROMPT.zh-Hant.md).** The setup skill guides full desktop installation, opens the illustrated [interactive learning guide](guide/index.html), configures the local runtimes and asks the user to enter their own optional Google Gemini key securely in their Terminal.

Alternatively, register the official versioned GitHub marketplace and install the Studio:

```sh
codex plugin marketplace add kynlo-labs/kynlo-music-theory-studio --ref v1.2.0
codex plugin add kynlo-music-theory-studio@kynlo-labs-studio
```

The v1.2.0 tag pins the verified release commit `6ee5aba7280be18324e700b130f2b53f9ed5e9ec`. In desktop Codex or ChatGPT, select the installed plugin and paste the setup prompt. The setup agent downloads the repository, verifies its manifest, opens the tutorial, installs source companions and follows [the runtime installation guide](setup/runtime-installation.md). Advanced components require their platform-specific local runtimes; full Mochi video generation requires compatible macOS and a verified pilot. Optional Gemini audio uses the recipient's own key and explicit recording authorization.

### Cross-client one-click local setup

From the verified checkout, inspect the selected installed AI clients first:

```sh
python3 -B setup/install_hosts.py --host codex --host claude-code --host perplexity-computer
```

With the recipient's approval, append `--install` to the selected hosts. The adapter installs and verifies supported local Codex/Claude Code clients without overwriting a conflicting marketplace. For Claude Code directly, use `claude plugin install kynlo-music-theory-studio --marketplace 'kynlo-labs/kynlo-music-theory-studio#v1.2.0'` after the release tag exists, then invoke `/kynlo-music-theory-studio:setup`. For Perplexity Computer, follow [the portable plugin import and local-device setup](setup/perplexity-computer.md); any account-side import must use its own authorized interface. One-click local setup still respects the user's chosen host, permissions and private credentials.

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
    R --> C["Part I: Classical Form & Assignment Proof Engine"]
    R --> P["Part II: Theory Pedagogy & R005/R006 Retrieval"]
    R --> A["Part III: Music Artifact Lab & Audio-Score Pipelines"]
    R --> S["Part IV: Delivery Studios & Persistent Intelligence"]

    C --> C1["Bundled form study maps + Decision Guide"]
    C --> C2["12 Hard Rules + v3.6 Assignment Engine (Score-First PDF + Standalone Self-Proof)"]
    C --> C3["Goal-Driven Learning Packs (scripts/learning_pack.py)"]

    P --> P1["5-Tier Course Hierarchy ([課程材料] / [外部來源] / [解釋/推論])"]
    P --> P2["Private Course KB + R005 Open Music Theory v2 + R006 Hutchinson"]

    A --> A1["Theory Example Generator (Editable MusicXML + MuseScore PDF/WAV)"]
    A --> A2["Universal Score Reader (MusicXML + score-harmony-analyzer OMR)"]
    A --> A3["Lecture Music Mapper & Offline faster-whisper + Repertoire Fingerprint"]

    S --> S1["Presentation Studio (kynlo-presentation-studio + No-Corner-Chrome)"]
    S --> S2["Mochi Whiteboard v3 Video Studio (scripts/mochi_whiteboard.py)"]
    S --> S3["Kynlo Spoken Script (70/30 Explanation-Led + Blue Fillers)"]
    S --> S4["Unified Learning Store & SQLite Knowledge Graph v2"]
```

## Studio capabilities

| Module | Key Files & Entrypoints | Capabilities |
|---|---|---|
| **Classical Form Tutoring & Score Protocol** | `references/knowledge-pages-1-200.md` .. `599-759.md`, `sentence-period-decision-guide.md`, `score-analysis-protocol.md`, `terminology-zh-hant.md` | Bottom-up & top-down formal function analysis, real-measure hypermeter, cadence syntax, bilingual Cantonese/Traditional Chinese + English labels |
| **12 Hard Rules & Assignment Proof Engine** | `SKILL.md` (Part I), `tutor_framework.domains.music.lesson` | Professor terminology authority, `BI′` & nested brackets, Crux correspondence proof, 5–6 paragraph undergraduate essay voice, `annotated-score-and-essay.pdf` + standalone `self-proof.pdf`, standing 1–3 registered intentional mistakes |
| **Goal-Driven Learning Packs** | `scripts/learning_pack.py`, `learning-pack-runtime.json`, `references/learning-pack-workflow.md`, `references/learning-pack-skills/` | Page intake, 3–5 adaptive questions, `LearningBrief`, guided/coached answer withholding, notes, quizzes, flashcards, cheat sheets, mindmaps |
| **Music Theory Pedagogy & Textbook Crosswalk** | `scripts/search_knowledge.py`, `references/evidence-and-citation.md` | 5-tier course source hierarchy, syllabus vs. Canvas conflict tracking, `T001`/`T002` transcript citation rules, full-chunk `R005` (*Open Music Theory* v2) and `R006` (Hutchinson Sept 2025) pedagogical comparisons |
| **Music Artifact Lab** | `scripts/artifact_lab.py`, `scripts/tpa`, `scripts/ctps`, `references/artifact-lab.md` | Theory Example Generator (MusicXML + local MuseScore PDF/WAV), Universal Score Reader (MusicXML + `score-harmony-analyzer` OMR), Lecture Music Mapper |
| **Lecture Audio & Performance Recording Feedback** | `scripts/lecture_audio_pipeline.py`, `scripts/audio_score_listener.py`, `scripts/repertoire_fingerprint.py`, `scripts/score_audio_align.py`, `scripts/transcribe_lecture.py` | Speech/music segmentation (`speech_over_music`), offline `faster-whisper` ASR, Basic Pitch + ordered MIDI onset repertoire fingerprinting, known-score alignment, `--local-only` & authorized Gemini semantic audio candidate feedback |
| **Presentation Studio & Spoken Scripts** | `scripts/presentation_studio.py`, `references/presentation-studio.md` | Shared `kynlo-presentation-studio` visual template gallery preview, clean-score-first slides, `KYNLO-PPT-NO-CORNER-CHROME`, automatic `kynlo-spoken-script` (70/30 explanation-led, blue fillers) |
| **Mochi Whiteboard v3 Video Studio** | `scripts/mochi_whiteboard.py`, `assets/mochi-whiteboard-v3-adapter/`, `assets/mochi-character-sheet.png` | Verified Mochi character sheet & 5 poses, pilot gate (`record-pilot` / `verify-pilot`), 48 kHz audio/cue timing, full-performance finale |
| **Continuous Learn Mode & SQLite Knowledge Graph v2** | `scripts/learning_store.py`, `scripts/ingest_resource.py`, `scripts/intelligence_store.py`, `scripts/learning_models.py`, `scripts/link_evidence.py`, `scripts/query_intelligence.py`, `scripts/rebuild_intelligence.py` | Multi-store support (`studio`, `form`, `pedagogy`), `.docx`/`.pdf`/Markdown/audio provenance, cross-Mac derived-file resolution, `SUPERSEDED` version tagging, Schema v2 graph (`Personal Error Model` + `Professor Evidence Model`) |

## Quick Verification & CLI Usage

```sh
# 1. Search across bundled form study maps, Theory Pedagogy KB, and learned stores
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

Private course recordings, Canvas exports, student transcripts, and full copyrighted textbooks remain strictly outside this repository in `~/.local/share/kynlo-music-theory-studio/`, `~/.local/share/kynlo-form-tutor/`, `~/.local/share/theory-pedagogy-assistant/`, and `theory-pedagogy-assistant-private-kb`.

## Runtime portability

The unified Studio uses two exact Tutor Framework checkouts: 4962379 for Artifact Lab and Learning Packs, and 8a4635e for the Assignment Proof Engine, with the tested accurate/challenge-mode patch. Plugin setup configures recipient-owned sources and runtimes. Google Gemini audio review remains available through the recipient’s own API key and explicit transfer authorization. Mixed speech/music spans require source review.
