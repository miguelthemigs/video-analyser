import pytest

from analyser.clock import seconds, to_frame
from analyser.forms import Merged, Shot, SoundTag, TranscriptWord, VideoInfo


def test_clock_round_trip_ntsc():
    info = VideoInfo(file="x", frames=90, fps_num=30000, fps_den=1001, width=1, height=1,
                     has_audio=True)
    assert seconds(30, info) == pytest.approx(1.001)
    assert to_frame(1.001, info) == 30


def test_word_and_range_ids_are_kept():
    m = Merged(shots=[Shot(id=1, start_frame=0, end_frame=10)],
               transcript=[TranscriptWord(id="w1", text="hi", start_frame=1, end_frame=3)],
               sounds=[SoundTag(id="s1", label="Music", kind="music", start_frame=0,
                                end_frame=9, score=0.8)])
    d = m.model_dump()
    for item in d["transcript"] + d["sounds"]:
        assert {"id", "start_frame", "end_frame"} <= item.keys()
