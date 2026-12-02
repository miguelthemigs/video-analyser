"""sounds: PANNs tags music and sound effects with times (one row of 527 scores every 10 ms)."""

from functools import lru_cache
from pathlib import Path

import numpy as np

from analyser.clock import to_frame
from analyser.forms import SoundTag, VideoInfo

HOP_S = 0.01  # PANNs SED: 320 samples at 32 kHz
# Tuned on practice clips only (clips/dev, seeds 100-105): the highest threshold that finds >= 70%
# of their effects (0.10: 12 of 16, no false tags). Part 1 used 0.30, which found none.
THRESHOLD = 0.10
SPEECH = set(range(0, 8))  # Speech ... Speech synthesizer: Parakeet covers speech
NOT_EVENTS = {500, 506, 507, 508, 509, 510, 511, 524, 525, 526}  # silence, room acoustics, radio
MUSIC = set(range(27, 37)) | set(range(137, 283))  # singing, Music and its instruments/genres


@lru_cache(maxsize=1)
def _sed():
    from panns_inference import SoundEventDetection

    return SoundEventDetection(checkpoint_path=None, device="cpu")


@lru_cache(maxsize=1)
def _labels() -> list[str]:
    from panns_inference import labels

    return list(labels)


def framewise_to_tags(scores: np.ndarray, labels: list[str], hop_s: float, info: VideoInfo,
                      threshold: float = THRESHOLD, min_s: float = 0.2,
                      skip: set[int] = SPEECH | NOT_EVENTS) -> list[SoundTag]:
    """Each run of rows where a label scores >= threshold, lasting >= min_s, becomes one tag."""
    found = []
    min_rows = int(round(min_s / hop_s))
    for j in range(scores.shape[1]):
        if j in skip:
            continue
        on = scores[:, j] >= threshold
        if not on.any():
            continue
        edges = np.flatnonzero(np.diff(np.concatenate([[0], on.astype(int), [0]])))
        for s, e in zip(edges[::2], edges[1::2]):
            if e - s < min_rows:
                continue
            kind = "music" if (j in MUSIC or labels[j] == "Music") else "effect"
            found.append((to_frame(s * hop_s, info), min(info.frames, to_frame(e * hop_s, info)),
                          labels[j], kind, float(scores[s:e, j].max())))
    found.sort(key=lambda x: (x[0], -x[4]))
    return [SoundTag(id=f"s{i + 1}", label=lab, kind=kind, start_frame=s, end_frame=e,
                     score=round(sc, 3)) for i, (s, e, lab, kind, sc) in enumerate(found)]


def tag_sounds(run_dir: Path, info: VideoInfo) -> list[SoundTag]:
    if not info.has_audio:
        return []
    import librosa

    audio, _ = librosa.load(str(Path(run_dir) / "audio.wav"), sr=32000, mono=True)
    scores = _sed().inference(audio[None, :])[0]
    return framewise_to_tags(scores, _labels(), HOP_S, info)
