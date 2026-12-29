#!/usr/bin/env python3
"""Align a short audio excerpt to a symbolic score with chroma + subsequence DTW.

Run this script with CAPLIN's isolated transcription/alignment Python because it
requires librosa, numpy, and music21. The similarity score is a heuristic for
review prioritization, not a probability or proof of score identity.
"""

from __future__ import annotations

import argparse
import bisect
import json
import math
from pathlib import Path

import librosa
import numpy as np
from music21 import chord, converter, note
from scipy.spatial.distance import cdist


def _normalize_columns(matrix: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(matrix, axis=0, keepdims=True)
    return matrix / np.maximum(norms, 1e-8)


def _score_features(score_path: Path, ticks_per_quarter: int = 4):
    score = converter.parse(str(score_path))
    flat = score.flatten()
    events = list(flat.notes)
    if not events:
        raise ValueError("score contains no pitched notes")

    max_end = max(
        float(event.offset) + float(event.duration.quarterLength)
        for event in events
    )
    ticks = max(2, int(math.ceil(max_end * ticks_per_quarter)) + 1)
    chroma = np.zeros((12, ticks), dtype=np.float32)

    for event in events:
        start = max(0, int(round(float(event.offset) * ticks_per_quarter)))
        end = max(
            start + 1,
            int(
                round(
                    (float(event.offset) + float(event.duration.quarterLength))
                    * ticks_per_quarter
                )
            ),
        )
        end = min(end, ticks)
        pitches = event.pitches if isinstance(event, chord.Chord) else (event.pitch,)
        for pitch in pitches:
            chroma[int(pitch.pitchClass), start:end] += 1.0

    # Build score coordinates from the first pitched part. Measure/beat metadata
    # comes from notation rather than being inferred from DTW.
    coordinate_stream = score.parts[0] if score.parts else score
    coordinate_events = list(coordinate_stream.flatten().notes)
    anchors = []
    for event in coordinate_events:
        measure_number = getattr(event, "measureNumber", None)
        beat = getattr(event, "beat", None)
        if measure_number is None or beat is None:
            continue
        anchors.append(
            (
                float(event.offset),
                str(measure_number),
                float(beat),
            )
        )
    anchors.sort(key=lambda item: item[0])
    if not anchors:
        raise ValueError("score exposes no measure/beat anchors")

    metadata = getattr(score, "metadata", None)
    score_metadata = {}
    if metadata is not None:
        for key, attr in (
            ("composer", "composer"),
            ("title", "title"),
            ("movement_name", "movementName"),
            ("movement_number", "movementNumber"),
        ):
            value = getattr(metadata, attr, None)
            if value is not None and str(value).strip():
                score_metadata[key] = str(value).strip()

    return _normalize_columns(chroma), anchors, score_metadata


def _nearest_score_anchor(score_quarter: float, anchors):
    offsets = [item[0] for item in anchors]
    index = bisect.bisect_left(offsets, score_quarter)
    candidates = []
    if index < len(anchors):
        candidates.append(anchors[index])
    if index:
        candidates.append(anchors[index - 1])
    return min(candidates, key=lambda item: abs(item[0] - score_quarter))


def align(audio_path: Path, score_path: Path) -> dict[str, object]:
    ticks_per_quarter = 4
    score_chroma, score_anchors, score_metadata = _score_features(
        score_path, ticks_per_quarter=ticks_per_quarter
    )

    y, sr = librosa.load(str(audio_path), sr=22050, mono=True)
    if y.size == 0:
        raise ValueError("audio excerpt is empty")
    hop_length = 512
    audio_chroma = librosa.feature.chroma_cqt(
        y=y,
        sr=sr,
        hop_length=hop_length,
    ).astype(np.float32)
    audio_chroma = _normalize_columns(audio_chroma)

    # Query (audio excerpt) is aligned against the longer symbolic score.
    # Explicit cost matrix fixes librosa's automatic X/Y swap when the audio
    # frame count exceeds the score's tick count. Rows are always audio.
    # Compare several plausible quarter-note durations; downsample to score
    # tick scale, then use bounded steps rather than arbitrarily long flat runs.
    best = None
    for sec_per_quarter in (.25,.35,.45,.55,.70,.90,1.15):
        stride=max(1,round(sec_per_quarter*sr/(hop_length*ticks_per_quarter)))
        reduced=np.stack([audio_chroma[:,i:i+stride].mean(axis=1) for i in range(0,audio_chroma.shape[1],stride)],axis=1)
        cost=cdist(_normalize_columns(reduced).T,score_chroma.T,metric="cosine")
        cost=np.nan_to_num(cost,nan=1.0,posinf=1.0,neginf=1.0)
        try:
            distance,path=librosa.sequence.dtw(C=cost,subseq=True,backtrack=True,
                  step_sizes_sigma=np.array([[1,1],[1,2],[2,1]]),weights_add=np.array([0,.08,.08]))
        except Exception:
            continue
        if path.size==0:continue
        path=path[::-1]
        if path[0,0]!=0 or path[-1,0]!=reduced.shape[1]-1:continue
        c=float(distance[-1,int(path[-1,1])])/max(1,len(path))
        if math.isfinite(c) and (best is None or c<best[0]):best=(c,path,stride)
    if best is None:raise ValueError("no valid full-audio chroma alignment")
    average_cost,path,stride=best
    path=path.copy()
    path[:,0]*=stride
    # path is already chronological and explicitly audio-row/score-column.
    heuristic_similarity=max(0.0,min(1.0,1.0-average_cost))
    pairs=[(int(row[0]),int(row[1])) for row in path]
    audio_indices=[pair[0] for pair in pairs]
    score_span=(pairs[-1][1]-pairs[0][1])/ticks_per_quarter
    audio_span=(pairs[-1][0]-pairs[0][0])*hop_length/sr
    sec_per_quarter=audio_span/score_span if score_span>0 else 0
    temporal_valid=(0.15<=sec_per_quarter<=2.0 and audio_span>=min(1.0,len(y)/sr*.75))

    targets = np.linspace(0, max(audio_indices), num=min(5, max(2, len(audio_indices))))
    output_anchors = []
    seen = set()
    for target in targets:
        pos = min(
            range(len(pairs)),
            key=lambda i: abs(pairs[i][0] - float(target)),
        )
        audio_frame, score_tick = pairs[pos]
        score_quarter = score_tick / ticks_per_quarter
        _, measure_number, beat = _nearest_score_anchor(score_quarter, score_anchors)
        key = (measure_number, round(beat, 3))
        if key in seen:
            continue
        seen.add(key)
        output_anchors.append(
            {
                "audio_seconds": round(
                    float(
                        librosa.frames_to_time(
                            audio_frame,
                            sr=sr,
                            hop_length=hop_length,
                        )
                    ),
                    3,
                ),
                "measure": measure_number,
                "beat": round(beat, 3),
                "score_quarter_offset": round(score_quarter, 3),
            }
        )

    return {
        "method": "symbolic_chroma_subsequence_dtw",
        "heuristic_similarity": round(heuristic_similarity, 4),
        "review_required": True,
        "temporal_valid": bool(temporal_valid),
        "score_span_quarters": round(score_span,3),
        "audio_span_seconds": round(audio_span,3),
        "seconds_per_quarter": round(sec_per_quarter,3),
        "reason": "chroma-only alignment is a review aid; fingerprint evidence required",
        "anchors": output_anchors,
        "score_metadata": score_metadata,
        "score": str(score_path.resolve()),
        "audio": str(audio_path.resolve()),
        "note": (
            "heuristic similarity is not proof of piece identity; verify exposed "
            "measures against the source score/audio before promotion"
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--audio", required=True, type=Path)
    parser.add_argument("--score", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    result = align(args.audio.expanduser(), args.score.expanduser())
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        args.output.expanduser().write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
