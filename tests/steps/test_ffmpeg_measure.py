from analyser.forms import VideoInfo
from analyser.steps.ffmpeg_measure import (measure_ffmpeg, parse_black, parse_loudness,
                                           parse_scdet, parse_silence)
from analyser.steps.prepare import prepare

INFO = VideoInfo(file="x", frames=150, fps_num=25, fps_den=1, width=1, height=1, has_audio=True)


def test_cuts_clip(clips, tmp_path):
    info = prepare(clips["cuts"], tmp_path)
    r = measure_ffmpeg(tmp_path, info)
    assert r.cuts == [50, 100]
    assert len(r.silences) == 1 and abs(r.silences[0].start_frame - 125) <= 2
    assert abs(r.silences[0].end_frame - 150) <= 2
    assert 55 <= len(r.loudness) <= 61


def test_fast_cuts_clip(clips, tmp_path):
    info = prepare(clips["fast_cuts"], tmp_path)
    assert measure_ffmpeg(tmp_path, info).cuts == [37, 49]


def test_one_take_has_no_cuts(clips, tmp_path):
    info = prepare(clips["one_take"], tmp_path)
    assert measure_ffmpeg(tmp_path, info).cuts == []


def test_parse_scdet():
    log = "frame:0    pts:25088   pts_time:1.96\nlavfi.scd.score=15.6\nlavfi.scd.time=1.96\n"
    assert parse_scdet(log, INFO) == [49]


def test_parse_black():
    log = "[blackdetect @ 0x1] black_start:2 black_end:2.48 black_duration:0.48"
    r = parse_black(log, INFO)
    assert (r[0].id, r[0].start_frame, r[0].end_frame) == ("b1", 50, 62)


def test_parse_silence_open_ended():
    log = "silence_start: 5\nsilence_end: 5.5 | silence_duration: 0.5\nsilence_start: 5.8\n"
    r = parse_silence(log, INFO)
    assert [(q.id, q.start_frame, q.end_frame) for q in r] == [("q1", 125, 138), ("q2", 145, 150)]


def test_parse_loudness():
    log = "frame:0    pts:0       pts_time:0\nlavfi.r128.M=-120.691\n" \
          "frame:1    pts:3200    pts_time:0.1\nlavfi.r128.M=-23.5\n"
    r = parse_loudness(log, INFO)
    assert [(p.frame, p.lufs) for p in r] == [(0, -70.0), (2, -23.5)]
