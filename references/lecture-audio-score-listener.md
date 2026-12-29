# Lecture audio score listener

Use this workflow whenever a lecture, class recording, lesson recording, or video
contains both spoken explanation and musical playback/performance.

The purpose is not merely to transcribe speech. The musical spans are first-class
course evidence because an instructor may explain a concept and then demonstrate
the exact passage students are expected to hear.

## Required pipeline

1. Preserve the original audio/video source and its checksum/provenance.
2. Preserve a timeline with speech, music, speech-over-music, silence/noise, and unknown. The local segmenter emits speech, music, noise, or unknown. Mark possible mixed speech-over-music regions for source review and annotate them from verified evidence.
3. Keep exact start/end timestamps for every region. Never collapse a music region into only "[music]".
4. Transcribe speech when available. Missing speech stays pending_transcription and does not erase the music track.
5. For every music-containing region:
   - identify work/movement from explicit lecture/course context when possible;
   - when the work is still unknown, run Basic Pitch and local ordered note-event fingerprinting **before** Gemini piece identification; compare actual melodic and bass matches, timing and runner-up margin;
   - Google Sound Search / Pixel Now Playing are useful first-party recognition systems but are not a documented public third-party Sound Search API; do not invent an endpoint for them;
   - CAPLIN may use the documented Google Gemini audio-understanding API as an opt-in semantic piece identifier and performance observer for explicitly authorized recordings; a Gemini response is candidate evidence only and stays `requires_human_review`/ambiguous until independently corroborated; a single semantic candidate is never promotable by itself;
   - when exactly one Gemini candidate agrees with composer/work metadata embedded in a supplied known score **and** audio-to-score alignment independently passes its review threshold, CAPLIN may promote the piece identity to `probable`/`corroborated`; a metadata conflict remains `conflict_requires_review`, and this promotion never turns score-analysis claims into verified facts;
   - once a candidate work is known, obtain or use an authoritative/user-supplied score and align the excerpt to that score before measure-level analysis;
   - if an authoritative score is already available, align the audio to that score first;
   - use audio-to-note transcription as candidate retrieval evidence and compare against reference notation; no automatic score truth;
   - if there is no authoritative score, reconstruct notation only from explicit quantized note evidence and label it provisional;
   - if polyphonic/noisy/overlapped or confidence is weak, use requires_human_review instead of guessing.
6. Link the nearby instructor explanation to the music span and, when supported, to composer/work/movement/measure/beat.
7. Only then should CAPLIN infer phrase function, thematic function, harmony/cadence implications, or teaching takeaways.

## Four provenance layers

Never merge these into one authority:

1. verified/authoritative score evidence;
2. audio-derived note/alignment evidence;
3. instructor/course interpretation from speech/transcript;
4. CAPLIN analytical judgment.

A professor interpretation does not rewrite the printed score. An AMT hypothesis
does not become verified score evidence merely because it is plausible.

## Runtime and skills

Run the local doctor first:

    python3 scripts/audio_score_listener.py --doctor

Then run the concrete local pipeline:

    python3 scripts/lecture_audio_pipeline.py LECTURE_AUDIO -o OUTPUT_FOLDER

When an authoritative/user-supplied MusicXML or MXL score is already available:

    python3 scripts/lecture_audio_pipeline.py LECTURE_AUDIO -o OUTPUT_FOLDER --known-score SCORE.musicxml

The known-score path uses symbolic chroma plus subsequence dynamic-time-warping so a short excerpt can be located inside a longer score. Its `heuristic_similarity` is only a review aid; measure/beat anchors still require score/audio spot-checking. The pipeline also emits per-region Basic Pitch note-event JSON/CSV/MIDI as audio-derived hypotheses. Use `--music-range START:END` only to correct/override segmentation when necessary.

The doctor reports local availability. Provider credentials stay unchecked unless the caller explicitly requests `--doctor --allow-external-google`; this probes credential availability without sending audio. On macOS, the credential probe may check the Login Keychain item `caplin-google-gemini-api` / `caplin-form-tutor`; the secret value is never printed. Audio processing defaults to local, and `--local-only` remains supported. Use `--allow-external-google` only after the user authorizes external processing of that specific recording. The direct command accepts `--identify-piece EXCERPT` and the pipeline accepts RECORDING -o OUTPUT. Preserve authorization boundaries and do not enable billing automatically. Timestamped performance observations are semantic candidates, not human listening or verified score facts. The default Gemini model remains configurable with `CAPLIN_GOOGLE_AUDIO_MODEL`; HTTP 429/503 availability failures may fail over only across the bounded model list in `CAPLIN_GOOGLE_AUDIO_FALLBACK_MODELS`, and attempt history stays reviewable. When the lecture/course already supplies bounded prior information, `lecture_audio_pipeline.py --google-context-hint "…"` may pass that context to Gemini explicitly as a prior, never as verification.

Intended local stack:
- ffmpeg for bounded audio extraction/conversion;
- inaSpeechSegmenter for speech/music/noise segmentation when installed;
- Spotify Basic Pitch for first-pass note-event transcription when installed;
- music21/librosa or an equivalent local aligner for symbolic/feature alignment;
- score-harmony-analyzer after score/MusicXML exists for reviewable symbolic evidence.

Heavy runtimes live under the persistent user-data area, not inside this skill
package and not in system Python. Do not send lecture recordings or scores to a
third party unless the user explicitly authorizes that transfer.

Set `CAPLIN_AUDIO_RUNTIME_ROOT` to the local audio runtime parent. Install the pinned inaSpeechSegmenter speech/music/noise model during setup, and use the default `~/.keras/inaSpeechSegmenter/keras_speech_music_noise_cnn.hdf5` or set `CAPLIN_SEGMENTER_MODEL` to its verified local path. The runtime now checks for the file before inference and binds it directly within the isolated model process. It does not attempt to download a replacement if the cache is missing or read-only. `audio_score_listener.py --doctor --json` reports the model path and availability. If CoreML is installed but its compiler cannot use the normal temporary directory in a restricted agent session, use the host's authorized local execution route for a synthetic diagnostic; never interpret a zero CLI exit without CSV as successful note transcription. For offline speech transcription with `scripts/ctps transcribe_lecture.py RECORDING -o OUTPUT`, set `CAPLIN_ASR_MODEL` to a verified local Whisper model directory or supply `--model DIRECTORY`. The model loader uses `local_files_only=True` and returns an unavailable receipt for missing models. `HF_HOME` can select another local cache.

## Confidence

Use confirmed, probable, ambiguous, or requires_human_review.
Audio-derived reconstruction by itself is never confirmed.

## Knowledge-graph linkage

When context supports it, persist:

lecture timestamp -> instructor statement -> music timestamp ->
composer/work/movement -> measure/beat -> score evidence ->
CAPLIN formal-function analysis

Keep unresolved work/movement/measure identity explicit instead of guessing from a
weak filename or a few notes.

## Local repertoire recognition (rc3)

Use the transcription venv Python to run scripts/repertoire_fingerprint.py index SCORE... and search --notes NOTE_EVENTS.json. Set `CAPLIN_REPERTOIRE_INDEX` to the recipient's local index file to use that index throughout the pipeline. Populate it only from scores the recipient is authorized to use. Index is local and source-bound; it is not a comprehensive catalogue. Exact pitch-event matching, melody and bass hits, timing consistency and runner-up margin are recorded; short or absent matches remain unresolved. Gemini gets the candidate as a disclosed prior, not independent confirmation. The pipeline emits per-region fingerprint/reconciliation and recording-level candidate evidence. The chroma DTW route is review-only and enforces explicit audio-row orientation and bounded temporal steps.
