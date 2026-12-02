import librosa
import numpy as np
import soundfile as sf

from analyser.forms import VideoInfo
from analyser.steps.beats import find_beats


def test_click_track_120_bpm(tmp_path):
    y = librosa.clicks(times=np.arange(0, 8, 0.5), sr=32000, length=32000 * 8)
    sf.write(tmp_path / "audio.wav", y, 32000)
    info = VideoInfo(file="x", frames=200, fps_num=25, fps_den=1, width=1, height=1,
                     has_audio=True)
    r = find_beats(tmp_path, info)
    assert abs(r.tempo_bpm - 120) <= 2
    gaps = np.diff(r.beats)
    assert set(gaps.tolist()) <= {12, 13}


def test_no_audio_gives_empty(tmp_path):
    info = VideoInfo(file="x", frames=10, fps_num=25, fps_den=1, width=1, height=1,
                     has_audio=False)
    assert find_beats(tmp_path, info).beats == []
