"""beats: librosa finds the beats and the tempo."""

from pathlib import Path

import numpy as np

from analyser.clock import to_frame
from analyser.forms import BeatsResult, VideoInfo


def find_beats(run_dir: Path, info: VideoInfo) -> BeatsResult:
    if not info.has_audio:
        return BeatsResult()
    import librosa

    y, sr = librosa.load(str(Path(run_dir) / "audio.wav"), sr=22050, mono=True)
    if len(y) < sr or float(np.abs(y).max()) < 1e-4:
        return BeatsResult()
    tempo, times = librosa.beat.beat_track(y=y, sr=sr, units="time")
    beats = sorted({to_frame(float(t), info) for t in times if to_frame(float(t), info) < info.frames})
    # librosa's tempo comes from a coarse grid (117.5 for a 120 BPM click track); the mean
    # beat interval over all beats found is more exact.
    bpm = 60.0 * (len(times) - 1) / float(times[-1] - times[0]) if len(times) > 2 else float(np.atleast_1d(tempo)[0])
    return BeatsResult(tempo_bpm=round(bpm, 1), beats=beats)
