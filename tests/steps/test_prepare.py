import subprocess

import pytest

from analyser.runs import StepFailed, tool
from analyser.steps.prepare import prepare


def test_prepare_cuts_clip(clips, tmp_path):
    info = prepare(clips["cuts"], tmp_path)
    assert info.frames == 150 and (info.fps_num, info.fps_den) == (25, 1) and info.has_audio
    assert (tmp_path / "audio.wav").exists() and (tmp_path / "prepare.json").exists()


def test_prepare_makes_constant_frame_rate(clips, tmp_path):
    info = prepare(clips["ntsc"], tmp_path)
    out = subprocess.run([tool("ffprobe"), "-v", "error", "-select_streams", "v:0",
                          "-count_frames", "-show_entries",
                          "stream=nb_read_frames,r_frame_rate,avg_frame_rate", "-of", "csv=p=0",
                          str(tmp_path / "video.mp4")], capture_output=True, text=True).stdout
    r, avg, n = out.strip().split(",")
    assert int(n) == info.frames and r == avg == "30000/1001"


def test_prepare_no_audio(clips, tmp_path):
    info = prepare(clips["no_audio"], tmp_path)
    assert info.has_audio is False and not (tmp_path / "audio.wav").exists()


def test_prepare_refuses_over_60_seconds(clips, tmp_path):
    with pytest.raises(StepFailed) as e:
        prepare(clips["too_long"], tmp_path)
    assert "60" in e.value.reason


def test_prepare_refuses_non_video(tmp_path):
    f = tmp_path / "notes.txt"
    f.write_text("hello")
    with pytest.raises(StepFailed) as e:
        prepare(f, tmp_path)
    assert e.value.step == "prepare"
