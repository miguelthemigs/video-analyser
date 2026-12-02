"""The 1 fps simulation: the same scdet, but only on one frame per second (how Gemini samples).
This simulates the sampling limit only; it is not Gemini."""

from pathlib import Path

from analyser.forms import VideoInfo
from analyser.steps.ffmpeg_measure import SCDET_THRESHOLD, parse_scdet, scdet_log
from analyser.steps.frames import sample_frames


def one_fps_cuts(video: Path, info: VideoInfo, threshold: float = SCDET_THRESHOLD) -> list[int]:
    """scdet on the sampled frames only. A cut is reported at the first sampled frame after it,
    which is the best any 1 fps viewer can know."""
    samples = sample_frames(info)
    sel = "+".join(f"eq(n\\,{f})" for f in samples)
    log = scdet_log(video, threshold, select=f"select='{sel}'")
    return parse_scdet(log, info)


def unseen_shots(cuts: list[int], frames: int, samples: list[int]) -> list[tuple[int, int]]:
    edges = [0, *sorted(c for c in cuts if 0 < c < frames), frames]
    return [(a, b) for a, b in zip(edges, edges[1:]) if not any(a <= s < b for s in samples)]
