from types import SimpleNamespace as NS

import pytest

from analyser.forms import VideoInfo
from analyser.steps.prepare import prepare
from analyser.steps.speech import tokens_to_words, transcribe

INFO = VideoInfo(file="x", frames=100, fps_num=25, fps_den=1, width=1, height=1, has_audio=True)


def test_tokens_to_words():
    sent = NS(tokens=[NS(text=" qu", start=0.16, end=0.32), NS(text="ick", start=0.32, end=0.48),
                      NS(text=" fox", start=0.8, end=0.96), NS(text=".", start=0.96, end=1.0)])
    w = tokens_to_words([sent], INFO)
    assert [(x.id, x.text, x.start_frame, x.end_frame) for x in w] == \
        [("w1", "quick", 4, 12), ("w2", "fox", 20, 25)]


def test_new_sentence_starts_new_word():
    s1 = NS(tokens=[NS(text=" Hi", start=0.0, end=0.2)])
    s2 = NS(tokens=[NS(text="there", start=0.4, end=0.6)])
    w = tokens_to_words([s1, s2], INFO)
    assert [(x.text, x.sentence) for x in w] == [("Hi", 0), ("there", 1)]


@pytest.mark.slow
def test_speech_clip(clips, tmp_path):
    info = prepare(clips["speech"], tmp_path)
    words = transcribe(tmp_path, info)
    texts = [w.text.lower() for w in words]
    assert {"quick", "brown", "fox"} <= set(texts)
    starts = [w.start_frame for w in words]
    assert starts == sorted(starts)
