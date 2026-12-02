"""merge: one timeline, shots as the spine. Pure code, no AI."""

from analyser.forms import (BeatsResult, FfmpegResult, Merged, Shot, SoundTag, TranscriptWord,
                            VideoInfo, Word)


def shot_borders(cuts: list[int], frames: int) -> list[tuple[int, int]]:
    inner = sorted({c for c in cuts if 0 < c < frames})
    edges = [0, *inner, frames]
    return [(a, b) for a, b in zip(edges, edges[1:]) if b > a]


def _overlaps(a0: int, a1: int, b0: int, b1: int) -> bool:
    return a0 < b1 and b0 < a1


def merge(info: VideoInfo, ff: FfmpegResult, words: list[Word], sounds: list[SoundTag],
          beats: BeatsResult) -> Merged:
    spans = shot_borders(ff.cuts, info.frames)
    shots = [Shot(id=i + 1, start_frame=a, end_frame=b) for i, (a, b) in enumerate(spans)]

    kept, dropped = [], []
    for w in words:
        # A word lying (almost) entirely in a silent range was probably made up by Parakeet.
        # Until 2 Dec 2026 the middle frame decided; but Parakeet starts a sentence's first word
        # early and stretches its last word late, so real edge words were dropped (found by the
        # Part 1 re-score). Now: dropped only when >= 80% of the word's frames are silent.
        length = max(1, w.end_frame - w.start_frame)
        silent = sum(max(0, min(w.end_frame, q.end_frame) - max(w.start_frame, q.start_frame))
                     for q in ff.silences)
        if silent >= 0.8 * length:
            dropped.append(w)
        else:
            kept.append(w)

    transcript = []
    for i, w in enumerate(kept):
        in_shots = [s.id for s in shots if _overlaps(w.start_frame, max(w.end_frame, w.start_frame + 1),
                                                       s.start_frame, s.end_frame)]
        transcript.append(TranscriptWord(**w.model_dump() | {"id": f"w{i + 1}"}, shots=in_shots,
                                         crosses_cut=len(in_shots) > 1))
        for sid in in_shots:
            shots[sid - 1].words.append(i)
    for j, t in enumerate(sounds):
        for s in shots:
            if _overlaps(t.start_frame, t.end_frame, s.start_frame, s.end_frame):
                s.sounds.append(j)
    for b in beats.beats:
        for s in shots:
            if s.start_frame <= b < s.end_frame:
                s.beats.append(b)
    return Merged(shots=shots, transcript=transcript, sounds=sounds, dropped_words=dropped)
