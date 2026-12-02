from analyser.forms import BeatsResult, FfmpegResult, FrameRange, VideoInfo, Word
from analyser.steps.merge import merge

INFO = VideoInfo(file="x", frames=150, fps_num=25, fps_den=1, width=1, height=1, has_audio=True)
NO_BEATS = BeatsResult()


def spans(m):
    return [(s.start_frame, s.end_frame) for s in m.shots]


def test_three_shots_from_two_cuts():
    assert spans(merge(INFO, FfmpegResult(cuts=[50, 100]), [], [], NO_BEATS)) == \
        [(0, 50), (50, 100), (100, 150)]


def test_no_cuts_is_one_shot():
    assert spans(merge(INFO, FfmpegResult(), [], [], NO_BEATS)) == [(0, 150)]


def test_shots_ignore_edge_cuts_and_keep_one_frame_shots():
    m = merge(INFO, FfmpegResult(cuts=[0, 60, 61, 150]), [], [], NO_BEATS)
    assert spans(m) == [(0, 60), (60, 61), (61, 150)]


def test_word_in_silence_is_dropped():
    ff = FfmpegResult(silences=[FrameRange(id="q1", start_frame=125, end_frame=150)])
    m = merge(INFO, ff, [Word(id="w1", text="thanks", start_frame=130, end_frame=140)], [], NO_BEATS)
    assert m.transcript == [] and m.dropped_words[0].text == "thanks"


def test_word_across_cut_is_in_both_and_flagged():
    m = merge(INFO, FfmpegResult(cuts=[50]), [Word(id="w1", text="over", start_frame=45,
                                                   end_frame=55)], [], NO_BEATS)
    assert m.transcript[0].shots == [1, 2] and m.transcript[0].crosses_cut


def test_beat_belongs_to_one_shot():
    m = merge(INFO, FfmpegResult(cuts=[50]), [], [], BeatsResult(tempo_bpm=120, beats=[50]))
    assert m.shots[0].beats == [] and m.shots[1].beats == [50]


def test_stretched_last_word_is_kept():
    # Parakeet often gives a sentence's last word an end far past its sound
    ff = FfmpegResult(silences=[FrameRange(id="q1", start_frame=290, end_frame=330)])
    m = merge(INFO.model_copy(update={"frames": 400}), ff,
              [Word(id="w1", text="beach", start_frame=278, end_frame=318)], [], NO_BEATS)
    assert [w.text for w in m.transcript] == ["beach"]


def test_early_first_word_is_kept():
    ff = FfmpegResult(silences=[FrameRange(id="q1", start_frame=150, end_frame=190)])
    m = merge(INFO.model_copy(update={"frames": 400}), ff,
              [Word(id="w1", text="Hi", start_frame=184, end_frame=200)], [], NO_BEATS)
    assert [w.text for w in m.transcript] == ["Hi"]
