import numpy as np
import pytest

from analyser.forms import VideoInfo
from analyser.steps.prepare import prepare
from analyser.steps.sounds import framewise_to_tags, tag_sounds

INFO = VideoInfo(file="x", frames=100, fps_num=25, fps_den=1, width=1, height=1, has_audio=True)


def test_framewise_to_tags():
    s = np.zeros((100, 3))
    s[20:60, 1] = 0.9
    s[70:72, 2] = 0.9  # shorter than min_s
    tags = framewise_to_tags(s, ["a", "Dog", "Bang"], 0.01, INFO, skip=set())
    assert [(t.label, t.start_frame, t.end_frame, t.kind) for t in tags] == [("Dog", 5, 15, "effect")]


def test_music_label_is_music_kind():
    s = np.zeros((50, 2))
    s[:, 1] = 0.8
    tags = framewise_to_tags(s, ["x", "Music"], 0.01, INFO, skip=set())
    assert tags[0].kind == "music"


def test_speech_labels_are_left_out():
    s = np.zeros((50, 1))
    s[:, 0] = 0.9
    assert framewise_to_tags(s, ["Speech"], 0.01, INFO) == []


@pytest.mark.slow
def test_sounds_on_sine(clips, tmp_path):
    info = prepare(clips["cuts"], tmp_path)
    assert isinstance(tag_sounds(tmp_path, info), list)
