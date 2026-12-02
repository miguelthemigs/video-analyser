import numpy as np
import pytest

from analyser.forms import VideoInfo
from analyser.steps.frames import choose_frames, keep_distinct, sample_frames, target_size

I25 = VideoInfo(file="x", frames=1500, fps_num=25, fps_den=1, width=1920, height=1080, has_audio=True)


def test_short_shot():
    assert choose_frames(50, 100, I25) == [50, 74, 99]


def test_one_frame_shot():
    assert choose_frames(60, 61, I25) == [60]


def test_twelve_second_shot():
    assert choose_frames(0, 300, I25) == [0, 75, 150, 225, 299]


def test_sixty_second_shot_caps_at_20():
    assert len(choose_frames(0, 1500, I25)) == 20


def test_one_per_second():
    assert choose_frames(0, 100, I25, "one-per-second") == [0, 25, 50, 75]


def test_one_per_second_misses_short_shot():
    assert choose_frames(37, 49, I25, "one-per-second") == []


def test_sample_frames_25fps():
    info = I25.model_copy(update={"frames": 100})
    assert sample_frames(info) == [0, 25, 50, 75]


def test_keep_distinct():
    a, b = [1.0, 0.0], [0.0, 1.0]
    assert keep_distinct(np.array([a, a, b])) == [0, 2]


def test_resize_fits_1280x720():
    assert target_size(I25) == (1280, 720)
    assert target_size(I25.model_copy(update={"width": 1080, "height": 1920})) == (720, 1280)
    assert target_size(I25.model_copy(update={"width": 640, "height": 360})) == (640, 360)


@pytest.mark.slow
def test_pick_frames_on_cuts_clip(clips, tmp_path):
    from analyser.forms import FfmpegResult, BeatsResult
    from analyser.steps.merge import merge
    from analyser.steps.frames import pick_frames
    from analyser.steps.prepare import prepare
    info = prepare(clips["cuts"], tmp_path)
    m = merge(info, FfmpegResult(cuts=[50, 100]), [], [], BeatsResult())
    shots = pick_frames(tmp_path, info, m, "first-middle-last")
    assert [len(s.frames) for s in shots] == [1, 1, 1]  # solid colours: duplicates removed
    assert all((tmp_path / "frames" / f"f-{s.frames[0]:05d}.jpg").exists() for s in shots)


def test_select_expr_merges_runs():
    from analyser.steps.frames import select_expr
    assert select_expr([3, 4, 5, 9]) == "between(n\\,3\\,5)+eq(n\\,9)"
