"""cuts: TransNetV2 finds the shot borders (hard cuts and gradual transitions), on the Mac.
Chosen over ffmpeg scdet on 2 Dec 2026: clearly better on 26 test clips (see docs/reports).
transnetv2-pytorch 1.0.5 (MIT), weights shipped with the package. Default threshold 0.5, untuned."""

from functools import lru_cache
from pathlib import Path

import numpy as np

from analyser.forms import VideoInfo
from analyser.runs import run_cmd, tool

THRESHOLD = 0.5


@lru_cache(maxsize=1)
def _model():
    import torch
    from transnetv2_pytorch import TransNetV2

    m = TransNetV2(device="cpu")
    m.eval()
    torch.set_grad_enabled(False)
    return m


def predictions_to_cuts(pred: np.ndarray, threshold: float = THRESHOLD) -> list[int]:
    """A cut is the first frame after a run of transition frames (the new shot's first frame)."""
    on = pred > threshold
    cuts, i = [], 0
    while i < len(on):
        if on[i]:
            j = i
            while j + 1 < len(on) and on[j + 1]:
                j += 1
            if j + 1 < len(on):
                cuts.append(j + 1)
            i = j + 1
        else:
            i += 1
    return cuts


def transnet_cuts(video: Path, info: VideoInfo, threshold: float = THRESHOLD) -> list[int]:
    import subprocess
    import torch

    raw = subprocess.run([tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-i", str(video),
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "48x27", "-"],
                         capture_output=True, check=True).stdout
    frames = torch.from_numpy(np.frombuffer(raw, np.uint8).reshape([-1, 27, 48, 3]).copy())
    single, _ = _model().predict_frames(frames, quiet=True)
    pred = single.cpu().numpy().reshape(-1)
    return [c for c in predictions_to_cuts(pred, threshold) if 0 < c < info.frames]
